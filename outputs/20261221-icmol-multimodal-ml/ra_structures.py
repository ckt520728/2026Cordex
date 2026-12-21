"""從 Reference 第 05 篇、公開 UniProt 與 AFDB 快取建立獨立 RA 結構報告。"""
import base64
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

import ms3d

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "evidence/ra-jak"
CACHE = OUT / "afdb"
# 依 Chen 2026 Fig. 3B 與結果段人工核對方向，不能由個案模擬值推估。
TARGETS = [
    ("PTX3","P26022","下降","PTX3 可形成雙硫鍵連接的同源八聚體。這裡只顯示一條鏈，無法由此判定血清中的完整八聚體構形。"),
    ("FGF19","O95750","上升","FGF19 可與 FGF 受體及輔受體交互作用。這裡只顯示單鏈，不包含受體複合體。"),
    ("IL17A","Q16552","上升","IL-17A 可形成同源二聚體。這裡只顯示一條鏈，無法由此推定二聚體界面。")
]


def collect():
    # 公開版只帶已核對的文獻索引。若原始 ZIP 存在，必須重驗其內容。
    name="05-Chen_Chang_2026_Integrative proteomic _ML_strategies identify key biomarkers associated with respons.md"
    article_hash="ea00808a0c900de3c3eb8812a70a0a3631296b78f82c5e6b140dd18150dc241d"
    source=next((ROOT/"Reference").glob("*backup-2026-12-21_00-24.zip"),None)
    if source is not None:
        with zipfile.ZipFile(source) as archive:
            if name not in archive.namelist() or sha256(archive.read(name)).hexdigest()!=article_hash:
                raise ValueError("第 05 篇來源變更，請重核 Fig. 3B")
    with (OUT/"uniprot.tsv").open(encoding="utf-8-sig",newline="") as f:
        hits=list(csv.DictReader(f,delimiter="\t"))
    proteins, residues, errors=[], [], {}
    for gene,acc,change,caveat in TARGETS:
        valid=[r for r in hits if r["Gene Names (primary)"]==gene and r["Organism (ID)"]=="9606"]
        if len(valid)!=1 or valid[0]["Entry"]!=acc:
            raise ValueError(f"{gene} 的 UniProt 紀錄不唯一或與指定 accession 不符")
        hit=valid[0]
        p,seq,points=ms3d.read_model(acc,CACHE)
        if (seq!=hit["Sequence"] or p["gene"]!=gene or int(hit["Length"])!=len(seq)
                or p["simulated_structure"] or p["version"]!=6):
            raise ValueError(f"{acc} 的 UniProt 序列或模型版本不符")
        metadata=json.loads((CACHE/f"AF-{acc}-F1-metadata.json").read_bytes())
        pae_file=CACHE/f"AF-{acc}-F1-predicted_aligned_error_v6.json"
        matrix=json.loads(pae_file.read_bytes())[0]["predicted_aligned_error"]
        if len(matrix)!=len(seq) or any(len(row)!=len(seq) for row in matrix):
            raise ValueError("PAE 與序列維度不符")
        # 直接讀取技能輸出的區段，保留其啟發式估計的意義。
        log=(OUT/f"{acc}-pae.txt").read_text(encoding="utf-8-sig")
        spans=re.findall(r"Domain \d+: residues (\d+) - (\d+)",log)
        if len(spans)!=1 or pae_file.name not in log:
            raise ValueError(f"{acc} PAE 區段需再核對")
        start,end=map(int,spans[0])
        if not 1<=start<=end<=len(seq):
            raise ValueError("區段超出模型")
        errors[acc]=base64.b64encode(bytes(x for row in matrix for x in row)).decode()
        p.update(direction=change,caveat=caveat,uniprot_da=int(hit["Mass"]),
                 global_plddt=metadata["globalMetricValue"],start=start,end=end,
                 very_low_pct=round(100*metadata["fractionPlddtVeryLow"],1),
                 very_high_pct=round(100*metadata["fractionPlddtVeryHigh"],1),
                 pae_sha256=sha256(pae_file.read_bytes()).hexdigest())
        proteins.append(p)
        residues.extend(points)
    return dict(article=name,article_sha256=article_hash,article_verified_locally=source is not None,
                proteins=proteins,residues=residues,pae=errors)


def main():
    d=collect()
    for k in ("proteins","residues"):
        with (OUT/f"{k}.csv").open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(d[k][0]))
            w.writeheader()
            w.writerows(d[k])
    page=(ROOT/"index.html").read_text(encoding="utf8")
    html=(ROOT/"ra_report.html").read_text(encoding="utf8")
    for marker,value in [
        ("__STYLE__",page.split("<style>",1)[1].split("</style>",1)[0]),
        ("__HELPERS__",page.split('<script id="display">',1)[1].split("</script>",1)[0]),
        ("__VIEWER__",(ROOT/"structure.js").read_text(encoding="utf8")),
        ("__DATA__",json.dumps(d,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<",r"\u003c"))]:
        html=html.replace(marker,value)
    report=OUT/"RA-JAK-AlphaFold.html"
    report.write_text(html,encoding="utf8")
    files=[report,OUT/"uniprot.tsv",OUT/"proteins.csv",OUT/"residues.csv",*CACHE.glob("AF-*"),
           *OUT.glob("*-pae.txt"),*OUT.glob("*-plddt.txt"),ROOT/"ra_report.html",ROOT/"ra_structures.py",
           ROOT/"structure.js",ROOT/"ms3d.py",ROOT/"index.html"]
    manifest=dict(article=d["article"],article_sha256=d["article_sha256"],
                  article_verified_locally=d["article_verified_locally"],
                  doi="10.1186/s13075-026-03880-0",figure="3B",assay="Olink Explore 384",
                  input_level="公開文獻群體方向及參考結構，無病人資料",source="UniProtKB / AlphaFold DB v6",
                  sha256={f.relative_to(ROOT).as_posix():sha256(f.read_bytes()).hexdigest() for f in sorted(files)})
    (OUT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf8")
    print(report)


if __name__=="__main__":
    main()
