"""Fetch one NEX-GDDP-CMIP6 daily pr file (v2.0 preferred), keep the Volta window
(4.5-15.5N, 7.5W-3.5E) for April-October, and delete the global file.
Usage: python nex_fetch.py MODEL SCEN YEAR"""
import os
BASE = os.environ.get('VOLTA_BASE', os.getcwd())
import sys, os, subprocess, numpy as np, h5py, cftime, xarray as xr
M, S, Y = sys.argv[1], sys.argv[2], int(sys.argv[3])
out = f"{BASE}/data/nex/pr_{M}_{S}_{Y}.nc"
if os.path.exists(out): sys.exit(0)
grid = 'gr' if M.startswith('IPSL') else ('gr1' if M.startswith('INM') else 'gn')
base = f"https://nex-gddp-cmip6.s3.us-west-2.amazonaws.com/NEX-GDDP-CMIP6/{M}/{S}/r1i1p1f1/pr/pr_day_{M}_{S}_r1i1p1f1_{grid}_{Y}"
tmp = f"{BASE}/data/tmp_nex/{M}_{S}_{Y}.nc"
ver = None
for suf in ['_v2.0.nc', '_v1.1.nc', '.nc']:
    if subprocess.run(['curl', '-sf', '--retry', '3', '-o', tmp, base + suf]).returncode == 0:
        ver = suf; break
if ver is None:
    print('MISSING', M, S, Y, flush=True); sys.exit(1)
f = h5py.File(tmp, 'r')
lat = f['lat'][:]; lon = f['lon'][:]
tv = f['time']; units = tv.attrs['units'].decode() if isinstance(tv.attrs['units'], bytes) else tv.attrs['units']
cal = tv.attrs.get('calendar', b'standard'); cal = cal.decode() if isinstance(cal, bytes) else cal
dates = cftime.num2date(tv[:], units, cal)
mon = np.array([d.month for d in dates]); it = np.where((mon >= 4) & (mon <= 10))[0]
iy = np.where((lat >= 4.5) & (lat <= 15.5))[0]
ixa = np.where(lon >= 352.5)[0]; ixb = np.where(lon <= 3.5)[0]
d = f['pr']
a = d[it[0]:it[-1] + 1, iy[0]:iy[-1] + 1, ixa[0]:ixa[-1] + 1]
b = d[it[0]:it[-1] + 1, iy[0]:iy[-1] + 1, ixb[0]:ixb[-1] + 1]
arr = np.concatenate([a, b], axis=2).astype('float64'); arr[arr > 1e10] = np.nan; arr *= 86400.0
lons = np.concatenate([lon[ixa] - 360, lon[ixb]])
tstr = [dates[i].strftime('%Y-%m-%d') for i in it]
da = xr.DataArray(arr.astype('float32'), dims=('day', 'lat', 'lon'), coords=dict(day=tstr, lat=lat[iy], lon=lons), name='pr',
                  attrs=dict(units='mm d-1', source_file=os.path.basename(base + ver), calendar=cal))
f.close(); os.remove(tmp)
da.to_netcdf(out)
