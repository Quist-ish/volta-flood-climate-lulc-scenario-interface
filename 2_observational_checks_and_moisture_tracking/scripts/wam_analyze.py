"""Season source shares from WAM-2layers backtracking outputs -> analysis/moisture_shares.csv, moisture_summary.json"""
import numpy as np, pandas as pd, xarray as xr, glob, json, os
R = xr.open_dataset('wam/source_regions_1deg.nc'); names = R.attrs['names'].split('|')
keys = [k for k in R.data_vars if k != 'land_frac']
a = np.cos(np.deg2rad(R.latitude))  # relative cell area
rows = []
for f in sorted(glob.glob('wam/season_*_*.nc')):
    d = xr.open_dataset(f); exp, yr = d.attrs['experiment'], int(d.attrs['year'])
    P = float((d.tagged_precip * a).sum()); E = d.e_track * a
    r = dict(exp=exp, year=yr, tagged=P, tracked=float(E.sum()) / P * 100, losses=float((d.losses * a).sum()) / P * 100,
             storage=float((d.s_track_end * a).sum()) / P * 100)
    r['closure_err'] = abs(100 - r['tracked'] - r['losses'] - r['storage'])
    for k, nm in zip(keys, names): r[nm] = float((E * R[k]).sum()) / P * 100
    r['land'] = float((E * R.land_frac).sum()) / P * 100
    rows.append(r)
S = pd.DataFrame(rows).sort_values(['exp', 'year']); S.to_csv('analysis/moisture_shares.csv', index=False)
pd.set_option('display.width', 250); print(S.round(1).to_string())
# mean source map (mm per season) for 'all'
al = sorted(glob.glob('wam/season_all_*.nc'))
if al:
    mp = xr.concat([xr.open_dataset(f).e_track for f in al], 'season').mean('season')
    mp.to_netcdf('analysis/moisture_mean_source_map.nc')
