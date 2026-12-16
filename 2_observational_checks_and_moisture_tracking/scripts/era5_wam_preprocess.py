"""Build WAM-2layers preprocessed input (3-hourly, 1 degree) from ARCO-ERA5.

States and winds: ARCO-ERA5 1-degree conservative hourly store (37 pressure levels).
Evaporation and 2-m dewpoint: ARCO-ERA5 0.25-degree hourly store, block-averaged to 1 degree.
Output follows the WAM-2layers v3 preprocessed format (one file per day).
Usage: python era5_wam_preprocess.py YEAR [YEAR ...]
"""
import os
BASE = os.environ.get('VOLTA_BASE', os.getcwd())
import sys, os, time, types, logging
import numpy as np, pandas as pd, xarray as xr
import concurrent.futures as cf
import threading
WLOCK = threading.Lock()
from scipy.ndimage import convolve
from wam2layers.preprocessing.pressure_levels import (extend_pressurelevels,
    interp_dp_midpoints, mask_below_surface_data)
from wam2layers.preprocessing.utils import calculate_humidity

OUT = os.environ.get('WAM_IN', f'{BASE}/era5_wam')
LAT_N, LAT_S, LON_W, LON_E = 45, -40, -80, 70
LEVELS = [50, 70, 100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 550, 600, 650,
          700, 750, 775, 800, 825, 850, 875, 900, 925, 950, 975, 1000]
cfg = types.SimpleNamespace(pressure_boundary_factor=0.72878581, pressure_boundary_offset=7438.803223)
SO = dict(token='anon')
D1 = xr.open_zarr('gs://gcp-public-data-arco-era5/ar/1959-2022-1h-360x181_equiangular_with_poles_conservative.zarr', chunks=None, storage_options=SO)
D25 = xr.open_zarr('gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3', chunks=None, storage_options=SO)
T1 = pd.DatetimeIndex(D1.time.values); T25 = pd.DatetimeIndex(D25.time.values)
lon1 = D1.longitude.values; lat1 = D1.latitude.values
# domain index sets on the 1-degree grid (lon 0..359)
lon_dom = np.arange(LON_W, LON_E + 1); lat_dom = np.arange(LAT_N, LAT_S - 1, -1)
ix1 = np.array([int(l % 360) for l in lon_dom]); iy1 = np.array([int(np.abs(lat1 - l).argmin()) for l in lat_dom])
# 0.25 grid: lat 90..-90, lon 0..359.75; take domain +-0.5 margin
lat25 = D25.latitude.values; lon25 = D25.longitude.values
iy25 = np.where((lat25 <= LAT_N + 0.5) & (lat25 >= LAT_S - 0.5))[0]
lon_need = np.arange(LON_W - 0.5, LON_E + 0.5 + 0.01, 0.25)
ix25 = np.array([int(round((l % 360) / 0.25)) for l in lon_need])
w = np.array([0.5, 1, 1, 1, 0.5]); K = np.outer(w, w) / 16.0

def to1deg(a):  # a: (..., lat25 desc, lon_need)
    out = []
    for s in a.reshape(-1, a.shape[-2], a.shape[-1]):
        c = convolve(s, K, mode='nearest')
        out.append(c[2::4, 2::4])
    return np.array(out).reshape(a.shape[:-2] + out[0].shape)

def get1(var, i0, n, lev=False):
    da = D1[var].isel(time=slice(i0, i0 + n))
    if lev:
        da = da.sel(level=LEVELS)
    a = da.values  # time,(level),lon,lat  (store dims time, level, longitude, latitude)
    a = a[..., ix1, :][..., iy1]
    return np.swapaxes(a, -1, -2)  # -> time,(level),lat,lon

def get25(var, i):
    a = D25[var].isel(time=i).values
    a = a[iy25][:, ix25]
    return to1deg(a)

def do_day(day):
    fn = f"{OUT}/{day:%Y-%m-%d}_fluxes_storages.nc"
    if os.path.exists(fn):
        return fn
    tstates = pd.date_range(day, periods=8, freq='3h')
    i1 = T1.get_loc(day - pd.Timedelta('1h'))  # hour -1 .. 22 (24 hours)
    i25 = T25.get_loc(day - pd.Timedelta('1h'))
    with cf.ThreadPoolExecutor(16) as ex:
        fut = {v: ex.submit(get1, v, i1, 24, lev) for v, lev in [('u_component_of_wind', 1), ('v_component_of_wind', 1), ('specific_humidity', 1), ('surface_pressure', 0), ('10m_u_component_of_wind', 0), ('10m_v_component_of_wind', 0), ('total_precipitation', 0)]}
        fe = [ex.submit(get25, 'evaporation', i25 + k) for k in range(24)]
        fd = [ex.submit(get25, '2m_dewpoint_temperature', i25 + 1 + 3 * k) for k in range(8)]
        R = {k: f.result() for k, f in fut.items()}
        E = np.array([f.result() for f in fe]); D2 = np.array([f.result() for f in fd])
    st = np.arange(1, 24, 3)  # positions of hours 0,3,...,21 in the -1..22 window
    tp = np.array([R['total_precipitation'][s - 1:s + 2].sum(0) for s in st])
    ev = np.array([E[s - 1:s + 2].sum(0) for s in st])
    precip = (np.maximum(tp, 0) + np.maximum(ev, 0)) * 1000.0 / (3 * 3600.0)  # kg m-2 s-1
    evap = np.abs(np.minimum(ev, 0)) * 1000.0 / (3 * 3600.0)
    ps = R['surface_pressure'][st]
    coords = dict(latitude=lat_dom.astype(float), longitude=lon_dom.astype(float))
    dsl = []
    for k in range(8):
        lev = xr.Dataset({n: (('level', 'latitude', 'longitude'), R[v][st[k]]) for n, v in [('u', 'u_component_of_wind'), ('v', 'v_component_of_wind'), ('q', 'specific_humidity')]}, coords=dict(level=np.array(LEVELS) * 100.0, **coords))
        sfc = xr.Dataset({'ps': (('latitude', 'longitude'), ps[k]), 'us': (('latitude', 'longitude'), R['10m_u_component_of_wind'][st[k]]), 'vs': (('latitude', 'longitude'), R['10m_v_component_of_wind'][st[k]])}, coords=coords)
        sfc['qs'] = calculate_humidity(xr.DataArray(D2[k], dims=('latitude', 'longitude'), coords=coords), sfc['ps'])
        L, pb = extend_pressurelevels(lev, sfc, cfg)
        L, dp = interp_dp_midpoints(L)
        L = mask_below_surface_data(L, sfc['ps'])
        cw = L['q'] * dp / 9.80665
        up = L['p'] < pb.broadcast_like(L['p']); lo = ~up
        fx = L['u'] * cw; fy = L['v'] * cw
        ds = xr.Dataset({'fx_upper': fx.where(up).sum('level'), 'fy_upper': fy.where(up).sum('level'),
                         'fx_lower': fx.where(lo).sum('level'), 'fy_lower': fy.where(lo).sum('level'),
                         's_upper': cw.where(up).sum('level'), 's_lower': cw.where(lo).sum('level'),
                         'evap': (('latitude', 'longitude'), evap[k]), 'precip': (('latitude', 'longitude'), precip[k])})
        dsl.append(ds.expand_dims(time=[tstates[k]]))
    out = xr.concat(dsl, 'time').astype('float32')
    units = dict(fx_upper='kg m-1 s-1', fy_upper='kg m-1 s-1', fx_lower='kg m-1 s-1', fy_lower='kg m-1 s-1', s_upper='kg m-2', s_lower='kg m-2', evap='kg m-2 s-1', precip='kg m-2 s-1')
    for v, u in units.items():
        out[v].attrs['units'] = u
    out.attrs.update(title='ARCO-ERA5 preprocessed for WAM-2layers (1 deg, 3-hourly)', source='ARCO-ERA5 (Carver and Merose, 2023); ERA5 (Hersbach et al., 2020)')
    enc = {v: dict(zlib=True, complevel=4) for v in out.data_vars}
    enc['time'] = {'units': 'seconds since 1900-01-01'}
    with WLOCK:
        out.to_netcdf(fn + '.tmp', encoding=enc, unlimited_dims=['time'])
    os.replace(fn + '.tmp', fn)
    return fn

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for y in [int(a) for a in sys.argv[1:]]:
        days = pd.date_range(f'{y}-02-28', f'{y}-11-01', freq='D')
        t0 = time.time()
        with cf.ThreadPoolExecutor(3) as ex:
            for fn in ex.map(do_day, days):
                pass
        print(y, 'done', round(time.time() - t0), 's', flush=True)
