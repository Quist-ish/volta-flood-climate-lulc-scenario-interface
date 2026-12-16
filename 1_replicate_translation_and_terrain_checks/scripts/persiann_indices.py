"""AMJJASO ETCCDI-type rainfall indices per 0.25-degree cell and year from PERSIANN-CDR."""
import numpy as np, pandas as pd, xarray as xr, glob
cells = pd.read_csv('analysis/cells025.csv')
rows = []
for f in sorted(glob.glob('data/persiann/persiann_*.nc')):
    d = xr.open_dataset(f).pr
    y = int(f[-7:-3])
    for _, c in cells.iterrows():
        v = d.sel(lat=c.lat, lon=c.lon, method='nearest').values
        v = v[np.isfinite(v)]
        wet = v[v >= 1]
        rows.append(dict(cid=c.cid, year=y, PRCPTOT=wet.sum(), Rx1day=v.max() if v.size else np.nan, R10mm=(v >= 10).sum(), R20mm=(v >= 20).sum(), SDII=wet.mean() if wet.size else 0, ndays=v.size))
pd.DataFrame(rows).to_csv('analysis/persiann_indices_cell_year.csv', index=False)
