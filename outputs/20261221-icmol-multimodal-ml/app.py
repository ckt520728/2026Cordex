"""ICMOL 研究沙盒。網頁與 CLI 共用同一條分析路徑。"""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import distributions
from html import escape
import argparse, csv, hashlib, io, json, re, uuid, platform
import numpy as np
import pandas as pd
from flask import Flask, request, send_file, abort, jsonify
import cases, modeling

ROOT=Path('runs').resolve()
CODES=('V1','V2a','V2b','V2c','V3','ALL','MS3D')
web=Flask(__name__,static_folder=None)
web.config.update(MAX_CONTENT_LENGTH=10*1024*1024,TRUSTED_HOSTS=['localhost','127.0.0.1'])
web.json.ensure_ascii=False
web.json.sort_keys=False
FILES={'manifest.json','report.html','results.json','input.csv','features.csv','split.json'}
TABLES=('records','qc','metrics','predictions','calibration','comparisons','coverage','contributions','age_bias','bag','proteins','residues')
FILES.update(k+'.csv' for k in TABLES)
def digest(b):
    return hashlib.sha256(b).hexdigest()

def clean(v):
    if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple,np.ndarray)):return [clean(x) for x in v]
    if isinstance(v,np.generic):return clean(v.item())
    if isinstance(v,Path):return str(v)
    if isinstance(v,float) and not np.isfinite(v):return None
    if v is pd.NA:return None
    return v

def write_json(path,v):
    path.write_text(json.dumps(clean(v),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')

def read_input(source,expected):
    text=source.lstrip('\ufeff')
    rows=csv.reader(io.StringIO(text),strict=True)
    header=next(rows,[])
    if not header or len(set(header))!=len(header):
        raise ValueError('CSV 第 1 列空白或欄名重複，請修正欄位映射')
    if set(header)!=set(expected):
        raise ValueError('CSV 第 1 列，缺欄 '+str(sorted(set(expected)-set(header)))+'，多欄 '+str(sorted(set(header)-set(expected))))
    for n,row in enumerate(rows,2):
        if len(row)!=len(header):raise ValueError(f'CSV 第 {n} 列欄數錯誤，請核對分隔符號')
        for key,v in zip(header,row):
            if re.match(r'^[=+@-]',v.strip()) and not re.fullmatch(r'[+-]?\d*\.?\d+([Ee][+-]?\d+)?',v.strip()):
                raise ValueError(f'CSV 第 {n} 列 {key} 含公式前綴，請改為純值')
    data=pd.read_csv(io.StringIO(text),dtype={k:str for k in ('subject_id','visit_id','sample_id','channel','batch','site','source_version','plex','id_ref','accession','peptide')},keep_default_na=False,na_values=[''])
    if data.empty:raise ValueError('CSV 沒有資料列')
    return data

def structure_report(result):
    # 只內嵌本機樣式和檢視器。JSON 跳脫標籤起始符，匯入文字一律以純文字顯示。
    root=Path(__file__).parent
    page=(root/'index.html').read_text(encoding='utf8')
    style=page.split('<style>',1)[1].split('</style>',1)[0]
    display=page.split('<script id="display">',1)[1].split('</script>',1)[0]
    viewer=(root/'structure.js').read_text(encoding='utf8')
    data=json.dumps(result,ensure_ascii=False,allow_nan=False).replace('<',r'\u003c')
    return f"""<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ICMOL · MS3D 體液質譜與蛋白結構</title><style>{style}</style>
<header><div><strong>ICMOL</strong>體液質譜與蛋白結構<aside>◇ 模擬資料</aside></div></header>
<main><div class="row"><p>{result['run_id']}　·　{escape(result['summary']['source'])}　·　僅供工程驗證</p></div>
<div id="results"></div><article><h2>資料與方法</h2><p>{escape(result['summary']['interpretation'])}</p>
<div id="tables"></div></article></main>
<script type="application/json" id="data">{data}</script><script>{display}</script>
<script>{viewer}
const d=JSON.parse($('data').textContent)
renderStructure($('results'),d)
$('tables').innerHTML=fold('分析摘要','<pre>'+esc(JSON.stringify(d.summary,null,2))+'</pre>')+
 ['records','qc','proteins','residues'].map(k=>fold(k,table(d[k]))).join('')
</script></html>"""


def report(result):
    if result['case']=='MS3D':return structure_report(result)
    chunks=['<!doctype html><meta charset="utf-8"><title>ICMOL 研究報告</title><style>body{font:15px system-ui;margin:4%;color:#123747}table{border-collapse:collapse}td,th{padding:6px;border:1px solid #ccc}th{background:#e1f5f2}pre{white-space:pre-wrap}</style>',
    '<h1>ICMOL · '+result['case']+' ｜模擬資料</h1><p>僅作工程驗證，不作臨床決策或因果推論。'+result['run_id']+'</p>',
    '<pre>'+escape(json.dumps(result['summary'],ensure_ascii=False,indent=2))+'</pre>']
    for key in TABLES:
        if result.get(key):
            chunks.extend(['<h2>'+key+'</h2>',pd.DataFrame(result[key]).to_html(index=False,border=0)])
    return ''.join(chunks)

def execute(case,source=None,preview=False,seed=42,*,afdb_dir=None,omixis=None):
    if omixis is not None and (case!='MS3D' or not isinstance(omixis,str)):
        raise ValueError('OMIXIS TSV 僅適用 MS3D')
    if case not in CODES:raise ValueError('請選擇有效案例')
    sample=cases.generate(case,seed)
    text=sample.to_csv(index=False) if source is None else source
    df=read_input(text,sample.columns)
    data=cases.analyze(case,df,afdb_dir=afdb_dir,omixis=omixis)
    feats=data.pop('features')
    y=data.pop('target')
    data.update(case=case,rows=len(df),subjects=df.subject_id.nunique(),modalities=list(feats),simulated=True)
    if feats:
        ids=sorted(df.subject_id.unique())
        data['availability']=[dict(subject_id=i,**{k:bool(i in v.index and v.loc[i].notna().any()) for k,v in feats.items()}) for i in ids]
    if preview:return clean(data)
    uid=case+'-'+uuid.uuid4().hex[:16]
    out=ROOT/uid
    out.mkdir(parents=True)
    (out/'input.csv').write_bytes(text.encode('utf8'))
    if omixis is not None:
        (out/'omixis.tsv').write_bytes(omixis.encode('utf8'))
    if y is not None:
        if not y.index.is_unique:raise ValueError('模型每位受試者僅能有一筆目標')
        pd.concat([x.add_prefix(k+'_') for k,x in feats.items() if k!='text'],axis=1).to_csv(out/'features.csv',index_label='subject_id')
        data.update(modeling.evaluate(feats,y,case,seed,out))
    result=clean(dict(data,run_id=uid))
    for k in TABLES:
        if k in result:
            frame=pd.DataFrame(result[k])
            if frame.shape[1]==0:
                headers={'proteins':['accession','model','version','residues','mean_plddt'],
                         'residues':['accession','position','aa','x','y','z','plddt','in_peptide']}
                frame=pd.DataFrame(columns=headers.get(k,['subject_id','reason']))
            frame.to_csv(out/(k+'.csv'),index=False,encoding='utf-8-sig')
    write_json(out/'results.json',result)
    (out/'report.html').write_text(report(result),encoding='utf8')
    write_json(out/'manifest.json',dict(case=case,run_id=uid,seed=seed,contract='1.1',python=platform.python_version(),
        structures=[{k:p[k] for k in ('accession','model','version','simulated_structure','metadata_sha256','cif_sha256')}
                    for p in result.get('proteins',[])],
        timestamp=datetime.now(timezone.utc).isoformat(),source='合成範例' if source is None else '使用者提供的模擬 CSV',
        input_sha256=digest(text.encode()),packages={p.name:p.version for p in distributions()},
        code={f.name:digest(f.read_bytes()) for f in Path(__file__).parent.iterdir() if f.suffix in ('.py','.html','.js')},
        files={p.name:digest(p.read_bytes()) for p in out.iterdir() if p.is_file()}))
    return result

@web.get('/')
def index():
    return send_file('index.html')

@web.get('/reference/ra')
@web.get('/reference/ra/download')
def ra_reference():
    return send_file('evidence/ra-jak/RA-JAK-AlphaFold.html',as_attachment=request.path.endswith('/download'))

@web.get('/structure.js')
def viewer():
    return send_file('structure.js')

@web.get('/sample/MS3D.tsv')
def ms3d_table():
    return send_file('validation/MS3D.tsv',as_attachment=True)

@web.get('/sample/<case>')
def sample_csv(case):
    if case not in CODES:abort(404)
    return web.response_class('\ufeff'+cases.generate(case,42).to_csv(index=False),mimetype='text/csv',headers={'Content-Disposition':f'attachment; filename={case}.csv'})

@web.post('/analyze')
def analyze():
    if request.headers.get('Origin') not in (None,request.host_url.rstrip('/')):abort(403)
    obj=request.get_json()
    if not isinstance(obj,dict) or not isinstance(obj.get('csv',''),str):abort(400)
    try:
        return jsonify(execute(obj.get('case'),obj.get('csv'),obj.get('preview') is True,
                               afdb_dir=web.config.get('AFDB_DIR'),omixis=obj.get('omixis')))
    except (ValueError,KeyError,TypeError,csv.Error,IndexError) as e:
        return jsonify(error=str(e)),400

@web.get('/download/<uid>/<name>')
def artifact(uid,name):
    if not re.fullmatch(r'(V1|V2[abc]|V3|ALL|MS3D)-[a-f0-9]{16}',uid) or name not in FILES:abort(404)
    f=ROOT/uid/name
    if not f.is_file():abort(404)
    return send_file(f,as_attachment=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['run','serve'])
    p.add_argument('case',nargs='?',choices=[*CODES,'all'],default='all')
    p.add_argument('--csv',type=Path)
    p.add_argument('--afdb-dir',type=Path,help='本機 AlphaFold DB metadata JSON 與 mmCIF 目錄')
    p.add_argument('--omixis',type=Path,help='MS3D 定量 TSV，搭配鑑定 CSV')
    p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    if a.omixis and (a.action!='run' or a.case!='MS3D' or not a.csv):
        p.error('--omixis 需搭配 run MS3D --csv')
    if a.afdb_dir and not a.afdb_dir.is_dir():
        p.error('--afdb-dir 必須為本機目錄')
    web.config['AFDB_DIR']=a.afdb_dir
    if a.action=='serve':web.run(host='127.0.0.1',port=a.port)
    else:
        if a.csv and a.case=='all':p.error('使用 CSV 請指定單案')
        failures=[]
        for code in CODES if a.case=='all' else [a.case]:
            try:
                res=execute(code,a.csv.read_text(encoding='utf-8-sig') if a.csv else None,
                            afdb_dir=a.afdb_dir,omixis=a.omixis.read_bytes().decode('utf-8-sig') if a.omixis else None)
                print(res['run_id'],res['subjects'],flush=True)
            except Exception as e:
                import traceback
                traceback.print_exc()
                failures.append(code)
        if failures:raise SystemExit('失敗 '+str(failures))
