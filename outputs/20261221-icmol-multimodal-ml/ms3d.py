"""體液 MS 定量、獨立蛋白鑑定與離線 AlphaFold DB 結構對照。"""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

import gemmi
import numpy as np
import pandas as pd

from bridge import aligned

DEMO = Path(__file__).resolve().parent / "validation" / "afdb-demo"
ACCESSION = re.compile(r"(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})(?:-[1-9][0-9]*)?")
MAX_Q = 0.01


def sample():
    time = "2026-01-01T08:00:00+08:00"
    rows = []
    for i, (acc, peptide, intensity) in enumerate([
        ("DEMO1","RQVCKAFM",123), ("DEMO1","RQVCKAFM",456),
        ("DEMO2","IFYMCADP",325), ("DEMO1;DEMO2","",175),
        ("","",187), ("DEMO3","VMKALGFK",80)
    ]):
        sid = "AB"[i%2]
        rows.append(dict(subject_id=sid,visit_id="B",sample_id=f"S{i%2+1}",modality="MS3D",
                         acquired_at=time,available_at=time,index_time=time,unit="intensity",batch="b1",
                         site="demo",source_version="synthetic-v1",qc_flag="PASS",missing_reason="",
                         specimen="plasma",mz=[510.5,620.7,720.3][i//2],rt=[2.1,3.2,5.1][i//2],
                         intensity=intensity,lod=10,id_status="unique" if peptide else "group" if acc else "unknown",
                         id_ref=f"synthetic-search-v1/{i+1}" if acc else "",protein_q=.005 if acc else None,
                         accession=acc,peptide=peptide))
    return pd.DataFrame(rows)


def join_omixis(d, text):
    """依峰座標和樣本精確取值。拒絕缺漏、重複與互相矛盾的來源。"""
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")),delimiter="\t",strict=True)
    header = next(reader,[])
    samples = sorted(d.sample_id.dropna().unique())
    if len(set(header)) != len(header) or set(header) != {"m/z","Retention Time",*samples}:
        raise ValueError("OMIXIS TSV 第 1 列請只保留 m/z、Retention Time 和 CSV 所有 sample_id 欄")
    data = []
    for n, row in enumerate(reader,2):
        if len(row) != len(header):
            raise ValueError(f"OMIXIS TSV 第 {n} 列欄數不符")
        data.append(row)
    peaks = pd.DataFrame(data, columns=header)
    values = aligned(peaks,"m/z","Retention Time",samples)
    coords = peaks[["m/z","Retention Time"]].astype(float)
    values.columns = pd.MultiIndex.from_frame(coords)
    if len(d) != values.size or d.duplicated(["sample_id","mz","rt"]).any():
        raise ValueError("CSV 每個樣本與峰組合須恰有一列，未鑑定者填 unknown")
    for i, row in d.iterrows():
        key = (row.mz,row.rt)
        if key not in values.columns or row.sample_id not in values.index:
            raise ValueError(f"CSV 第 {i+2} 列 sample_id、mz 或 rt 與 TSV 不符")
        intensity = values.at[row.sample_id,key]
        if pd.notna(row.intensity) and row.intensity != intensity:
            raise ValueError(f"CSV 第 {i+2} 列 intensity 與 TSV 不符，請核對或留白")
        d.at[i,"intensity"] = intensity


def read_model(acc, folder):
    """只讀明確指定的快取。檔名由已驗證的 accession 及整數版本組成。"""
    entry = f"AF-{acc}-F1"
    if folder is None:
        raise FileNotFoundError
    meta_bytes = (folder/f"{entry}-metadata.json").read_bytes()
    meta = json.loads(meta_bytes)
    if not isinstance(meta,dict):
        raise ValueError
    version = meta["latestVersion"]
    seq = meta.get("sequence") or meta.get("uniprotSequence")
    if (meta.get("modelEntityId",meta.get("entryId")) != entry or meta["uniprotAccession"] != acc
            or type(version) is not int or version < 1 or meta.get("isComplex")
            or str(meta["taxId"]) != "9606" or not isinstance(seq,str) or not 1 <= len(seq) <= 2700
            or meta.get("sequenceStart",meta.get("uniprotStart")) != 1
            or meta.get("sequenceEnd",meta.get("uniprotEnd")) != len(seq)):
        raise ValueError
    filename = f"{entry}-model_v{version}.cif"
    if meta.get("cifUrl") and str(meta["cifUrl"]).split("/")[-1] != filename:
        raise ValueError
    try:
        cif = (folder/filename).read_bytes()
    except FileNotFoundError as exc:
        raise ValueError from exc
    block = gemmi.cif.read_string(cif).sole_block()
    if (block.find_value("_entry.id") != entry or
            block.find_value("_ma_target_ref_db_details.db_accession") != acc or
            block.find_value("_ma_target_ref_db_details.ncbi_taxonomy_id") != "9606"):
        raise ValueError
    points, mass = {}, 0.
    fields = "label_atom_id label_asym_id label_seq_id label_comp_id Cartn_x Cartn_y Cartn_z B_iso_or_equiv"
    for atom,chain,idx,name,x,y,z,score in block.find("_atom_site.",fields.split()):
        if atom != "CA":
            continue
        i = int(idx)
        residue = gemmi.find_tabulated_residue(name)
        x,y,z,score = map(float,(x,y,z,score))
        if (chain != "A" or i in points or not 1 <= i <= len(seq)
                or not residue.is_amino_acid() or residue.one_letter_code != seq[i-1]
                or not all(math.isfinite(v) for v in (x,y,z)) or not 0 <= score <= 100):
            raise ValueError
        mass += residue.weight
        points[i] = dict(accession=acc,position=i,aa=seq[i-1],x=x,y=y,z=z,plddt=score)
    if len(points) != len(seq):
        raise ValueError
    scores = [p["plddt"] for p in points.values()]
    protein = dict(accession=acc,name=meta.get("uniprotDescription",""),gene=meta.get("gene",""),
                   model=entry,version=version,residues=len(seq),mass_kda=round((mass-18.01528*(len(seq)-1))/1000,4),
                   mean_plddt=round(math.fsum(scores)/len(scores),4),below_50=sum(s<50 for s in scores),
                   above_90=sum(s>90 for s in scores),simulated_structure=acc.startswith("DEMO") or bool(meta.get("simulated")),
                   metadata_sha256=hashlib.sha256(meta_bytes).hexdigest(),cif_sha256=hashlib.sha256(cif).hexdigest())
    for key in ("name","gene"):
        if not isinstance(protein[key],str) or re.match(r"^[=+@-]",protein[key].strip()):
            raise ValueError
    return protein, seq, [points[i+1] for i in range(len(seq))]


def model_for(acc, folder):
    try:
        return read_model(acc, DEMO if acc.startswith("DEMO") else folder)
    except FileNotFoundError:
        return "no_model", "找不到完全相符的本機 AlphaFold DB 檔案，保留鑑定與強度"
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, OverflowError):
        return "invalid_model", "請核對人類單體 F1、版本、長度、序列、Cα 座標與 pLDDT"


def annotate(d, afdb_dir, omixis):
    for k in ("mz","rt","intensity","lod","protein_q"):
        parsed = pd.to_numeric(d[k],errors="coerce")
        if k=="intensity" and omixis is not None and (d[k].notna() & parsed.isna()).any():
            raise ValueError("CSV intensity 需為數字或留白")
        d[k] = parsed.astype(float)
    if d.site.nunique()>1:
        raise ValueError("本版限單中心")
    if omixis is not None:
        join_omixis(d,omixis)
    for k in ("accession","peptide","missing_reason","id_ref"):
        d[k] = d[k].fillna("").astype(str).str.strip()
    for k in ("acquired_at","available_at","index_time"):
        zone = d[k].astype(str).str.contains(r"(?:Z|[+-]\d\d:?\d\d)$")
        d[k] = pd.to_datetime(d[k].where(zone),format="mixed",utc=True,errors="coerce")
    identity = ["subject_id","visit_id","specimen","batch","site","acquired_at","index_time","source_version"]
    conflict = d[["sample_id",*identity]].drop_duplicates().duplicated("sample_id",keep=False)
    bad_samples = set(d.loc[conflict[conflict].index,'sample_id'])
    duplicate = d.duplicated(["sample_id","mz","rt"],keep=False)
    qc, records, proteins, residues = [], [], [], []
    models, covered = {}, {}
    valid = 0
    for i, r in d.iterrows():
        acc = r.accession
        rec = dict(row=i+2,subject_id=r.subject_id,sample_id=r.sample_id,visit_id=r.visit_id,
                   specimen=r.specimen,mz=r.mz,rt=r.rt,intensity=r.intensity,accession=acc,peptide=r.peptide,
                   id_ref=r.id_ref,protein_q=r.protein_q)
        records.append(rec)

        def skip(status, field, reason):
            rec.update(status=status,reason=reason)
            qc.append(dict(row=i+2,subject_id=r.subject_id,field=field,reason=reason,action="不標註結構"))

        if duplicate[i] or r.sample_id in bad_samples:
            skip("invalid","sample_id/mz/rt","樣本對照衝突或峰重複")
        elif any(pd.isna(r[k]) or not str(r[k]).strip() for k in ["sample_id",*identity,"available_at"]):
            skip("invalid","sample_id/time","缺少樣本資訊或含時區的時間")
        elif not (r.visit_id=="B" and r.index_time-pd.Timedelta(days=30)<=r.acquired_at<=r.available_at<=r.index_time):
            skip("invalid","available_at","非基線或時間超窗")
        elif r.specimen not in ("serum","plasma","urine","CSF") or r.modality!="MS3D" or r.unit!="intensity":
            skip("invalid","specimen/unit","限體液 MS3D 與線性 intensity")
        elif r.qc_flag!="PASS" or r.missing_reason:
            skip("invalid","qc_flag",r.missing_reason or "未通過品管")
        elif (not np.isfinite([r.mz,r.rt,r.intensity,r.lod]).all() or r.mz<=0 or r.rt<0
              or r.lod<0 or r.intensity<=0 or r.intensity<r.lod):
            skip("invalid","mz/rt/intensity/lod","峰值無效、強度非正或低於偵測極限")
        else:
            valid += 1
            if r.id_status=="group" or re.search(r"[,;|]",acc):
                skip("ambiguous","accession","蛋白群或多個候選，無法唯一鑑定")
            elif (r.id_status!="unique" or not r.id_ref or not 0<=r.protein_q<=MAX_Q
                  or not (ACCESSION.fullmatch(acc) or acc in ("DEMO1","DEMO2","DEMO3"))
                  or not re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]+",r.peptide)):
                skip("unidentified","id_status/id_ref/protein_q/accession/peptide","需獨立的唯一蛋白鑑定、來源、q ≤ 0.01、單一 accession 及胜肽")
            else:
                if acc not in models:
                    models[acc] = model_for(acc,afdb_dir)
                model = models[acc]
                if len(model)==2:
                    skip(model[0],"AlphaFold DB",model[1])
                    continue
                protein,seq,points = model
                start = seq.find(r.peptide)
                if start<0 or seq.find(r.peptide,start+1)>=0:
                    skip("peptide_mismatch","peptide","胜肽不在模型序列中或無法唯一定位")
                    continue
                end = start+len(r.peptide)
                covered.setdefault(acc,set()).update(range(start+1,end+1))
                rec.update(status="mapped",peptide_start=start+1,peptide_end=end,
                           peptide_low_confidence=sum(p["plddt"]<50 for p in points[start:end]),
                           peptide_mean_plddt=round(math.fsum(p["plddt"] for p in points[start:end])/len(r.peptide),4))

    for acc, positions in sorted(covered.items()):
        protein,_,points = models[acc]
        proteins.append(dict(protein,peptide_residues=len(positions),coverage_pct=round(100*len(positions)/len(points),3)))
        residues.extend(dict(p,in_peptide=p["position"] in positions) for p in points)
    summary = dict(input_rows=len(d),valid_rows=valid,mapped_rows=len(records)-len(qc),models=len(proteins),
                   source="OMIXIS 格式 TSV ＋ 鑑定 CSV" if omixis is not None else "整合 CSV",
                   protein_q_max=MAX_Q,interpretation="DEMO 為合成座標。AlphaFold DB 提供預測結構，pLDDT 僅反映局部信心，低於 50 不宜解讀。"
                   "分子量由模型序列估算，未計修飾。無法據此確認檢體內構形或蛋白身分。")
    return dict(summary=summary,records=records,qc=qc,proteins=proteins,residues=residues,features={},target=None)
