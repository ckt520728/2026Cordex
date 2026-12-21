"""以受試者為單位比較固定方案，測試集只做最終評估。"""
import json
import re

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge, LinearRegression
from sklearn.metrics import average_precision_score, roc_auc_score, r2_score
from sklearn.model_selection import KFold, StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def _model(columns, regression, seed, boost=False):
    transforms = []
    for i, (key, cols) in enumerate(columns.items()):
        if key == 'text':
            prep = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), max_features=256)
            cols = cols[0]
        else:
            prep = make_pipeline(SimpleImputer(strategy='median', keep_empty_features=True),
                                 StandardScaler())
        transforms.append((f'm{i}', prep, cols))
    if boost:
        cls = GradientBoostingRegressor if regression else GradientBoostingClassifier
        estimator = cls(n_estimators=40, max_depth=2, random_state=seed)
    else:
        estimator = Ridge() if regression else LogisticRegression(max_iter=500)
    return make_pipeline(ColumnTransformer(transforms, sparse_threshold=0), estimator)


def _predict(model, x, regression):
    return model.predict(x) if regression else model.predict_proba(x)[:, 1]


def _check(features, target, case):
    if case not in ('V1', 'V2b', 'ALL', 'V3') or len(features) < 2:
        raise ValueError('案例錯誤或模態不足')
    if not np.isfinite(target).all() or (case != 'V3' and set(target) != {0, 1}):
        raise ValueError('目標值無效')
    for frame in [target, *features.values()]:
        if frame.index.hasnans or not frame.index.astype(str).is_unique:
            raise ValueError('受試者識別碼重複或缺漏')
    banned = r'subject_id|target|label|outcome|response|responder|反應|標籤'
    if case == 'V3':
        banned += r'|(^|[^a-z])age|age$|birth|dob|file|path|年齡|生日|出生|檔名'
    if case == 'V1':
        banned += r'|delta|Δ|month[_ ]?0?6|m0?6|6m|月6|追蹤|follow'
    for name, frame in features.items():
        if not frame.columns.is_unique or not len(frame.columns) or (name=='text' and len(frame.columns)!=1):
            raise ValueError('欄名重複或欄數錯誤')
        for col in frame.columns:
            if re.search(banned, str(col), re.I):
                raise ValueError(f'疑似資料洩漏，拒絕欄位 {col}')


def _split(target, complete, regression, seed, path):
    ids = target.index[complete]
    y = target.loc[ids]
    if len(ids) < 12 or (not regression and min(y.value_counts()) < 5) or y.nunique() < 2:
        raise ValueError('完整個案或標籤變異不足')
    train, test = train_test_split(ids, test_size=.25, random_state=seed,
                                   stratify=None if regression else y)
    cv = (KFold if regression else StratifiedKFold)(3, shuffle=True, random_state=seed)
    folds = list(cv.split(train, target.loc[train]))
    split = pd.DataFrame({'subject_id': target.index, 'complete': complete,
                          'role': 'excluded', 'fold': -1}, index=target.index)
    split.loc[test, 'role'] = 'test'
    split.loc[train, 'role'] = 'train'
    for i, (_, val) in enumerate(folds):
        split.loc[train[val], 'fold'] = i
    split.to_csv(path / 'split.csv', index=False)
    (path / 'split.json').write_text(json.dumps(dict(train=train.tolist(), test=test.tolist())),
                                      encoding='utf8')
    return train, test, folds


def _bootstrap(y, scores, counts, regression):
    if regression:
        return counts @ abs(y-scores) / len(y)
    # 同分數合併為一個閾值，以抽中次數為權重重算 average precision。
    order = np.argsort(-scores)
    starts = np.r_[0, np.flatnonzero(np.diff(scores[order]))+1]
    weights = counts[:, order]
    positives = np.add.reduceat(weights*y[order], starts, axis=1)
    totals = np.add.reduceat(weights, starts, axis=1).cumsum(axis=1)
    precision = positives.cumsum(axis=1) / totals.clip(min=1)
    return (precision*positives).sum(axis=1) / positives.sum(axis=1)


def _report(y, pred, modalities, regression, seed):
    metrics, calibration, age_bias, comparisons = [], [], [], []
    primary, boot = {}, {}
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(len(y), np.full(len(y), 1/len(y)), size=1000)
    if not regression:
        positives = counts @ y
        counts = counts[(positives > 0) & (positives < len(y))]
    for model, p in pred.items():
        row = dict(model=model, n=len(y))
        if regression:
            err = p-y
            primary[model] = np.mean(abs(err))
            row.update(MAE=primary[model], RMSE=np.sqrt(np.mean(err**2)),
                       R2=r2_score(y,p) if np.ptp(y) else None)
            for band in np.unique(y//10):
                mask = y//10 == band
                age_bias.append(dict(model=model, band=f'{int(10*band)}–<{int(10*band+10)}',
                                     n=int(mask.sum()), bias=err[mask].mean()))
        else:
            primary[model] = average_precision_score(y,p)
            row.update(AUPRC=primary[model], AUROC=roc_auc_score(y,p),
                       prevalence=y.mean(), Brier=np.mean((p-y)**2))
            bins = np.minimum((5*p).astype(int), 4)
            for b in np.unique(bins):
                mask = bins == b
                calibration.append(dict(model=model, n=int(mask.sum()),
                                        predicted=p[mask].mean(), observed=y[mask].mean()))
        metrics.append(row)
        boot[model] = _bootstrap(y, p, counts, regression)
    for model in ('early','boost','late','stack'):
        for reference in ['baseline', *modalities, *['without_'+k for k in modalities]]:
            low, high = np.quantile(boot[model]-boot[reference], [.025,.975])
            comparisons.append(dict(model=model, reference=reference, delta=primary[model]-primary[reference],
                                    low=low, high=high, draws=len(counts)))
    return dict(metrics=metrics, calibration=calibration, age_bias=age_bias, comparisons=comparisons)


def evaluate(features, target, case, seed, outdir):
    _check(features, target, case)
    outdir.mkdir(exist_ok=True, parents=True)
    regression = case == 'V3'
    frames = {k: v.reindex(target.index).add_prefix(k+'__') for k,v in features.items()}
    if 'text' in frames:
        frames['text'] = frames['text'].replace(r'^\s*$', np.nan, regex=True)
    available = pd.DataFrame({k: v.notna().any(axis=1) for k,v in frames.items()})
    complete = available.all(axis=1)
    train, test, folds = _split(target, complete, regression, seed, outdir)
    x = pd.concat(frames.values(), axis=1)
    cols = {k: list(v.columns) for k,v in frames.items()}
    tr, te = x.loc[train], x.loc[test]
    y = target.loc[train].to_numpy(dtype=float)
    actual = target.loc[test].to_numpy(dtype=float)
    models = {'baseline': float(np.median(y) if regression else y.mean())}
    oof = np.zeros((len(train),len(cols)))
    for j, key in enumerate(cols):
        for fit, val in folds:
            base = _model({key: cols[key]}, regression, seed).fit(tr.iloc[fit], y[fit])
            oof[val,j] = _predict(base, tr.iloc[val], regression)
        models[key] = _model({key: cols[key]}, regression, seed).fit(tr,y)
    models['stack'] = (Ridge() if regression else LogisticRegression(max_iter=500)).fit(oof,y)
    models['early'] = _model(cols, regression, seed).fit(tr,y)
    models['boost'] = _model(cols, regression, seed, True).fit(tr,y)
    coverage = []
    for key in cols:
        subset = {k:c for k,c in cols.items() if k != key}
        models['without_'+key] = (models[next(iter(subset))] if len(subset)==1 else
                                  _model(subset, regression, seed).fit(tr,y))
    models['late'] = list(cols)
    if regression:
        # 僅 early 做探索性 BAG 校正，使用訓練集折外殘差。
        oof_age = np.empty(len(train))
        for fit, val in folds:
            base = _model(cols, True, seed).fit(tr.iloc[fit], y[fit])
            oof_age[val] = base.predict(tr.iloc[val])
        models['age_bias'] = LinearRegression().fit(y[:,None], oof_age-y)
    joblib.dump(models, outdir/'models.joblib')
    pd.DataFrame(oof, columns=list(cols), index=train).to_csv(outdir/'oof.csv', index_label='subject_id')
    pred = {'baseline': np.full(len(test), models['baseline'])}
    for key in [*cols,'early','boost',*['without_'+k for k in cols]]:
        pred[key] = _predict(models[key], te, regression)
    single = np.column_stack([pred[k] for k in cols])
    pred['late'] = single.mean(axis=1)
    pred['stack'] = _predict(models['stack'], single, regression)
    for key in pred:
        mask = complete
        if key in cols:
            mask = available[key]
        elif key.startswith('without_'):
            mask = available.drop(columns=key[8:]).all(axis=1)
        elif key == 'baseline':
            mask = target.notna()
        coverage.append(dict(model=key, n=int(mask.sum()), total=len(mask), rate=mask.mean()))
    fallback = available.any(axis=1)
    coverage.append(dict(model='fallback', n=int(fallback.sum()), total=len(fallback), rate=fallback.mean()))
    partial = x.loc[fallback & ~complete]
    if len(partial):
        parts = pd.DataFrame(index=partial.index)
        for key in cols:
            present = partial.loc[available.loc[partial.index,key]]
            if len(present):
                parts.loc[present.index,key] = _predict(models[key], present, regression)
        parts['fallback'] = parts.mean(axis=1)
        parts.to_csv(outdir/'fallback.csv', index_label='subject_id')
    transform, linear = models['early'].steps[0][1], models['early'].steps[1][1]
    values = transform.transform(te) * linear.coef_.ravel()
    names = transform.get_feature_names_out()
    contributions = []
    for sid, row in zip(test, values):
        contributions.append(dict(subject_id=sid, feature='截距', value=float(np.ravel(linear.intercept_)[0])))
        contributions.extend(dict(subject_id=sid, feature=str(names[i]), value=row[i])
                             for i in np.argsort(-abs(row)) if row[i] != 0)
    result = _report(actual, pred, cols, regression, seed)
    if regression:
        gap = pred['early']-actual
        bias = models['age_bias'].predict(actual[:,None])
        bag = pd.DataFrame(dict(subject_id=test, actual=actual, predicted=pred['early'],
                                BAG=gap, expected_bias=bias, adjusted=gap-bias))
        bag.to_csv(outdir/'bag.csv', index=False)
        result['bag'] = bag.to_dict('records')
    table = pd.DataFrame(dict(subject_id=test, actual=actual, **pred))
    result.update(predictions=table.to_dict('records'), coverage=coverage, contributions=contributions)
    return result


