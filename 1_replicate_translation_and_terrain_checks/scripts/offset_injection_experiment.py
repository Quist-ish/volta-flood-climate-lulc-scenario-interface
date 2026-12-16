"""Offset-injection test: how large a baseline land-cover offset (with the composition of the Hou-MODIS 2015 offset,
+3.66 pp SSG, -3.50 pp cropland) must be before the replicate model's projected sign reverses.
Future land cover = WorldCover + k*offset + (ESM_t - ESM_ref)  (k = 0 is the delta rule). Climate: NEX change factors."""
import numpy as np, pandas as pd, sys
src = open('scripts/replicate_translation_experiment.py').read().split('CONF = {')[0]
exec(src)
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
OFF = {'wc_ssg': 0.0366, 'wc_cropland': -0.0350}
KS = [0, 1, 2, 4, 8]
WINDOW = '2081-2100'
def inject(lc, k):
    new = lc.copy()
    for c, v in OFF.items(): new[c] = new[c] + k * v
    new[LC] = new[LC].clip(0, 1); new[LC] = new[LC].astype('float64'); sm = new[LC].sum(1); new.loc[sm > 1, LC] = new.loc[sm > 1, LC].div(sm[sm > 1], axis=0)
    return new
CONFS = {'Reference': {}, 'Recalibrated': dict(recal=True), 'Label >=0.1%': dict(label='p01'), 'Label >=1%': dict(label='p1'),
         'Observation-support screening': dict(screen=True), 'Regulated cells excluded': dict(noreg=True), 'Gradient boosting': dict(kind='gb')}
rows = []
for cname, cf_ in CONFS.items():
    T = D.copy(); lab = cf_.get('label', 'any')
    T['y'] = {'any': T.label, 'p01': ((T.label == 1) & (T.flood_frac >= 0.001)).astype(int), 'p1': ((T.label == 1) & (T.flood_frac >= 0.01)).astype(int)}[lab]
    if cf_.get('screen'): T = T[~((T.y == 0) & (T.obs_frac < 0.5))]
    if cf_.get('noreg'): T = T[T.regulated == 0]
    mk = lambda: make_model(cf_.get('kind', 'rf'))
    iso = None
    if cf_.get('recal'):
        oof = pd.Series(np.nan, index=T.index)
        for yr in sorted(T.year.unique()):
            tr, te = T.year != yr, T.year == yr
            oof[te] = mk().fit(T.loc[tr, F], T.loc[tr, 'y']).predict_proba(T.loc[te, F])[:, 1]
        iso = IsotonicRegression(out_of_bounds='clip').fit(oof, T.y)
    M = mk().fit(T[F], T.y)
    X0 = T[['cid', 'year'] + F].copy(); wt = w.reindex(X0.cid).values; wt = wt / wt.sum()
    def P(X):
        p = M.predict_proba(X[F])[:, 1]
        if iso is not None: p = iso.predict(p)
        return float((p * wt).sum())
    p00 = P(X0)
    for k in KS:
        XL = X0.copy(); XL[LC] = inject(X0[LC], k).values; rows.append(dict(config=cname, product='none', scen='baseline', k=k, model='none', dC=np.nan, dL=P(XL) - p00, dI=np.nan, comb=np.nan, sC=np.nan))
    for prod in ['EC', 'MPI']:
        for scen in ['ssp245', 'ssp585']:
            base = LCF[(prod, scen, WINDOW, 'delta')]
            for k in KS:
                lcf = inject(base, k)
                X0L = X0.copy(); X0L[LC] = lcf.reindex(X0L.cid)[LC].values; p01 = P(X0L)
                for mdl in sorted(N.model.unique()):
                    X1 = climate(X0, CF[(mdl, scen, WINDOW)]); p10 = P(X1)
                    X1L = X1.copy(); X1L[LC] = X0L[LC].values; p11 = P(X1L)
                    dC, dL = p10 - p00, p01 - p00; dI = p11 - p10 - p01 + p00
                    rows.append(dict(config=cname, product=prod, scen=scen, k=k, model=mdl, dC=dC, dL=dL, dI=dI, comb=p11 - p00,
                                     sC=100 * abs(dC) / (abs(dC) + abs(dL) + abs(dI))))
    print(cname, 'done', flush=True)
A = pd.DataFrame(rows); A.to_csv('analysis/offset_injection_models_2081.csv', index=False)
S = A.groupby(['config', 'product', 'scen', 'k']).agg(dC=('dC', 'median'), dL=('dL', 'median'), comb=('comb', 'median'), sC=('sC', 'median'),
      n_neg=('comb', lambda x: int((x < 0).sum()))).reset_index()
S.to_csv('analysis/offset_injection_summary_2081.csv', index=False); print(S.round(4).to_string())
