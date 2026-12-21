"""OMIXIS 特徵表轉置與 PineBioML 隔離測試。"""
import argparse, json, sys, subprocess
from pathlib import Path
import numpy as np
import pandas as pd

def aligned(table, mz, rt, samples):
    keys=[mz,rt,*samples]
    if not samples or len(keys)!=len(set(keys)) or not set(keys)<=set(table):
        raise ValueError('請提供不重複的 m/z、RT 和樣本欄')
    data=table[keys].apply(pd.to_numeric,errors='raise')
    if data.empty or not np.isfinite(data).all().all() or (data[mz]<=0).any() or (data<0).any().any():
        raise ValueError('所選欄需有限、非負，m/z 必須正值')
    if data.duplicated([mz,rt]).any():
        raise ValueError('m/z 與 RT 重複，需先確認特徵識別')
    x=data[samples].T
    x.columns=[f'ms_{a}_{b}' for a,b in zip(data[mz],data[rt])]
    x.index.name='subject_id'
    return x

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--sources',required=True,type=Path)
    p.add_argument('--tsv',type=Path)
    p.add_argument('--samples',nargs='+')
    p.add_argument('--mz',default='m/z')
    p.add_argument('--rt',default='Retention Time')
    p.add_argument('--run',type=Path)
    p.add_argument('--out',type=Path,default=Path('evidence/bridge'))
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rev={k:subprocess.check_output(['git','-C',str(a.sources/k),'rev-parse','HEAD'],text=True).strip() for k in ('PineBioML','omixis')}
    if rev['PineBioML']!='237218ee9c6a036d0780073599f0f791c6230b4a':
        raise ValueError('PineBioML 版本不符')
    sys.path.insert(0,str(a.sources/'PineBioML'))
    import PineBioML
    from PineBioML.IO import read_file
    from PineBioML.preprocessing import RemoveDummy
    ref=pd.read_csv(a.sources/'omixis/examples/standard_list_example.txt',sep='\t')
    assert {'m/z','Retention Time','Chemical Formula'}<=set(ref)
    if a.run:
        x=pd.read_csv(a.run/'features.csv',index_col='subject_id')
        train=json.loads((a.run/'split.json').read_text())['train']
        source='本機引擎特徵'
    else:
        if a.tsv:
            d=pd.read_csv(a.tsv,sep='\t')
            samples=a.samples
            source='使用者指定 TSV，來源待查'
        else:
            d=ref.iloc[:3].assign(S1=[1,2,3],S2=[2,3,3],S3=[4,5,6])
            d.to_csv(a.out/'mock.tsv',sep='\t',index=False)
            samples=['S1','S2','S3']
            source='官方標準品加合成強度，未執行 OMIXIS'
        x=aligned(d,a.mz,a.rt,samples)
        train=x.index[:-1]
    f=a.out/'input.csv'
    x.to_csv(f)
    y=read_file(str(f),index_col='subject_id')
    pd.testing.assert_frame_equal(x,y,check_dtype=False)
    op=RemoveDummy().fit(y.loc[train])
    z=op.transform(y)
    pd.testing.assert_frame_equal(z,x.loc[:,x.loc[train].nunique()>1],check_dtype=False)
    z.to_csv(a.out/'output.csv')
    evidence=dict(rev,version=PineBioML.__version__,source=source,shape=list(z.shape),dropped=list(op.to_drop_),train=len(train))
    if not (a.tsv or a.run):assert z.shape==(3,2)
    print(evidence)
    (a.out/'result.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
