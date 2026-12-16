"""AMJJASO ETCCDI indices from NEX-GDDP-CMIP6 daily pr for the 594 basin cells.
Caches one CSV row block per file in analysis/nex_idx/ ; concatenates to analysis/nex_indices_cell_year.csv"""
import numpy as np, pandas as pd, xarray as xr, glob, os
C = pd.read_csv('analysis/cells025.csv'); os.makedirs('analysis/nex_idx', exist_ok=True)
def idx(pr):  # pr: (day, cell) mm/d
    wet = pr >= 1
    tot = np.where(wet, pr, 0).sum(0)
    nw = wet.sum(0)
    return dict(PRCPTOT=tot, Rx1day=np.nanmax(pr, 0), R10mm=(pr >= 10).sum(0), R20mm=(pr >= 20).sum(0), SDII=np.where(nw > 0, tot / np.maximum(nw, 1), 0))
for f in sorted(glob.glob('data/nex/pr_*.nc')):
    o = 'analysis/nex_idx/' + os.path.basename(f).replace('.nc', '.csv')
    if os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(f): continue
    _, mdl, scen, yr = os.path.basename(f)[:-3].split('_')
    d = xr.open_dataset(f)
    iy = np.round((C.lat.values - float(d.lat[0])) / 0.25).astype(int); ix = np.round((C.lon.values - float(d.lon[0])) / 0.25).astype(int)
    pr = d.pr.values[:, iy, ix].astype('float64')
    if np.isnan(pr).all(0).any(): print('nan cells', f, np.isnan(pr).all(0).sum())
    r = pd.DataFrame(idx(pr)); r.insert(0, 'cid', C.cid.values); r.insert(0, 'year', int(yr)); r.insert(0, 'scen', scen); r.insert(0, 'model', mdl)
    r.to_csv(o, index=False)
A = pd.concat([pd.read_csv(f) for f in sorted(glob.glob('analysis/nex_idx/*.csv'))])
A.to_csv('analysis/nex_indices_cell_year.csv', index=False); print(A.groupby(['model', 'scen']).year.nunique().unstack())
