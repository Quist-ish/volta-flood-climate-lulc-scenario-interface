"""Fetch PERSIANN-CDR daily precipitation (0.25 deg) for April-October, subset to the Volta window.
Writes one NetCDF per year: data/persiann/persiann_YYYY.nc"""
import sys, io, urllib.request, numpy as np, h5py, xarray as xr, pandas as pd, concurrent.futures as cf, os, re
B = 'https://noaa-cdr-precip-persiann-pds.s3.amazonaws.com/'
def keys(y):
    t = urllib.request.urlopen(f'{B}?prefix=data/{y}/&max-keys=1000').read().decode()
    return re.findall(r'<Key>([^<]*)</Key>', t)
def get(k):
    for i in range(4):
        try:
            b = urllib.request.urlopen(B + k, timeout=60).read(); break
        except Exception:
            if i == 3: raise
    f = h5py.File(io.BytesIO(b), 'r')
    lat = f['lat'][:]; lon = f['lon'][:]; v = f['precipitation']
    iy = np.where((lat >= 4.5) & (lat <= 15.5))[0]
    ixa = np.where(lon >= 352.5)[0]; ixb = np.where(lon <= 3.5)[0]
    if v.shape[1] == lon.size:   # (time, lon, lat)
        arr = np.concatenate([v[0, ixa[0]:ixa[-1]+1, iy[0]:iy[-1]+1], v[0, ixb[0]:ixb[-1]+1, iy[0]:iy[-1]+1]], axis=0).T
    else:                        # (time, lat, lon)
        arr = np.concatenate([v[0, iy[0]:iy[-1]+1, ixa[0]:ixa[-1]+1], v[0, iy[0]:iy[-1]+1, ixb[0]:ixb[-1]+1]], axis=1)
    arr = arr.astype('float32'); arr[arr < 0] = np.nan
    return arr, lat[iy], np.concatenate([lon[ixa] - 360, lon[ixb]])
os.makedirs('data/persiann', exist_ok=True)
for y in [int(a) for a in sys.argv[1:]]:
    out = f'data/persiann/persiann_{y}.nc'
    if os.path.exists(out): continue
    ks = [k for k in keys(y) if re.search(rf'_{y}(0[4-9]|10)\d\d_', k)]
    with cf.ThreadPoolExecutor(8) as ex: R = list(ex.map(get, ks))
    days = [re.search(r'_(\d{8})_', k).group(1) for k in ks]
    da = xr.DataArray(np.array([r[0] for r in R]), dims=('time', 'lat', 'lon'), coords=dict(time=pd.to_datetime(days), lat=R[0][1], lon=R[0][2]), name='pr', attrs=dict(units='mm d-1', source='PERSIANN-CDR v01r01 (NOAA CDR, AWS open data)'))
    da.sortby('lat').to_netcdf(out); print(y, len(ks), flush=True)
