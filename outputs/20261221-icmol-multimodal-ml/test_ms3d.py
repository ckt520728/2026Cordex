"""體液質譜與結構註解，全合成測例。"""
import json
from pathlib import Path
import pandas as pd
import pytest
import app
import cases


def preview(frame, **kwargs):
    return app.execute("MS3D", frame.to_csv(index=False), preview=True, **kwargs)


def test_ms3d_pipeline(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "ROOT", tmp_path)
    c = app.web.test_client()
    sample = c.get("/sample/MS3D")
    assert sample.status_code == 200
    r = c.post("/analyze", json={"case":"MS3D", "csv":sample.data.decode("utf-8-sig")})
    assert r.status_code == 200, r.json
    d = r.json
    assert d["modalities"] == [] and "predictions" not in d
    assert [p["accession"] for p in d["proteins"]] == ["DEMO1", "DEMO2"]
    assert [r["status"] for r in d["records"]] == ["mapped"]*3 + ["ambiguous","unidentified","no_model"]
    assert len(d["qc"]) == 3 and d["summary"]["mapped_rows"] == 3
    p = d["proteins"][0]
    assert p["residues"] == 80 and p["mean_plddt"] == 79
    assert p["below_50"] == 8 and p["peptide_residues"] == 8
    assert p["simulated_structure"] is True and len(d["residues"]) == 140
    assert d["records"][0]["peptide_start"] == 5 and d["records"][0]["peptide_end"] == 12
    assert d["residues"][4]["in_peptide"] and not d["residues"][12]["in_peptide"]
    base = "/download/" + d["run_id"] + "/"
    manifest = c.get(base+"manifest.json").json
    assert manifest["contract"] == "1.1" and len(manifest["structures"]) == 2
    for name in ("proteins.csv","residues.csv","qc.csv","records.csv","results.json","report.html"):
        res = c.get(base+name)
        assert res.status_code == 200 and app.digest(res.data) == manifest["files"][name]
    assert "合成座標" in c.get(base+"report.html").data.decode()
    assert c.get(base+"models.joblib").status_code == 404
    assert c.post("/analyze",json=dict(case="V1",omixis="x")).status_code == 400


@pytest.mark.parametrize("field,value,status", [
    ("specimen","tissue","invalid"), ("lod",99999,"invalid"), ("intensity",-1,"invalid"),
    ("mz",0,"invalid"), ("rt",-1,"invalid"), ("qc_flag","FAIL","invalid"),
    ("available_at","2026-02-01T00:00:00Z","invalid"), ("unit","NPX","invalid"),
    ("id_ref","","unidentified"), ("protein_q",0.02,"unidentified"),
    ("protein_q",-0.1,"unidentified"), ("protein_q","inf","unidentified"),
    ("accession","PTX3","unidentified"), ("accession","../DEMO1","unidentified"),
    ("accession","P12345;Q12345","ambiguous"), ("accession","P12345-2","no_model"),
    ("peptide","WWWWWWWW","peptide_mismatch"), ("missing_reason","ND","invalid")
])
def test_ms3d_gate(field,value,status):
    x = cases.generate("MS3D").iloc[:1].assign(**{field:value})
    d = preview(x)
    assert d["records"][0]["status"] == status
    assert not d["proteins"] and not d["residues"]
    assert d["qc"][0]["row"] == 2


def test_ms3d_omixis(tmp_path, monkeypatch):
    x = cases.generate("MS3D").iloc[:2].copy()
    x["intensity"] = None
    tsv = f"m/z\tRetention Time\t{x.sample_id[1]}\t{x.sample_id[0]}\n{x.mz[0]}\t{x.rt[0]}\t456\t123\n"
    assert [r["intensity"] for r in preview(x,omixis=tsv)["records"]] == [123,456]
    for bad in [tsv+tsv.splitlines(True)[1], tsv.replace("456","-1"), tsv.replace(str(x.mz[0]),"991.1")]:
        with pytest.raises(ValueError):
            preview(x,omixis=bad)
    monkeypatch.setattr(app, "ROOT", tmp_path)
    d = app.execute("MS3D", x.to_csv(index=False), omixis=tsv)
    assert (tmp_path/d["run_id"]/"omixis.tsv").read_bytes() == tsv.encode()


def test_ms3d_conflict_and_order():
    x = cases.generate("MS3D")
    assert preview(x)["proteins"] == preview(x.iloc[::-1])["proteins"]
    pair = x.iloc[:2].copy()
    pair.loc[1,"sample_id"] = pair.loc[0,"sample_id"]
    pair.loc[1,"mz"] += 3
    assert all(r["status"] == "invalid" for r in preview(pair)["records"])
    pair.loc[1,"subject_id"] = pair.loc[0,"subject_id"]
    pair.loc[1,"batch"] = pair.loc[0,"batch"]
    assert len(preview(pair)["proteins"]) == 1
    assert not preview(pd.concat([pair,pair]))["proteins"]


def test_local_afdb_pair(tmp_path):
    x = cases.generate("MS3D").iloc[:1].assign(accession="P12345")
    for path in Path("validation/afdb-demo").glob("AF-DEMO1-*"):
        (tmp_path/path.name.replace("DEMO1","P12345")).write_text(
            path.read_text(encoding="utf8").replace("DEMO1","P12345"),encoding="utf8")
    def run():
        return preview(x,afdb_dir=tmp_path)
    assert run()["proteins"][0]["accession"] == "P12345"
    assert not preview(x.assign(accession="P12345-2"),afdb_dir=tmp_path)["proteins"]
    meta = tmp_path/"AF-P12345-F1-metadata.json"
    original = json.loads(meta.read_text(encoding="utf8"))
    for bad in [dict(uniprotAccession="P12345-2"),dict(sequenceStart=5),dict(latestVersion=99),
                dict(sequence="M"*80),dict(isComplex=True),dict(taxId=10090)]:
        meta.write_text(json.dumps(original | bad),encoding="utf8")
        assert run()["records"][0]["status"] == "invalid_model"
    meta.write_text(json.dumps(original),encoding="utf8")
    cif = next(tmp_path.glob("*.cif"))
    text = cif.read_text(encoding="utf8")
    for broken in [text.replace("P12345","P12346"),text.replace(" 95.0"," 101.0"),text[:300]]:
        cif.write_text(broken,encoding="utf8")
        assert run()["records"][0]["status"] == "invalid_model"
        assert not run()["proteins"]


def test_ms3d_offline_report(tmp_path,monkeypatch):
    monkeypatch.setattr(app,"ROOT",tmp_path)
    d=app.execute("MS3D",cases.generate("MS3D").assign(id_ref="ID</script><b>").to_csv(index=False))
    html=(tmp_path/d["run_id"]/"report.html").read_text(encoding="utf8")
    assert "function renderStructure" in html and "ID</script><b>" not in html
    assert "script src=" not in html and "lineJoin='round'" in html


def test_ms3d_no_match_export(tmp_path,monkeypatch):
    monkeypatch.setattr(app,"ROOT",tmp_path)
    d=app.execute("MS3D",cases.generate("MS3D").iloc[3:].to_csv(index=False))
    for name in ["proteins","residues"]:
        data=pd.read_csv(tmp_path/d["run_id"]/(name+".csv"))
        assert "accession" in data and data.empty


def test_ms3d_low_confidence_and_repeated_peptide():
    x = cases.generate("MS3D").iloc[:1]
    assert preview(x.assign(peptide="A"))["records"][0]["status"] == "peptide_mismatch"
    r = preview(x.assign(peptide="PA",protein_q=.01))
    assert r["records"][0]["peptide_mean_plddt"] == 40 and r["summary"]["mapped_rows"] == 1
    assert r["records"][0]["peptide_low_confidence"] == 2


def test_ms3d_sample_and_tsv():
    c = app.web.test_client()
    x = cases.generate("MS3D")
    tsv = c.get("/sample/MS3D.tsv").data.decode("utf-8-sig")
    a = preview(x,omixis=tsv)
    b = preview(x.iloc[::-1])
    assert a["proteins"] == b["proteins"] and a["residues"] == b["residues"]
    for bad in (tsv.replace("123","321"),tsv.replace("S2","S1"),tsv.replace("S1","S3")):
        with pytest.raises(ValueError):
            preview(x,omixis=bad)
    assert not preview(x.assign(protein_q="0.1"))["proteins"]
