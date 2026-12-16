"""Round-3 checks requested by a co-author (comments 3, 5 and 6). Uses only archived inputs in analysis/ and data/.
(a) Terrain-stratified cropland effect sizes (logistic, event-year FE, rainfall + terrain controls, cell-clustered SE):
    by HAND tercile, for all cells, unregulated cells and regulated cells; cropland x HAND-tercile interaction test.
(b) High- minus low-cropland-tercile flood frequency within each HAND tercile, with cell-bootstrap 95% intervals.
(c) Model behaviour vs observational association: response of the replicate random forest to the Hou-MODIS 2015 offset
    (+3.66 pp SSG, -3.50 pp cropland) against the change implied by the terrain-controlled logistic model for the same
    cropland shift, both as area-weighted mean probability over cell-years; cell-bootstrap intervals for the GLM.
(d) Replicate reference model, 2081-2100: basin contrasts split into regulated and unregulated cells (area-weighted),
    three translation rules, 7 climate models x 2 ESM products x 2 SSPs.
Outputs: analysis/round3_*.csv"""
import numpy as np, pandas as pd, warnings
import statsmodels.api as sm
warnings.filterwarnings('ignore')
src = open('scripts/replicate_translation_experiment.py').read().split('CONF = {')[0]
exec(src)
rng = np.random.default_rng(2026)
RAIN = ['PRCPTOT', 'Rx1day', 'R10mm', 'R20mm', 'SDII']; TER = ['hand_m', 'elev_m', 'slope_deg', 'log10_upa_km2']
D = D.copy()
cellf = D.drop_duplicates('cid').set_index('cid')
hand_t = pd.qcut(cellf.hand_m, 3, labels=['low', 'mid', 'high'])
crop_t = pd.qcut(cellf.wc_cropland, 3, labels=['low', 'mid', 'high'])
D['hand_t'] = D.cid.map(hand_t).astype(str); D['crop_t'] = D.cid.map(crop_t).astype(str)
mu, sd = D[['wc_cropland'] + RAIN + TER].mean(), D[['wc_cropland'] + RAIN + TER].std()
def design(df, cols):
    X = (df[cols] - mu[cols]) / sd[cols]
    yfe = pd.get_dummies(df.year, prefix='y', drop_first=True).astype(float)
    yfe = yfe.loc[:, yfe.sum() > 0]
    return sm.add_constant(pd.concat([X, yfe], axis=1))
def logit(df, cols):
    X = design(df, cols)
    keep = [c for c in X.columns if not (c.startswith('y_') and df.loc[X.index].groupby(X[c] > 0).label.sum().min() == 0)]
    return sm.Logit(df.label, X[keep]).fit(disp=0, cov_type='cluster', cov_kwds={'groups': df.cid}, maxiter=200)
# ---------- (a) terrain-stratified effect sizes ----------
rows = []
for sub_name, sub in [('All cells', D), ('Unregulated cells', D[D.regulated == 0]), ('Regulated cells', D[D.regulated == 1])]:
    for t in ['all', 'low', 'mid', 'high']:
        s = sub if t == 'all' else sub[sub.hand_t == t]
        if s.label.sum() < 15: continue
        f = logit(s, ['wc_cropland'] + RAIN + TER)
        b, se = f.params['wc_cropland'], f.bse['wc_cropland']
        rows.append(dict(subset=sub_name, HAND_tercile=t, cells=s.cid.nunique(), cell_years=len(s), positives=int(s.label.sum()),
                         OR=np.exp(b), lo=np.exp(b - 1.96 * se), hi=np.exp(b + 1.96 * se), p=f.pvalues['wc_cropland']))
A = pd.DataFrame(rows)
# interaction test (Wald, cluster-robust): cropland x HAND tercile
X = design(D, ['wc_cropland'] + RAIN + TER)
for t in ['mid', 'high']:
    X[f'crop_x_{t}'] = X.wc_cropland * (D.hand_t == t).astype(float); X[f'hand_{t}'] = (D.hand_t == t).astype(float)
fi = sm.Logit(D.label, X).fit(disp=0, cov_type='cluster', cov_kwds={'groups': D.cid}, maxiter=200)
wt_ = fi.wald_test('crop_x_mid = 0, crop_x_high = 0', scalar=True)
A.attrs['interaction_p'] = float(wt_.pvalue)
A.round(4).to_csv('analysis/round3_terrain_stratified_or.csv', index=False)
print(A.round(3).to_string()); print('interaction Wald p =', round(float(wt_.pvalue), 3))
# ---------- (b) stratified frequency differences ----------
cf = D.groupby('cid').agg(freq=('label', 'mean'), hand_t=('hand_t', 'first'), crop_t=('crop_t', 'first'), regulated=('regulated', 'first')).reset_index()
out = []
for sub_name, sub in [('All cells', cf), ('Unregulated cells', cf[cf.regulated == 0])]:
    for t in ['low', 'mid', 'high']:
        g = sub[sub.hand_t == t]; hi_, lo_ = g[g.crop_t == 'high'].freq.values, g[g.crop_t == 'low'].freq.values
        bs = [rng.choice(hi_, len(hi_)).mean() - rng.choice(lo_, len(lo_)).mean() for _ in range(2000)]
        out.append(dict(subset=sub_name, HAND_tercile=t, n_low_crop=len(lo_), n_high_crop=len(hi_), freq_low_crop=lo_.mean(), freq_high_crop=hi_.mean(),
                        diff=hi_.mean() - lo_.mean(), lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5)))
B = pd.DataFrame(out); B.round(4).to_csv('analysis/round3_stratified_freq_diff.csv', index=False); print(B.round(3).to_string())
# ---------- (c) fitted model response vs observational association for the same land-cover shift ----------
OFF = {'wc_ssg': 0.0366, 'wc_cropland': -0.0350}
def shift(df):
    new = df.copy()
    for c, v in OFF.items(): new[c] = new[c] + v
    new[LC] = new[LC].clip(0, 1); s_ = new[LC].sum(1); new.loc[s_ > 1, LC] = new.loc[s_ > 1, LC].div(s_[s_ > 1], axis=0)
    return new
res = []
for sub_name, T in [('All cells', D), ('Unregulated cells', D[D.regulated == 0])]:
    T = T.copy(); T['y'] = T.label
    wt = w.reindex(T.cid).values; wt = wt / wt.sum()
    M = make_model('rf').fit(T[F], T.y)
    rf_eff = float(((M.predict_proba(shift(T)[F])[:, 1] - M.predict_proba(T[F])[:, 1]) * wt).sum())
    def glm_eff(S, wts):
        f = logit(S, ['wc_cropland'] + RAIN + TER); Xa = design(S, ['wc_cropland'] + RAIN + TER)[f.params.index]
        Xb = design(shift(S), ['wc_cropland'] + RAIN + TER)[f.params.index]
        return float(((f.predict(Xb) - f.predict(Xa)) * wts).sum())
    g0 = glm_eff(T, wt)
    cids = T.cid.unique(); bs = []
    for _ in range(300):
        pick = rng.choice(cids, len(cids)); parts = []
        for k, c in enumerate(pick):
            p_ = T[T.cid == c].copy(); p_['cid'] = k; parts.append(p_)
        Sb = pd.concat(parts, ignore_index=True); wb = w.reindex(pick).values; wb = np.repeat(wb, [ (T.cid == c).sum() for c in pick ]); wb = wb / wb.sum()
        try: bs.append(glm_eff(Sb, wb))
        except Exception: pass
    res.append(dict(subset=sub_name, rf_offset_effect=rf_eff, glm_offset_effect=g0, glm_lo=np.percentile(bs, 2.5), glm_hi=np.percentile(bs, 97.5), n_boot=len(bs)))
Cc = pd.DataFrame(res); Cc.round(5).to_csv('analysis/round3_model_vs_observed_offset.csv', index=False); print(Cc.round(5).to_string())
# ---------- (d) regulated vs unregulated contributions, replicate reference model, 2081-2100 ----------
T = D.copy(); T['y'] = T.label; M = make_model('rf').fit(T[F], T.y)
X0 = T[['cid', 'year', 'regulated'] + F].copy()
wa = w.reindex(X0.cid).values
def Pm(X, mask):
    p = M.predict_proba(X[F])[:, 1]; ww = wa * mask; return float((p * ww).sum() / ww.sum())
masks = {'All cells': np.ones(len(X0)), 'Unregulated cells': (X0.regulated == 0).values.astype(float), 'Regulated cells': (X0.regulated == 1).values.astype(float)}
rows = []
for (prod, scen, wn, rule), lcf in LCF.items():
    if wn != '2081-2100': continue
    X0L = X0.copy(); X0L[LC] = lcf.reindex(X0L.cid)[LC].values
    for mdl in sorted(N.model.unique()):
        X1 = climate(X0, CF[(mdl, scen, wn)]); X1L = X1.copy(); X1L[LC] = X0L[LC].values
        for mn, mk_ in masks.items():
            p00, p10, p01, p11 = Pm(X0, mk_), Pm(X1, mk_), Pm(X0L, mk_), Pm(X1L, mk_)
            dC, dL = p10 - p00, p01 - p00; dI = p11 - p10 - p01 + p00
            rows.append(dict(subset=mn, product=prod, scen=scen, rule=rule, model=mdl, dC=dC, dL=dL, dI=dI, comb=p11 - p00, sC=100 * abs(dC) / (abs(dC) + abs(dL) + abs(dI))))
R3 = pd.DataFrame(rows)
S3 = R3.groupby(['subset', 'rule']).agg(n_pos=('comb', lambda x: int((x > 0).sum())), n=('comb', 'size'), dC=('dC', 'median'), dL=('dL', 'median'), comb=('comb', 'median'), sC=('sC', 'median')).reset_index()
S3.round(4).to_csv('analysis/round3_regulated_split.csv', index=False); print(S3.round(4).to_string())
