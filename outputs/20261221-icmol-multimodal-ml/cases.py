"""本機合成案例與固定格式 CSV 的驗證、配對及特徵擷取。"""
import json
import numpy as np
import pandas as pd
from scipy import stats

BASE = "subject_id visit_id sample_id modality acquired_at available_at index_time unit batch site source_version qc_flag missing_reason"
FIELDS = {
    "MS3D":"specimen mz rt intensity lod id_status id_ref protein_q accession peptide",
    "V1":"drug das28_esr ptx3 fgf19 il17a il12b",
    "V2a":"tissue plex channel reference scale protein phosphosite",
    "V2b":"specimen scale bun cr mir_num mir_den mir155 mir636 mir378a mir19b uc",
    "V2c":"specimen method dialysis_phase urine_ml lod value",
    "V3":"age eeg erp mri",
    "ALL":"ms fluid eeg hrv mri text structured target mz rt specimen lod channel hz atlas roi",
}
UNITS = dict(MS3D="intensity",V1="NPX",V2a="intensity",V2b="mg/dL|relative",V2c="normalized",
             V3="uV2|ms|mm3",ALL="intensity|ng/mL|uV|ms|mm3|text|bpm")
DRUGS = ["tofacitinib","baricitinib","upadacitinib"]
PROTEINS = ["ptx3","fgf19","il17a","il12b"]
DAY = pd.Timedelta(days=1)

def generate(case, seed=42):
    if case=="MS3D":
        from ms3d import sample
        return sample()
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(123):
        sid = "ABC"[i] if i<3 else f"S{i:03d}"
        start = pd.Timestamp("2026-01-01T08:00:00+08:00")
        def add(visit="B", days=0, **kw):
            t = (start + days*DAY).isoformat()
            rows.append(dict(subject_id=sid,visit_id=visit,sample_id=f"{sid}-{visit}-{len(rows)}",
                        modality=case,acquired_at=t,available_at=t,index_time=start.isoformat(),
                        unit=UNITS[case],batch=f"b{i%2}",site="demo",source_version="synthetic-v1",
                        qc_flag="PASS",missing_reason=kw.pop("missing_reason",""),**kw))
        z = rng.normal()
        label = int(z+rng.normal()>0)
        if case=="V1":
            baseline = rng.normal(6,1,4)
            follow = baseline + rng.normal(-label*.5,.8,4)
            if i<2:
                baseline[0],follow[0] = [(8,5),(4,6)][i]
            das = 5.5 + .3*z
            for visit,days,p in [("B",0,baseline),("M6",181,follow)]:
                if i==2 and days:
                    continue
                add(visit,days,drug=DRUGS[i%3],das28_esr=das-(2*label if days else 0),
                    **dict(zip(PROTEINS,p)))
            if i==120:
                rows.append(rows[-1].copy())
            if i==121:
                rows[-1]["unit"]="mg"
            if i==122:
                rows[-2].update(ptx3=None,missing_reason="漏測")
        else:
            _simulate(case,i,add,rng,z,label)
    return pd.DataFrame(rows)

def analyze(case, df, *, afdb_dir=None, omixis=None):
    allowed = set((BASE+" "+FIELDS[case]).split())
    if df.columns.has_duplicates or set(df)!=allowed:
        raise ValueError(f"欄位錯誤，禁止未核准特徵，請核對 {sorted(allowed ^ set(df))}")
    d = df.reset_index(drop=True).copy()
    if d.empty:
        raise ValueError("缺少資料列")
    if case=="MS3D":
        from ms3d import annotate
        return annotate(d,afdb_dir,omixis)
    qc = []
    def flag(row, field, reason, action="隔離"):
        qc.append(dict(row=int(row)+2,subject_id=str(d.at[row,"subject_id"]),field=field,reason=reason,action=action))
    if case=="V2a" and d.duplicated(["plex","channel"]).any():
        raise ValueError("plex、channel 對照重複")
    bad = set()
    def reject(i,f,msg):
        flag(i,f,msg)
        bad.add(i)
    for f in BASE.split()[:-1]:
        for i in d.index[d[f].fillna("").astype(str).str.strip().eq("")]:
            reject(i,f,"缺少必要欄值")
    for key in [["sample_id"], ["subject_id","visit_id"]+(["tissue"] if case=="V2a" else [])]:
        for i in d.index[d.duplicated(key,keep=False)]:
            reject(i,"+".join(key),"重複鍵")
    if d.site.nunique()>1:
        raise ValueError("本版限單中心")
    for f in ["acquired_at","available_at","index_time"]:
        has_zone = d[f].astype(str).str.contains(r"(?:Z|[+-]\d\d:?\d\d)$")
        d[f] = pd.to_datetime(d[f],format="mixed",utc=True,errors="coerce")
        for i in d.index[~has_zone|d[f].isna()]:
            reject(i,f,"需含時區的時間")
    for i,r in d.iterrows():
        for f,v in [("unit",UNITS[case]),("modality",case),("qc_flag","PASS")]:
            if r[f]!=v:
                reject(i,f,f"預期 {v}")
        if r.available_at<r.acquired_at:
            reject(i,"available_at","早於採樣")
        if case=="V1" and r.visit_id=="M6":
            if not 150*DAY<=r.acquired_at-r.index_time<=210*DAY:
                reject(i,"acquired_at","追蹤超窗")
        elif case!="V2c":
            if r.available_at>r.index_time or r.acquired_at<r.index_time-30*DAY:
                reject(i,"available_at","未來或超窗資料")
            if r.visit_id!="B":
                reject(i,"visit_id","僅接受 B")
    if case!="V2c":
        bad.update(d.index[d.subject_id.isin(d.loc[list(bad),"subject_id"])])
    clean = d.drop(index=list(bad)).sort_values(["subject_id","acquired_at"])
    result = dict(summary=dict(input_rows=len(d),input_subjects=d.subject_id.nunique(),valid_rows=len(clean)),
                  records=[],qc=qc,features={},target=None)
    if case=="V1":
        _v1(clean,result,flag)
    else:
        if case=="V2c":
            clean=d.assign(invalid=d.index.isin(bad)).sort_values(["subject_id","acquired_at"])
        _other(case,clean,result,flag)
    return result

def _v1(d,out,flag):
    clinical,fluid,y = {},{},{}
    cols = ["das28_esr"]+PROTEINS
    d[cols] = d[cols].apply(pd.to_numeric,errors="coerce")
    for sid,g in d.groupby("subject_id"):
        rec = dict(subject_id=sid,delta_ptx3=None)
        out["records"].append(rec)
        if set(g.visit_id)!={"B","M6"}:
            flag(g.index[0],"visit_id","缺少基線或追蹤")
            continue
        b,m = g.iloc[0],g.iloc[1]
        if b.drug not in DRUGS or b.drug!=m.drug or b.index_time!=m.index_time:
            flag(g.index[0],"drug/index_time","藥物或索引時間衝突")
            continue
        if not np.isfinite(g[cols]).all().all() or not g.das28_esr.between(0,10).all():
            for f in cols:
                for i in g.index[~np.isfinite(g[f]) | ((f=="das28_esr") & ~g[f].between(0,10))]:
                    flag(i,f,"缺值或超出範圍")
            continue
        drop = round(b.das28_esr-m.das28_esr,10)
        grade = "good" if drop>1.2 and m.das28_esr<=3.2 else (
            "moderate" if drop>1.2 or drop>.6 and m.das28_esr<=5.1 else "poor")
        y[sid] = int(grade!="poor")
        clinical[sid] = dict(das28_esr=b.das28_esr,**{k:int(b.drug==k) for k in DRUGS})
        fluid[sid] = b[PROTEINS].to_dict()
        rec.update(drug=b.drug,response=grade,responder=y[sid],baseline_at=str(b.acquired_at),month6_at=str(m.acquired_at))
        for f in PROTEINS:
            rec.update({f"baseline_{f}":b[f],f"month6_{f}":m[f],f"delta_{f}":m[f]-b[f]})
    out["summary"].update(paired=len(y),excluded=out["summary"]["input_subjects"]-len(y))
    _features(out,dict(structured=clinical,fluid=fluid),y)
    if y:
        frame = pd.DataFrame(out["records"]).dropna(subset=["responder"])
        out["summary"]["statistics"] = _statistics(frame)

def _features(out,blocks,y):
    target = pd.Series(y,name="target",dtype=float).rename_axis("subject_id")
    out.update(target=target,features={k:pd.DataFrame.from_dict(v,orient="index").reindex(target.index) for k,v in blocks.items()})
    out["summary"]["model_subjects"]=len(y)

def _statistics(d):
    results=[]
    def estimate(field,group,x,y=None):
        row=dict(field=field,group=group,n=len(x),n_other=None if y is None else len(y),
                 mean_difference=None,ci95=None,p=None,p_holm=None)
        results.append(row)
        if not len(x) or (y is not None and not len(y)):
            return
        diff = x.mean()-(0 if y is None else y.mean())
        row["mean_difference"]=float(diff)
        samples=[x] if y is None else [x,y]
        if min(map(len,samples))<2:
            return
        v=[a.var()/len(a) for a in samples]
        if not sum(v):
            return
        df=sum(v)**2/sum(w**2/(len(a)-1) for w,a in zip(v,samples))
        h=stats.t.ppf(.975,df)*np.sqrt(sum(v))
        row.update(ci95=[diff-h,diff+h],p=2*stats.t.sf(abs(diff)/np.sqrt(sum(v)),df))
    for f in ["delta_ptx3","delta_fgf19","delta_il17a","baseline_il12b"]:
        a,b=d.loc[d.responder==1,f],d.loc[d.responder==0,f]
        if f.startswith("delta"):
            estimate(f,"反應組配對",a)
            estimate(f,"無反應組配對",b)
            for drug,g in d.groupby("drug"):
                estimate(f,"探索配對 "+drug,g[f])
        estimate(f,"反應組減無反應組",a,b)
    tested=sorted((r for r in results if r["p"] is not None),key=lambda r:r["p"])
    last=0
    for i,r in enumerate(tested):
        last=min(1,max(last,r["p"]*(len(tested)-i)))
        r["p_holm"]=last
    return results


def _simulate(case,i,add,rng,z,label):
    def noise():
        return rng.normal()+.45*z
    if case=="V2a":
        for tissue,channel,q in [("T","126",200),("N","127",100)]:
            add(tissue=tissue,plex=f"P{i}",channel=channel,reference="131",scale="linear",
                protein=q if not i else q*np.exp(noise()/3),
                phosphosite=None if i%7==0 else q*np.exp(noise()/4))
    elif case=="V2b":
        add(specimen="plasma",scale="linear",bun=60+8*noise(),cr=9+noise(),
            mir_num=8 if not i else np.exp(noise()),mir_den=2 if not i else np.exp(noise()),
            mir155=np.exp(noise()),mir636=np.exp(noise()),mir378a=np.exp(noise()),mir19b=np.exp(noise()),uc=label)
    elif case=="V2c":
        if i<3:
            for j,value in enumerate([2,4,None]):
                add(f"U{j}",7*j,specimen="urine",method="demo",dialysis_phase="pre",
                    urine_ml=0 if not i and j==2 else 50,lod=.5,value=value,missing_reason=(["anuria","ND","missed"][i] if j==2 else ""))
        return
    elif case=="V3":
        add(age=20+60*stats.norm.cdf(z),eeg=np.exp(2+noise()/3),erp=300+20*noise(),
            mri=3400+200*noise() if i<120 else None)
    elif case=="ALL":
        eeg=(8+noise())*np.sin(2*np.pi*10*np.arange(256)/128)+rng.normal(size=256)
        nn=800+(25+3*noise())*rng.normal(size=90)
        terms=rng.choice(["rest","walk","read","talk","sit","pause","stand","sleep"],12)
        add(ms=np.exp(6+noise()),mz=402.1,rt=4.3,fluid=np.exp(2+noise()/3),lod=.1,specimen="serum",
            eeg=json.dumps(eeg.round(3).tolist()),channel="Cz",hz=128,hrv=json.dumps(nn.round(3).tolist()),
            mri=3400+200*noise() if i<120 else None,atlas="demo-v1",roi="L-HIP",text=" ".join(terms),
            structured=70+7*noise(),target=label)

RATIOS=[("mir_num","mir_den"),("mir155","mir_den"),("mir636","mir_den"),("mir378a","mir_num"),
        ("mir155","mir_num"),("mir19b","mir_den"),("mir636","mir_num"),("mir_num","mir19b")]

def _other(case,d,out,flag):
    if case=="V2a":
        return _mass(d,out,flag)
    if case=="V2c":
        return _urine(d,out,flag)
    if case=="V2b":
        if not d.specimen.eq("plasma").all():
            raise ValueError("檢體不符，僅限 plasma")
        if not d.scale.eq("linear").all():
            raise ValueError("須為線性表現量，禁止直接相除 Ct")
    if case=="ALL":
        duplicate=d.text.astype(str).str.lower().str.split().str.join(" ").duplicated(keep=False)
    if case=="V3":
        out["summary"].update(genetic="未提供",cognition="未提供")
    names={"V2b":["structured","fluid"],"V3":["eeg","erp","mri"],
           "ALL":["ms","fluid","eeg","hrv","mri","text","structured"]}[case]
    blocks={k:{} for k in names}
    y={}
    for i,r in d.iterrows():
        sid=r.subject_id
        def number(f,lo=0,hi=1e12):
            try:
                v=float(r[f])
                if lo<v<=hi:
                    return v
            except (ValueError,TypeError):
                pass
            raise ValueError(f)
        data={}
        if case=="V2b":
            try:
                data["structured"]=dict(bun=number("bun"),cr=number("cr"))
            except ValueError as e:
                flag(i,str(e),"生化值缺失或非正")
            try:
                if pd.notna(r.missing_reason) and str(r.missing_reason).strip():
                    raise ValueError("missing_reason")
                ratios={f"{a}_over_{b}":number(a,1e-100)/number(b,1e-100) for a,b in RATIOS}
                data["fluid"]={}
                data["fluid"].update({"log10_"+k:np.log10(v) for k,v in ratios.items()})
            except ValueError as e:
                flag(i,str(e),"未檢出或非正值，停算比值")
        elif case=="V3":
            for k in names:
                try:
                    data[k]={k:number(k)}
                except ValueError:
                    flag(i,k,"特徵缺失或無效")
        else:
            for k in names:
                try:
                    data[k]=_modality(k,r,number,duplicate[i])
                except (TypeError,ValueError,OverflowError):
                    flag(i,k,"缺失、格式或品質不符，請核對單位與來源")
        key={"V3":"age","V2b":"uc","ALL":"target"}[case]
        try:
            t=number(key,-1,120 if case=="V3" else 1)
            if (t<0 if case=="V3" else t not in (0,1)):
                raise ValueError
        except ValueError:
            flag(i,key,"無效目標")
            continue
        rec=dict(subject_id=sid,**{"has_"+k:k in data for k in names})
        out["records"].append(rec)
        y[sid]=t
        if case=="V2b" and "fluid" in data:
            rec["ratio"]=ratios["mir_num_over_mir_den"]
        for k,v in data.items():
            blocks[k][sid]=v
            if k!="text":
                rec.update(v)
    out["summary"]["coverage"]={k:sum(r["has_"+k] for r in out["records"]) for k in names}
    _features(out,blocks,y)

def _modality(k,r,number,duplicate):
    if k=="ms":
        number("mz")
        number("rt",-1e-12)
        return dict(intensity=number("ms"))
    if k=="fluid":
        if r.specimen!="serum" or number(k)<number("lod"):
            raise ValueError
        return dict(concentration=number(k))
    if k in ("eeg","hrv"):
        a=np.asarray(json.loads(r[k]),dtype=float)
        if a.ndim!=1 or not np.isfinite(a).all():
            raise ValueError
        if k=="eeg":
            if r.channel!="Cz" or number("hz")!=128 or len(a)!=256 or max(abs(a))>150 or a.std()<.1:
                raise ValueError
            freq=np.fft.rfftfreq(len(a),1/128)
            power=2*abs(np.fft.rfft(a)/len(a))**2
            return dict(alpha=power[(freq>=8)&(freq<13)].sum())
        if a.sum()<60000 or min(a)<300 or max(a)>2000:
            raise ValueError
        return dict(rmssd=np.sqrt(np.mean(np.diff(a)**2)))
    if k=="mri":
        if r.atlas!="demo-v1" or r.roi!="L-HIP":
            raise ValueError
        return dict(volume=number(k))
    if k=="text":
        if duplicate or not isinstance(r.text,str) or not r.text.split() or not set(r.text.split())<=set("rest walk read talk sit pause stand sleep".split()):
            raise ValueError
        return dict(text=r.text)
    return dict(pulse=number(k,20,240))

def _mass(d,out,flag):
    fields=["protein","phosphosite"]
    d[fields]=d[fields].apply(pd.to_numeric,errors="coerce")
    for f in fields:
        bad=~np.isfinite(d[f])|((d.scale=="linear")&(d[f]<=0))
        for i in d.index[bad]:
            flag(i,f,"強度無效或缺失","該層不配對")
        d.loc[bad,f]=np.nan
    out["summary"].update(paired=0,batches={},scope="匯出表，原始譜圖未驗證")
    for batch,g in d.groupby("batch"):
        out["summary"]["batches"][str(batch)]={f:dict(coverage=float(g[f].notna().mean()),missing=float(g[f].isna().mean())) for f in fields}
    for sid,g in d.groupby("subject_id"):
        if set(g.tissue)!={"T","N"} or g[["plex","reference","scale","batch","index_time"]].nunique().ne(1).any() or g.scale.iloc[0] not in ("linear","log2") or g.reference.isna().any() or str(g.reference.iloc[0]) in set(g.channel.astype(str)):
            flag(g.index[0],"tissue/plex/reference","未配對或尺度、通道對照衝突")
            continue
        out["summary"]["paired"]+=1
        rec=dict(subject_id=sid,plex=g.plex.iloc[0])
        for f in fields:
            t,n=g.set_index("tissue").loc[["T","N"],f]
            rec["log2_"+f]=None if pd.isna(t) or pd.isna(n) else float(t-n if g.scale.iloc[0]=="log2" else np.log2(t)-np.log2(n))
        out["records"].append(rec)

def _urine(d,out,flag):
    out["summary"]["research"]="BLOCKED"
    for sid,g in d.groupby("subject_id"):
        prev=None
        for i,r in g.iterrows():
            urine,lod,v=pd.to_numeric(pd.Series([r.urine_ml,r.lod,r.value]),errors="coerce")
            key=(r.method,r.dialysis_phase)
            if r.invalid:
                status="QC"
            elif r.specimen!="urine":
                status="檢體不符"
            elif key[1] not in ("pre","post") or pd.isna(key[0]) or not str(key[0]).strip() or not np.isfinite([urine,lod]).all() or urine<0 or lod<=0:
                status="採樣資訊異常"
            elif urine==0:
                status="無法採樣"
            elif r.missing_reason=="ND" or v<lod:
                status="未檢出"
            elif not np.isfinite(v):
                status="漏採"
            else:
                status="可比較"
            delta=None
            if status=="可比較":
                if prev and prev[0]==key and prev[1]<r.acquired_at:
                    delta=float(v-prev[2])
                prev=(key,r.acquired_at,v)
            else:
                flag(i,"value",status,"中斷連線")
                prev=None
            out["records"].append(dict(subject_id=sid,visit_id=r.visit_id,acquired_at=str(r.acquired_at),
                value=float(v) if prev else None,status=status,delta=delta))

