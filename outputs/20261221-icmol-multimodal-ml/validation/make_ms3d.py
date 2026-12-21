"""重建教學用假序列與 Cα 折線。無對應真實蛋白，未執行結構預測。"""
import json
import math
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
AA = dict(zip("ACDEFGHIKLMNPQRSTVWY",
              "ALA CYS ASP GLU PHE GLY HIS ILE LYS LEU MET ASN PRO GLN ARG SER THR VAL TRP TYR".split()))


def generate(folder, seed=42):
    folder.mkdir(exist_ok=True)
    rng = random.Random(seed)
    for i, length in enumerate([80, 60], 1):
        acc = f"DEMO{i}"
        entry = f"AF-{acc}-F1"
        seq = "".join(rng.choices(list(AA), k=length))
        metadata = dict(modelEntityId=entry, uniprotAccession=acc, sequence=seq, sequenceStart=1,
                        sequenceEnd=length, latestVersion=1, taxId=9606, isComplex=False,
                        uniprotDescription=f"合成示範蛋白 {i}", gene=f"SIM{i}", simulated=True)
        (folder/f"{entry}-metadata.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf8")
        lines = [f"data_{entry}",f"_entry.id {entry}",f"_ma_target_ref_db_details.db_accession {acc}",
                 "_ma_target_ref_db_details.ncbi_taxonomy_id 9606", "loop_"]
        fields = "label_atom_id label_asym_id label_seq_id label_comp_id Cartn_x Cartn_y Cartn_z B_iso_or_equiv"
        lines.extend("_atom_site."+field for field in fields.split())
        # 每 20 點組成一段折返曲線，分數與幾何均為手工示意。
        for j, aa in enumerate(seq):
            k, n = divmod(j,20)
            x, y = [(-9,-6),(6,-6),(9,7),(-6,8)][k]
            a = math.radians(n*100)
            z = (n-8)*1.5
            x += 2.3*math.cos(a) + z*.21
            y += 2.3*math.sin(a)
            if n > 16 and j+3 < length:
                t = (n-16)/4
                u,v = [(6,-6),(9,7),(-6,8)][k]
                x,y = x*(1-t)+(u-.2)*t, y*(1-t)+v*t
                z = 12+4*math.sin(t*math.pi)
            score = [40.,60.,77.5,77.5,95.,95.,95.,95.,77.5,77.5][n//2]
            lines.append(f"CA A {j+1} {AA[aa]} {x:.3f} {y:.3f} {(-1)**k*z:.3f} {score}")
        (folder/f"{entry}-model_v1.cif").write_text("\n".join(lines)+"\n#\n",encoding="utf8")
        print(acc,seq[4:12])


if __name__ == "__main__":
    generate(HERE/"afdb-demo")
