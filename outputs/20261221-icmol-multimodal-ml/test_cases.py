import numpy as np
import pandas as pd
import pytest
import cases as c

def test_v1():
    d = c.generate('V1', 42)
    x = d[d.subject_id.isin(['A','B','C'])].sample(frac=1)
    r = c.analyze('V1', x)
    assert r['summary']['paired'] == 2
    assert [row['delta_ptx3'] for row in r['records']] == [-3,2,None]
    assert list(c.analyze('V1', pd.concat([x,x.iloc[:1]]))['target'].index) == sorted({'A','B'}-{x.iloc[0].subject_id})
    with pytest.raises(ValueError):
        c.analyze('V1', x.assign(future=1))
    assert set(c.analyze('V1', d)['features']) == {'structured','fluid'}

def test_v2a():
    x = c.generate('V2a',42).iloc[:2].copy()
    def ratio():
        return c.analyze('V2a',x)['records'][0]['log2_protein']
    assert ratio() == 1
    x.protein = [100,200]
    assert ratio() == -1
    x.protein = [100,0]
    assert ratio() is None
    x.protein = [8,7]
    x.scale = 'log2'
    assert ratio() == 1
    x.loc[1,'subject_id']='other'
    assert c.analyze('V2a',x)['summary']['paired']==0
    with pytest.raises(ValueError):
        c.analyze('V2a',x.assign(channel='127'))

def test_v2b():
    x = c.generate('V2b',42)
    assert c.analyze('V2b',x)['records'][0]['ratio'] == 4
    assert c.analyze('V2b',x)['features']['fluid'].shape[1]==8
    for bad in (x.assign(scale='Ct'), x.assign(specimen='urine')):
        with pytest.raises(ValueError):
            c.analyze('V2b',bad)

def test_v2c():
    x = c.generate('V2c',42)
    r = c.analyze('V2c',x)['records']
    assert r[1]['delta'] == 2 and r[2]['status']=='無法採樣'
    x.loc[1,'specimen']='plasma'
    assert c.analyze('V2c',x)['records'][1]['delta'] is None

def test_v3():
    x = c.generate('V3',42)
    assert set(c.analyze('V3',x)['features'])=={'eeg','erp','mri'}
    with pytest.raises(ValueError):
        c.analyze('V3',x.assign(birthday='1990'))

@pytest.mark.parametrize('col',['ms','fluid','eeg','hrv','mri','text','structured'])
def test_all(col):
    x = c.generate('ALL',42)
    assert len(c.analyze('ALL',x)['features'])==7
    x.loc[0,col]=None
    assert c.analyze('ALL',x)['features'][col].iloc[0].isna().all()


def test_fallback():
    for case,k in [('V3','mri'),('ALL','mri')]:
        r = c.analyze(case,c.generate(case,42))
        assert len(r['target'])==123
        assert r['features'][k].isna().all(axis=1).sum()==3
        assert r['summary']['coverage'][k]==120
        assert r['summary']['coverage']['eeg']==123

def test_nd():
    r=c.analyze('V2c',c.generate('V2c',42))
    assert [x['status'] for x in r['records'][2::3]]==['無法採樣','未檢出','漏採']

def test_signals():
    import json
    x=c.generate("ALL",42)
    x.loc[0,'eeg']=json.dumps((10*np.sin(2*np.pi*10*np.arange(256)/128)).tolist())
    x.loc[0,'hrv']=json.dumps([800,820]*40)
    r=c.analyze("ALL",x)
    assert r['features']['eeg'].iloc[0,0]==pytest.approx(50)
    assert r['features']['hrv'].iloc[0,0]==pytest.approx(20)
    for i,(field,value) in enumerate([('mz',0),('lod',1e9),('hz',99),('hrv','[800]'),('roi','unknown'),('text','target'),('structured',999)]):
        x.loc[i,field]=value
    assert len(c.analyze("ALL",x)['qc'])>=7

def test_time_and_units():
    d=c.generate("V1",42)
    d.loc[0,"available_at"]="2026-01-01T09:00:00+08:00"
    d.loc[2,"unit"]="mg"
    assert not {'A','B'} & set(c.analyze("V1",d)['target'].index)



def test_gap():
    x=c.generate("V2c",42).iloc[:3].copy()
    x.loc[1,"unit"]="wrong"
    x.loc[2,["urine_ml","value","missing_reason"]]=[5,8,""]
    assert c.analyze("V2c",x)["records"][-1]["delta"] is None

def test_nd_blood():
    x=c.generate("V2b",42)
    x.loc[0,"missing_reason"]="ND"
    assert c.analyze("V2b",x)["features"]["fluid"].iloc[0].isna().all()

def test_ratios():
    x=c.generate("V2b",42).iloc[:1].copy()
    x.loc[0,["mir_num","mir_den","mir155","mir636","mir378a","mir19b"]]=[8,2,3,5,7,11]
    values=c.analyze("V2b",x)["features"]["fluid"].iloc[0]
    np.testing.assert_allclose(values,np.log10([4,1.5,2.5,7/8,3/8,5.5,5/8,8/11]))

@pytest.mark.parametrize("baseline,month6,grade",[(4.5,3.2,"good"),(4.4,3.2,"moderate"),(6.3,5.1,"moderate"),(6.3,5.2,"poor"),(4.8,4.2,"poor")])
def test_grade(baseline,month6,grade):
    x=c.generate("V1",42).iloc[:2].copy()
    x.das28_esr=[baseline,month6]
    assert c.analyze("V1",x)["records"][0]["response"]==grade

