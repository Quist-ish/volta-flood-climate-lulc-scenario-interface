"""(i) NEX-GDDP-CMIP6 historical vs PERSIANN-CDR, 1985-2014 (magnitude, upper quantiles, extremes);
(ii) direct 2061-2080 climate vs mean of 2041-2060 and 2081-2100 (the paper's estimate);
(iii) cellwise transfer factors for 2061-2080 for the authors' frozen model.
Outputs analysis/nex_vs_persiann.csv, nex_2061_2080_check.csv, nex_2061_2080_summary.json, nex_window_changes.csv,
Data/transfer_factors_2061_2080.csv"""
import numpy as np, pandas as pd, json, os
IDX = ['PRCPTOT', 'Rx1day', 'R10mm', 'R20mm', 'SDII']
C = pd.read_csv('analysis/cells025.csv')[['cid', 'area_km2']]; w = C.set_index('cid').area_km2; w = w / w.sum()
N = pd.read_csv('analysis/nex_indices_cell_year.csv'); Pn = pd.read_csv('analysis/persiann_indices_cell_year.csv'); Pn['cid'] = Pn.cid.astype(int)
H = N[N.scen == 'historical']; Ph = Pn[Pn.year.between(1985, 2014)]
def bmean(df):  # basin area-weighted mean of the cell climatology
    c = df.groupby('cid')[IDX].mean(); return c.mul(w.reindex(c.index), axis=0).sum() / w.reindex(c.index).sum()
def q90(df, v):
    c = df.groupby('cid')[v].quantile(0.9); return float((c * w.reindex(c.index)).sum() / w.reindex(c.index).sum())
ref = bmean(Ph); rows = []
for m, g in H.groupby('model'):
    if g.year.nunique() < 30: continue
    b = bmean(g); r = dict(model=m)
    for v in IDX: r[f'{v}_bias_pct'] = (b[v] - ref[v]) / ref[v] * 100
    r['Rx1day_q90_bias_pct'] = (q90(g, 'Rx1day') - q90(Ph, 'Rx1day')) / q90(Ph, 'Rx1day') * 100
    r['f_Rx1day_gt50'] = (g.Rx1day > 50).mean(); r['f_R20mm_gt15'] = (g.R20mm > 15).mean()
    # spatial pattern correlation of PRCPTOT climatology
    a = g.groupby('cid').PRCPTOT.mean(); p = Ph.groupby('cid').PRCPTOT.mean(); r['PRCPTOT_spatial_r'] = a.corr(p.reindex(a.index))
    rows.append(r)
V = pd.DataFrame(rows); V.loc[len(V)] = dict(model='PERSIANN-CDR', f_Rx1day_gt50=(Ph.Rx1day > 50).mean(), f_R20mm_gt15=(Ph.R20mm > 15).mean())
V.to_csv('analysis/nex_vs_persiann.csv', index=False); print(V.round(3).to_string())
# (ii) windows
win = {'2041-2060': (2041, 2060), '2061-2080': (2061, 2080), '2081-2100': (2081, 2100)}
F = N[N.scen != 'historical']; rows, cell = [], []
for (m, s), g in F.groupby(['model', 'scen']):
    hm = H[H.model == m]
    if hm.year.nunique() < 30: continue
    clim = {}
    for k, (a, b) in win.items():
        gg = g[g.year.between(a, b)]
        if gg.year.nunique() < 20: break
        clim[k] = gg.groupby('cid')[IDX].mean()
    if len(clim) < 3: continue
    h = hm.groupby('cid')[IDX].mean(); est = (clim['2041-2060'] + clim['2081-2100']) / 2; d = clim['2061-2080']
    for v in IDX:
        cd = (est[v] - d[v]).abs() / d[v].abs().clip(lower=1e-6) * 100       # cellwise % difference of the climatology
        bd, be, bh = (d[v] * w).sum(), (est[v] * w).sum(), (h[v] * w).sum()
        rows.append(dict(model=m, scen=s, index=v, cell_absdiff_pct_median=cd.median(), cell_absdiff_pct_p95=cd.quantile(0.95),
                         basin_direct=bd, basin_est=be, basin_hist=bh, basin_change_direct_pct=(bd - bh) / bh * 100,
                         basin_change_est_pct=(be - bh) / bh * 100, change_spatial_r=(d[v] - h[v]).corr(est[v] - h[v])))
        for k in win: rows[-1][f'change_{k}_pct'] = ((clim[k][v] * w).sum() - bh) / bh * 100
    # transfer factors (ratios for PRCPTOT, Rx1day, SDII; differences for R10mm, R20mm)
    tf = pd.DataFrame({'cid': d.index, 'model': m, 'scen': s})
    for v in ['PRCPTOT', 'Rx1day', 'SDII']: tf[f'{v}_ratio'] = (d[v] / h[v]).values
    for v in ['R10mm', 'R20mm']: tf[f'{v}_diff_days'] = (d[v] - h[v]).values
    cell.append(tf)
X = pd.DataFrame(rows); X.to_csv('analysis/nex_2061_2080_check.csv', index=False)
if cell: os.makedirs('analysis', exist_ok=True); pd.concat(cell).to_csv('analysis/transfer_factors_2061_2080_direct.csv', index=False)
if len(X):
    pr = X[X['index'] == 'PRCPTOT']
    sm = dict(n_model_scen=int(len(pr)), cell_absdiff_median_all=float(X.cell_absdiff_pct_median.median()),
              cell_absdiff_p95_all=float(X.cell_absdiff_pct_p95.median()),
              by_index=X.groupby('index')[['cell_absdiff_pct_median', 'cell_absdiff_pct_p95', 'change_spatial_r']].median().round(3).to_dict(),
              prcptot_sign_agree=int((np.sign(pr.basin_change_direct_pct) == np.sign(pr.basin_change_est_pct)).sum()),
              prcptot_change_ensmed={s: {k: round(float(g[k].median()), 2) for k in ['change_2041-2060_pct', 'change_2061-2080_pct', 'change_2081-2100_pct', 'basin_change_est_pct']} for s, g in pr.groupby('scen')},
              prcptot_change_absdiff_pp=float((pr.basin_change_direct_pct - pr.basin_change_est_pct).abs().median()),
              prcptot_change_absdiff_pp_max=float((pr.basin_change_direct_pct - pr.basin_change_est_pct).abs().max()))
    json.dump(sm, open('analysis/nex_2061_2080_summary.json', 'w'), indent=1); print(json.dumps(sm, indent=1))
