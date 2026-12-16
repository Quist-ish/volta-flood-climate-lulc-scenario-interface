"""Run WAM-2layers v3 backward tracking for Volta Basin precipitation, April-October of one year.
Experiment 'all': all precipitation over the basin. Experiment 'heavy': only precipitation on days
when basin-mean ERA5 precipitation is in the top 10% of AMJJASO days of that year.
Usage: python wam_run.py YEAR [all|heavy]"""
import os
BASE = os.environ.get('VOLTA_BASE', os.getcwd())
import sys, os, numpy as np, pandas as pd, xarray as xr, glob
from wam2layers.tracking.backtrack import run_experiment
Y, EXP = int(sys.argv[1]), sys.argv[2]
base = f'{BASE}/wam'
mask = xr.open_dataarray(f'{base}/volta_mask_1deg.nc')
out = f'{base}/out_{EXP}_{Y}'; os.makedirs(out, exist_ok=True)
region = f'{base}/volta_mask_1deg.nc'
if EXP == 'heavy':
    fs = sorted(glob.glob(f'{BASE}/era5_wam/{Y}-0[4-9]-*.nc') + glob.glob(f'{BASE}/era5_wam/{Y}-10-*.nc'))
    w = mask / mask.sum()
    days, pm = [], []
    for f in fs:
        d = xr.open_dataset(f)
        pm.append(float((d.precip.mean('time') * w).sum()) * 86400); days.append(pd.Timestamp(os.path.basename(f)[:10]))
    pm = pd.Series(pm, index=days); thr = pm.quantile(0.9)
    heavy = pm[pm >= thr].index
    times = pd.date_range(f'{Y}-03-01', f'{Y}-10-31 21:00', freq='3h')
    flag = np.isin(times.normalize(), heavy).astype('float32')
    tr = xr.DataArray(flag[:, None, None] * mask.values[None], dims=('time', 'latitude', 'longitude'), coords=dict(time=times, latitude=mask.latitude, longitude=mask.longitude), name='tagging_region')
    region = f'{out}/tagging_heavy_{Y}.nc'; tr.to_netcdf(region)
    pm.to_csv(f'{out}/basin_daily_precip_{Y}.csv')
cfg = f"""preprocessed_data_folder: {BASE}/era5_wam
output_folder: {out}
tagging_region: {region}
tracking_direction: backward
tracking_domain: null
tracking_start_date: "{Y}-03-01T00:00"
tracking_end_date: "{Y}-10-31T21:00"
tagging_start_date: "{Y}-04-01T00:00"
tagging_end_date: "{Y}-10-31T21:00"
input_frequency: '3h'
timestep: 1800
output_frequency: '1D'
level_type: pressure_levels
levels: [50, 1000]
periodic_boundary: false
kvf: 3
calendar: proleptic_gregorian
preprocess_start_date: "{Y}-03-01T00:00"
preprocess_end_date: "{Y}-10-31T21:00"
filename_template: /unused/{{year}}_{{variable}}.nc
restart: false
parallel_preprocess: false
parallel_processes: 1
"""
open(f'{out}/config.yaml', 'w').write(cfg)
run_experiment(f'{out}/config.yaml')
# aggregate: season-total e_track (mm), tagged precip, losses
ds = xr.open_mfdataset(f'{out}/backtrack_*.nc', combine='nested', concat_dim='time', data_vars='minimal')
agg = xr.Dataset({v: ds[v].sum('time') for v in ['e_track', 'tagged_precip', 'losses', 'gains']})
agg['s_track_end'] = (ds['s_track_upper_restart'] + ds['s_track_lower_restart']).isel(time=-1) if False else (ds['s_track_upper_restart'] + ds['s_track_lower_restart']).sortby('time').isel(time=0)
agg.attrs['year'] = Y; agg.attrs['experiment'] = EXP
agg.load().to_netcdf(f'{base}/season_{EXP}_{Y}.nc')
print('done', Y, EXP, flush=True)
