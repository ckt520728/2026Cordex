"""真實公開蛋白參考與 V1 模擬病人必須分開。"""
import json
from pathlib import Path
import pytest

import app
import ms3d

ROOT=Path("evidence/ra-jak")


def test_v1_reference_proteins():
    import ra_structures as ra
    result=ra.collect()
    assert "records" not in result and "subject_id" not in json.dumps(result)
    assert len(result["residues"])==752
    for p, expected in zip(result["proteins"],[
        ("P26022",381,76.75,175,381,"下降"),
        ("O95750",216,79.81,51,170,"上升"),
        ("Q16552",155,84.31,53,125,"上升")
    ],strict=True):
        assert (p["accession"],p["residues"],p["global_plddt"],p["start"],p["end"],p["direction"])==expected
        assert not p["simulated_structure"] and p["version"]==6
        seq=[x for x in result["residues"] if x["accession"]==p["accession"]]
        assert len(seq)==p["residues"] and abs(sum(r["plddt"] for r in seq)/len(seq)-p["global_plddt"])<.05
        assert not any("in_peptide" in x for x in seq)


def test_reference_rejects_wrong_sequence(monkeypatch):
    import ra_structures as ra
    original=ms3d.read_model
    def wrong(*args):
        p,seq,points=original(*args)
        return p,"X"+seq[1:],points
    monkeypatch.setattr(ms3d,"read_model",wrong)
    with pytest.raises(ValueError,match="UniProt"):
        ra.collect()


def test_v1_structure_report():
    c=app.web.test_client()
    r=c.get("/reference/ra")
    assert r.status_code==200
    assert r.data==(ROOT/"RA-JAK-AlphaFold.html").read_bytes()
    assert c.get("/reference/ra/download").data==r.data
    assert c.get("/reference/ra/download").headers["Content-Disposition"].startswith("attachment")
    assert '/reference/ra' in c.get('/').get_data(as_text=True)
    html=r.get_data(as_text=True)
    assert "Olink Explore 384" in html and "PTX3" in html and "P26022" in html
    assert "第 6 個月" in html and "八聚體" in html and "script src=" not in html
    assert "synthetic-search" not in html and "DEMO1" not in html


def test_without_reference_archive(tmp_path,monkeypatch):
    import ra_structures as ra
    monkeypatch.setattr(ra,"ROOT",tmp_path)
    public=ra.collect()
    assert public["article_verified_locally"] is False
    assert public["article_sha256"]=="ea00808a0c900de3c3eb8812a70a0a3631296b78f82c5e6b140dd18150dc241d"
    assert len(public["residues"])==752


def test_changed_reference_rejected(tmp_path,monkeypatch):
    import ra_structures as ra
    import zipfile
    monkeypatch.setattr(ra,"ROOT",tmp_path)
    folder=tmp_path/"Reference"
    folder.mkdir()
    with zipfile.ZipFile(folder/"backup-2026-12-21_00-24.zip","w") as z:
        z.writestr("05-Chen_Chang_2026-test.md","changed")
    with pytest.raises(ValueError,match="來源變更"):
        ra.collect()
