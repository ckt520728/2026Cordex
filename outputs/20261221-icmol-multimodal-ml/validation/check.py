"""python validation/check.py [V1|V2a|V2b|V2c|V3|ALL|MS3D|all]"""
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import app
import modeling

config=json.loads((HERE/'expected.json').read_text(encoding='utf-8-sig'))

def observe(case):
    csv=(HERE/f"{case}.csv").read_text(encoding="utf8")
    d=app.read_input(csv,app.cases.generate(case,config["seed"]).columns)
    def run(frame):
        return app.execute(case,frame.to_csv(index=False),preview=True,seed=config["seed"])
    if case=="MS3D":
        result=app.execute(case,csv,preview=True,omixis=(HERE/"MS3D.tsv").read_text(encoding="utf8"))
        rows=result["records"]
        p=result["proteins"][0]
        return [len(rows),len(result["qc"]),len(result["proteins"]),len(result["residues"]),
                p["mean_plddt"],p["below_50"],p["coverage_pct"],rows[0]["peptide_start"],
                rows[0]["peptide_end"],rows[0]["peptide_mean_plddt"]]+[r["status"] for r in rows[3:]]
    if case=="V1":
        r=run(d[d.subject_id.isin(list("ABC"))].sample(frac=1,random_state=42))
        return [row["delta_ptx3"] for row in r["records"]]+[r["summary"]["paired"]]
    if case=="V2a":
        return [run(d.iloc[:2].assign(protein=values,scale=scale))["records"][0]["log2_protein"]
            for values,scale in [([200,100],"linear"),([100,200],"linear"),([8,7],"log2"),([100,0],"linear")]]
    if case=="V2b":
        return [run(d)["records"][0]["ratio"]]
    if case=="V2c":
        r=run(d)["records"]
        return [r[1]["delta"]]+[row["status"] for row in r[2::3]]
    if case=="V3":
        actual=np.array([40.,60.])
        predicted=np.array([43.,58.])
        pred=dict.fromkeys(["early","boost","late","stack","baseline"],predicted)
        report=modeling._report(actual,pred,[],True,config["seed"])
        row=report["metrics"][0]
        return [b["bias"] for b in report["age_bias"][:2]]+[row["MAE"],row["RMSE"]]
    r=run(d)
    return [len(r["modalities"]),r["summary"]["coverage"]["eeg"],r["summary"]["coverage"]["mri"]]

def check(case):
    actual=observe(case)
    expected=config[case]
    for x,y in zip(actual,expected,strict=True):
        if isinstance(y,(float,int)):
            ok=math.isclose(x,y,abs_tol=config["atol"],rel_tol=0)
        else:
            ok=x==y
        if not ok:
            raise AssertionError(f"{case} {actual} != {expected}")
    return actual

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("case",choices=[*app.CODES,"all"],nargs="?",default="all")
    case=p.parse_args().case
    failed=[]
    for name in app.CODES if case=="all" else [case]:
        try:
            print(name,"PASS",check(name))
        except Exception as e:
            failed.append(name)
            print(name,"FAIL",str(e))
    if failed:
        raise SystemExit(1)

