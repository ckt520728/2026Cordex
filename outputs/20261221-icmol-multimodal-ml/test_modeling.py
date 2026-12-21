import json
import numpy as np
import pandas as pd
import pytest
import joblib
from modeling import evaluate


def cohort():
    rng = np.random.default_rng(7)
    y = pd.Series([0, 1] * 50, index=[f'p{i}' for i in range(100)])
    x = {k: pd.DataFrame({'x': rng.normal(size=100)}, index=y.index)
         for k in ('a', 'b')}
    x['b'].iloc[:10] = np.nan
    return x, y


def test_v1(tmp_path):
    x, y = cohort()
    result = evaluate(x, y, 'V1', 1, tmp_path)
    json.dumps(result, allow_nan=False)
    split = pd.read_csv(tmp_path / 'split.csv')
    assert split.subject_id.is_unique and len(split) == len(y)
    pred = pd.DataFrame(result['predictions']).set_index('subject_id')
    assert set(pred.index) == set(split.query("role == 'test' and complete").subject_id)
    assert {'early', 'boost', 'stack', 'late', 'baseline', 'a', 'b', 'without_b'} <= set(pred)
    assert all(m['n'] == len(pred) and 0 < m['AUPRC'] <= 1 for m in result['metrics'])
    assert sum(row['n'] for row in result['calibration'] if row['model']=='stack') == len(pred)
    assert next(m['n'] for m in result['coverage'] if m['model']=='early') == 90
    logits = pd.DataFrame(result['contributions']).groupby('subject_id').value.sum()
    np.testing.assert_allclose(1/(1+np.exp(-logits)), pred.early.sort_index())
    assert joblib.load(tmp_path / 'models.joblib')['early'] is not None
    assert result == evaluate(x, y, 'V1', 1, tmp_path)


def test_leak(tmp_path):
    x, y = cohort()
    x['a']['birthday'] = 1
    with pytest.raises(ValueError):
        evaluate(x, y, 'V3', 1, tmp_path)
    x2, y2 = cohort()
    x2['a']['age_years'] = 1
    with pytest.raises(ValueError):
        evaluate(x2, pd.Series(np.arange(100), index=y2.index), 'V3', 1, tmp_path)
    x3, y3 = cohort()
    x3['a']['delta_ptx3'] = 1
    with pytest.raises(ValueError):
        evaluate(x3, y3, 'V1', 1, tmp_path)
    with pytest.raises(ValueError):
        evaluate(x, pd.concat([y, y]), 'V1', 1, tmp_path)


def test_age(tmp_path):
    x, y = cohort()
    result = evaluate(x, pd.Series(np.arange(100), index=y.index), 'V3', 1, tmp_path)
    pred = pd.DataFrame(result['predictions'])
    m = next(m for m in result['metrics'] if m['model']=='early')
    assert m['MAE'] == pytest.approx(abs(pred.early-pred.actual).mean())
    assert result['age_bias'] and result['comparisons']



def test_text_and_fallback(tmp_path):
    x, y = cohort()
    x['text'] = pd.DataFrame({'note':['案例文字']*99},index=y.index[:-1])
    result = evaluate(x, y, 'ALL', 2, tmp_path)
    test_id = result['predictions'][0]['subject_id']
    x['text'].loc[test_id,'note'] = '未見詞'
    evaluate(x, y, 'ALL', 2, tmp_path)
    assert '未' not in joblib.load(tmp_path/'models.joblib')['text'][0].transformers_[0][1].vocabulary_
    assert len(pd.read_csv(tmp_path/'fallback.csv')) == 11


def test_bootstrap_ties():
    from modeling import _bootstrap
    y = np.array([1,0,1,0])
    scores = np.array([.8,.8,.4,.4])
    counts = np.array([[1,1,1,1],[2,1,1,0]])
    np.testing.assert_allclose(_bootstrap(y,scores,counts,False),[.5, 2/3*2/3+1/3*3/4])


def test_bag(tmp_path):
    x, y = cohort()
    y = pd.Series(np.arange(100), index=y.index)
    evaluate(x, y, 'V3', 1, tmp_path)
    data = pd.read_csv(tmp_path/'bag.csv')
    np.testing.assert_allclose(data.BAG, data.predicted-data.actual)
    np.testing.assert_allclose(data.adjusted, data.BAG-data.expected_bias)

