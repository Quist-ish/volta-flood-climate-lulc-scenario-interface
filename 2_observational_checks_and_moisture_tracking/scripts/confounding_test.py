"""Model-independent test of Reviewer 1's terrain/land-cover confounding hypothesis.
Independent replicate data: GFD labels (rebuilt), PERSIANN-CDR event-year rainfall indices,
Copernicus-DEM terrain (HAND, elevation, slope, upstream area), ESA WorldCover 2020 fractions.
Outputs: analysis/confounding_*.csv/json"""
import numpy as np, pandas as pd, json
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from scipy.stats import spearmanr
import statsmodels.api as sm
rng = np.random.default_rng(42)
L = pd.read_csv('analysis/gfd_labels_celly.csv')
C = pd.read_csv('analysis/cell_terrain_landcover.csv')
R = pd.read_csv('analysis/persiann_indices_cell_year.csv')
D = L[['year', 'cid', 'label', 'regulated']].merge(R, on=['cid', 'year']).merge(C.drop(columns=['regulated']), on='cid')
RAIN = ['PRCPTOT', 'Rx1day', 'R10mm', 'R20mm', 'SDII']
TER = ['hand_m', 'elev_m', 'slope_deg', 'log10_upa_km2']
LC = ['wc_forest', 'wc_ssg', 'wc_wetland', 'wc_cropland', 'wc_urban', 'wc_barren']
# 1. spatial co-location of cropland with low-lying, drainage-convergent terrain
co = {f'{a}~{b}': [round(x, 3) for x in spearmanr(C[a], C[b], nan_policy='omit')] for a in ['wc_cropland', 'wc_ssg'] for b in ['hand_m', 'frac_hand_lt5', 'elev_m', 'log10_upa_km2', 'slope_deg']}
# 2. grouped (leave-one-event-year-out) RF experiments
def strat_perm(df, cols, by):
    out = df.copy()
    q = pd.qcut(df['hand_m'].rank(method='first'), 5, labels=False).astype(str) + '_' + pd.qcut(df['log10_upa_km2'].rank(method='first'), 5, labels=False).astype(str)
    cells = df.drop_duplicates('cid')[['cid']].assign(stratum=q[df.drop_duplicates('cid').index].values)
    perm = {}
    for s, g in cells.groupby('stratum'):
        ids = g.cid.values; perm.update(dict(zip(ids, rng.permutation(ids))))
    src = df.drop_duplicates('cid').set_index('cid')[cols]
    out[cols] = src.loc[df.cid.map(perm)].values
    return out
def run(df, feats, tag, reps=1):
    res = []
    for r in range(reps):
        for y in sorted(df.year.unique()):
            tr, te = df[df.year != y], df[df.year == y]
            if te.label.sum() < 5: continue
            m = RandomForestClassifier(500, class_weight='balanced_subsample', min_samples_leaf=3, n_jobs=2, random_state=r).fit(tr[feats], tr.label)
            p = m.predict_proba(te[feats])[:, 1]
            res.append(dict(exp=tag, rep=r, year=y, n=len(te), pos=int(te.label.sum()), auc=roc_auc_score(te.label, p), prauc=average_precision_score(te.label, p), prev=te.label.mean()))
    return res
res = []
res += run(D, RAIN + TER + LC, 'rain+terrain+LC')
res += run(D, RAIN + TER, 'rain+terrain')
res += run(D, RAIN + LC, 'rain+LC')
res += run(D, TER + LC, 'terrain+LC')
res += run(D, TER, 'terrain only')
res += run(D, LC, 'LC only')
for k in range(5):
    res += [dict(r, exp='rain+terrain+LC(perm within HAND x UPA strata)', rep=k) for r in run(strat_perm(D, LC, None), RAIN + TER + LC, 'x')]
Dn = D[D.regulated == 0]
res += run(Dn, RAIN + TER + LC, 'excl. regulated: rain+terrain+LC')
res += run(Dn, RAIN + TER, 'excl. regulated: rain+terrain')
Rdf = pd.DataFrame(res); Rdf['pr_skill'] = (Rdf.prauc - Rdf.prev) / (1 - Rdf.prev)
Rdf.to_csv('analysis/confounding_rf_folds.csv', index=False)
S = Rdf.groupby('exp').agg(auc_med=('auc', 'median'), auc_min=('auc', 'min'), auc_max=('auc', 'max'), prauc_med=('prauc', 'median'), prskill_med=('pr_skill', 'median'), n_folds=('auc', 'size')).round(3)
S.to_csv('analysis/confounding_rf_summary.csv')
# 3. logistic GLM with event-year fixed effects; cluster-robust SE by cell
X = D[['wc_cropland'] + RAIN + TER].copy()
X = (X - X.mean()) / X.std()
X = pd.concat([X, pd.get_dummies(D.year, prefix='y', drop_first=True).astype(float)], axis=1)
glm = {}
for nm, cols in [('cropland only (+year FE)', ['wc_cropland']), ('cropland + rain (+year FE)', ['wc_cropland'] + RAIN), ('cropland + rain + terrain (+year FE)', ['wc_cropland'] + RAIN + TER)]:
    Xi = sm.add_constant(X[cols + [c for c in X.columns if c.startswith('y_')]])
    f = sm.Logit(D.label, Xi).fit(disp=0, cov_type='cluster', cov_kwds={'groups': D.cid})
    b, se = f.params['wc_cropland'], f.bse['wc_cropland']
    glm[nm] = dict(beta_per_sd=round(b, 3), ci95=[round(b - 1.96 * se, 3), round(b + 1.96 * se, 3)], odds_ratio=round(np.exp(b), 3), p=float(f.pvalues['wc_cropland']))
for nm, sub in [('excl. regulated, full controls', D[D.regulated == 0])]:
    Xs = X.loc[sub.index, ['wc_cropland'] + RAIN + TER + [c for c in X.columns if c.startswith('y_')]]
    f = sm.Logit(sub.label, sm.add_constant(Xs)).fit(disp=0, cov_type='cluster', cov_kwds={'groups': sub.cid})
    b, se = f.params['wc_cropland'], f.bse['wc_cropland']
    glm[nm] = dict(beta_per_sd=round(b, 3), ci95=[round(b - 1.96 * se, 3), round(b + 1.96 * se, 3)], odds_ratio=round(np.exp(b), 3), p=float(f.pvalues['wc_cropland']))
# 4. stratified flood frequency by HAND tercile x cropland tercile (cell-level)
cf_ = D.groupby('cid').agg(freq=('label', 'mean'), crop=('wc_cropland', 'first'), hand=('hand_m', 'first'), upa=('log10_upa_km2', 'first')).reset_index()
cf_['HAND_tercile'] = pd.qcut(cf_.hand, 3, labels=['low', 'mid', 'high'])
cf_['crop_tercile'] = pd.qcut(cf_.crop, 3, labels=['low', 'mid', 'high'])
strat = cf_.pivot_table(index='HAND_tercile', columns='crop_tercile', values='freq', aggfunc='mean', observed=False).round(3)
strat.to_csv('analysis/confounding_stratified_freq.csv')
json.dump(dict(colocation_spearman=co, glm=glm, n_rows=len(D), n_pos=int(D.label.sum())), open('analysis/confounding_summary.json', 'w'), indent=1)
print(json.dumps(dict(colocation_spearman=co, glm=glm), indent=1)); print(S); print(strat)
