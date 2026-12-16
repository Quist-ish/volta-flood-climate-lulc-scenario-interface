"""Replicate translation experiment (second reviewer round).
A replicate random forest (PERSIANN-CDR rainfall, Copernicus-DEM terrain, ESA WorldCover 2020 land cover, rebuilt GFD labels)
is frozen and driven by NEX-GDDP-CMIP6 change factors (7 models, 2041-2060, 2061-2080, 2081-2100, SSP2-4.5/SSP5-8.5) and by
future land cover from a second product (CMIP6 ESM land-cover fractions: EC-Earth3-Veg, MPI-ESM1-2-HR) supplied through three
translation rules: additive baseline harmonization (delta), composition-preserving harmonization (ratio), direct substitution.
Sensitivities: recalibration (isotonic, fitted on leave-one-year-out predictions), stricter labels (>=0.1%, >=1%),
observation-support screening, exclusion of regulated cells, alternative learner (gradient boosting).
Outputs: analysis/replicate_experiment_models.csv (per climate model), analysis/replicate_experiment_summary.csv"""
import numpy as np, pandas as pd, xarray as xr, itertools, json
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
rng = np.random.default_rng(0)
L = pd.read_csv('analysis/gfd_labels_celly.csv'); C = pd.read_csv('analysis/cell_terrain_landcover.csv')
R = pd.read_csv('analysis/persiann_indices_cell_year.csv'); R['cid'] = R.cid.astype(int)
N = pd.read_csv('analysis/nex_indices_cell_year.csv')
RAIN = ['PRCPTOT', 'Rx1day', 'R10mm', 'R20mm', 'SDII']; TER = ['hand_m', 'elev_m', 'slope_deg', 'log10_upa_km2']
LC = ['wc_forest', 'wc_ssg', 'wc_wetland', 'wc_cropland', 'wc_urban', 'wc_barren']; F = RAIN + TER + LC
D = L[['year', 'cid', 'label', 'flood_frac', 'n_valid']].merge(R, on=['cid', 'year']).merge(C, on='cid')
D['obs_frac'] = (D.n_valid / (D.cell_km2 / 0.0625)).clip(0, 1)
cells = C.set_index('cid'); w = cells.area_km2 / cells.area_km2.sum()
# ---------- future land cover from the ESM products ----------
MAP = {'wc_forest': ['treeFrac'], 'wc_ssg': ['shrubFrac', 'grassFrac'], 'wc_cropland': ['cropFrac'], 'wc_barren': ['baresoilFrac']}
def esm_cells(prod, scen):
    d = xr.open_dataset(f'data/esm_lc/{prod}_{scen}.nc')
    la, lo = xr.DataArray(cells.lat.values, dims='c'), xr.DataArray(cells.lon.values, dims='c')
    out = {}
    for k, vs in MAP.items():
        a = sum(d[v] for v in vs) / 100.0
        b = a.interp(lat=la, lon=lo).values; nn = a.sel(lat=la, lon=lo, method='nearest').values
        out[k] = np.where(np.isnan(b), nn, b)          # (time, cell)
    return {k: pd.DataFrame(v, index=d.time.values, columns=cells.index) for k, v in out.items()}
WIN = {'2041-2060': (2041, 2060), '2061-2080': (2061, 2080), '2081-2100': (2081, 2100)}
def translate(base, ref, fut, rule):
    """base: WorldCover fractions (DataFrame cells x 6 classes); ref/fut: ESM fractions for mapped classes (Series per class)."""
    new = base.copy()
    mk = list(MAP)
    if rule == 'direct':
        for k in mk: new[k] = fut[k]
    elif rule == 'delta':
        for k in mk: new[k] = base[k] + (fut[k] - ref[k])
    elif rule == 'ratio':
        tot = base[mk].sum(1)
        r = pd.DataFrame({k: np.where(ref[k] > 0.01, fut[k] / ref[k].clip(lower=0.01), 1.0) for k in mk}, index=base.index).clip(0, 5)
        s = base[mk].div(tot.replace(0, np.nan), axis=0).fillna(0) * r
        s = s.div(s.sum(1).replace(0, np.nan), axis=0).fillna(0)
        for k in mk: new[k] = s[k] * tot
    new[LC] = new[LC].clip(0, 1)
    new[LC] = new[LC].astype('float64'); sm = new[LC].sum(1); new.loc[sm > 1, LC] = new.loc[sm > 1, LC].div(sm[sm > 1], axis=0)   # proportional closure
    return new
LCF = {}; OSR = []
base_lc = cells[LC]
for prod in ['EC', 'MPI']:
    for scen in ['ssp245', 'ssp585']:
        E = esm_cells(prod, scen)
        ref = {k: E[k].loc[2018:2022].mean() for k in MAP}
        for wn, (a, b) in WIN.items():
            fut = {k: E[k].loc[a:b].mean() for k in MAP}
            for rule in ['delta', 'ratio', 'direct']:
                LCF[(prod, scen, wn, rule)] = translate(base_lc, ref, fut, rule)
            for k in ['wc_ssg', 'wc_cropland', 'wc_forest']:
                off = float((w * (ref[k] - base_lc[k])).sum()); chg = float((w * (fut[k] - ref[k])).sum())
                OSR.append(dict(product=prod, scen=scen, window=wn, cls=k, offset_pp=100 * off, change_pp=100 * chg, osr=abs(off) / max(abs(chg), 1e-9), same_sign=np.sign(off) == np.sign(chg)))
pd.DataFrame(OSR).to_csv('analysis/replicate_osr.csv', index=False)
# ---------- climate change factors ----------
H = N[N.scen == 'historical'].groupby(['model', 'cid'])[RAIN].mean()
CF = {}
for (m, s), g in N[N.scen != 'historical'].groupby(['model', 'scen']):
    for wn, (a, b) in WIN.items():
        f = g[g.year.between(a, b)].groupby('cid')[RAIN].mean(); h = H.loc[m]
        CF[(m, s, wn)] = dict(ratio=(f[['PRCPTOT', 'Rx1day', 'SDII']] / h[['PRCPTOT', 'Rx1day', 'SDII']]).clip(0.5, 2.0), diff=f[['R10mm', 'R20mm']] - h[['R10mm', 'R20mm']])
def climate(X, cf):
    Y = X.copy(); r = cf['ratio'].reindex(Y.cid).values; d = cf['diff'].reindex(Y.cid).values
    Y[['PRCPTOT', 'Rx1day', 'SDII']] = Y[['PRCPTOT', 'Rx1day', 'SDII']].values * r
    Y[['R10mm', 'R20mm']] = np.clip(Y[['R10mm', 'R20mm']].values + d, 0, None)
    Y['R20mm'] = np.minimum(Y.R20mm, Y.R10mm); return Y
# ---------- configurations ----------
def make_model(kind):
    if kind == 'rf': return RandomForestClassifier(500, class_weight='balanced_subsample', min_samples_leaf=3, n_jobs=4, random_state=0)
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, class_weight='balanced', random_state=0)
CONF = {
 'Reference (any flooded pixel)': dict(label='any', kind='rf'),
 'Recalibrated (isotonic, out-of-fold)': dict(label='any', kind='rf', recal=True),
 'Label: >=0.1% of cell flooded': dict(label='p01', kind='rf'),
 'Label: >=1% of cell flooded': dict(label='p1', kind='rf'),
 'Observation-support screening': dict(label='any', kind='rf', screen=True),
 'Regulated cells excluded': dict(label='any', kind='rf', noreg=True),
 'Gradient boosting learner': dict(label='any', kind='gb'),
}
rows, diag = [], []
for cname, cf_ in CONF.items():
    T = D.copy()
    T['y'] = {'any': T.label, 'p01': ((T.label == 1) & (T.flood_frac >= 0.001)).astype(int), 'p1': ((T.label == 1) & (T.flood_frac >= 0.01)).astype(int)}[cf_['label']]
    if cf_.get('screen'): T = T[~((T.y == 0) & (T.obs_frac < 0.5))]
    if cf_.get('noreg'): T = T[T.regulated == 0]
    # out-of-fold predictions for calibration diagnostics and recalibration
    oof = pd.Series(np.nan, index=T.index)
    for yr in sorted(T.year.unique()):
        tr, te = T.year != yr, T.year == yr
        oof[te] = make_model(cf_['kind']).fit(T.loc[tr, F], T.loc[tr, 'y']).predict_proba(T.loc[te, F])[:, 1]
    ok = T.year != 2001
    lr = LogisticRegression(C=1e6).fit(np.log(oof[ok].clip(1e-4, 1 - 1e-4) / (1 - oof[ok].clip(1e-4, 1 - 1e-4))).values[:, None], T.y[ok])
    auc = np.median([roc_auc_score(T.y[T.year == yr], oof[T.year == yr]) for yr in sorted(T.year.unique()) if T.y[T.year == yr].sum() >= 5])
    iso = IsotonicRegression(out_of_bounds='clip').fit(oof, T.y) if cf_.get('recal') else None
    diag.append(dict(config=cname, n=len(T), positives=int(T.y.sum()), median_auc=auc, calib_slope=float(lr.coef_[0, 0]), calib_intercept=float(lr.intercept_[0])))
    M = make_model(cf_['kind']).fit(T[F], T.y)
    # evaluation domain: all event-year rows retained in this configuration
    X0 = T[['cid', 'year'] + F].copy(); wt = w.reindex(X0.cid).values; wt = wt / wt.sum()
    def P(X):
        p = M.predict_proba(X[F])[:, 1]
        if iso is not None: p = iso.predict(p)
        return float((p * wt).sum())
    p00 = P(X0)
    lc_cache = {}
    for (prod, scen, wn, rule), lcf in LCF.items():
        X0L = X0.copy(); X0L[LC] = lcf.reindex(X0L.cid)[LC].values; p01 = P(X0L); lc_cache[(prod, scen, wn, rule)] = p01
        for mdl in sorted(N.model.unique()):
            cf = CF[(mdl, scen, wn)]
            X1 = climate(X0, cf); p10 = P(X1)
            X1L = X1.copy(); X1L[LC] = X0L[LC].values; p11 = P(X1L)
            dC, dL = p10 - p00, p01 - p00; dI = p11 - p10 - p01 + p00; tot = abs(dC) + abs(dL) + abs(dI)
            rows.append(dict(config=cname, product=prod, scen=scen, window=wn, rule=rule, model=mdl, p00=p00, dC=dC, dL=dL, dI=dI, comb=p11 - p00,
                             sC=100 * abs(dC) / tot, sL=100 * abs(dL) / tot, sI=100 * abs(dI) / tot))
    print(cname, 'done', flush=True)
A = pd.DataFrame(rows); A.to_csv('analysis/replicate_experiment_models.csv', index=False)
pd.DataFrame(diag).to_csv('analysis/replicate_experiment_diagnostics.csv', index=False)
S = A.groupby(['config', 'product', 'scen', 'window', 'rule']).agg(dC=('dC', 'median'), dL=('dL', 'median'), dI=('dI', 'median'), comb=('comb', 'median'),
      sC=('sC', 'median'), n_neg=('comb', lambda x: int((x < 0).sum())), n_models=('comb', 'size')).reset_index()
S.to_csv('analysis/replicate_experiment_summary.csv', index=False)
print(pd.DataFrame(diag).round(3).to_string()); print(pd.read_csv('analysis/replicate_osr.csv').round(2).to_string())
