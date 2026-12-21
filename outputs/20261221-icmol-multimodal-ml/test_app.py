import json
import pandas as pd
import pytest
import app

def test_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(app, 'ROOT', tmp_path)
    c=app.web.test_client()
    assert c.get('/').status_code==200
    csv=c.get('/sample/V1').data.decode('utf-8-sig')
    for data in ('x,x\n1,2','x\n1',csv.replace('subject_id','dob')):
        assert c.post('/analyze',json=dict(case='V1',csv=data)).status_code==400
    assert c.post('/analyze',json=dict(case='../V1')).status_code==400
    assert c.post('/analyze',json=dict(case='V1',csv=csv,preview=True)).json['summary']
    r=c.post('/analyze',json=dict(case='V1',csv=csv))
    assert r.status_code==200,r.json
    uid=r.json['run_id']
    for f in ('manifest.json','report.html','predictions.csv','records.csv','metrics.csv','qc.csv'):
        assert c.get(f'/download/{uid}/{f}').status_code==200
    assert c.get(f'/download/{uid}/model.joblib').status_code==404
    assert c.get('/download/bad/metrics.csv').status_code==404
    assert json.loads((tmp_path/uid/'manifest.json').read_text(encoding='utf8'))['case']=='V1'
    assert len(pd.read_csv(tmp_path/uid/'predictions.csv'))==len(r.json['predictions'])

def test_sample_hosts():
    c=app.web.test_client()
    for host in ('127.0.0.1:8765','localhost:8765'):
        for code in app.CODES:
            assert c.get(f'/sample/{code}',headers={'Host':host}).status_code==200


def test_omixis():
    from bridge import aligned
    d=pd.DataFrame(dict(mz=[120.,125.],rt=[2.,3.],s1=[20.,30.],s2=[100.,200.]))
    x=aligned(d,'mz','rt',['s2','s1'])
    assert x.loc['s2'].tolist()==[100.,200.]
    for bad in [d.assign(rt=-1),pd.concat([d,d]),d.assign(s1=-1)]:
        with pytest.raises(ValueError):aligned(bad,'mz','rt',['s2','s1'])

