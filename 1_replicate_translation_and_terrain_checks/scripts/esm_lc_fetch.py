"""Second future land-cover product: CMIP6 ESM land-cover fractions (Eyr) from the Pangeo CMIP6 archive on GCS.
EC-Earth3-Veg r12i1p1f1 (0.7 deg) and MPI-ESM1-2-HR r1i1p1f1 (0.94 deg), ssp245 and ssp585, 2015-2100."""
import xarray as xr, gcsfs
fs = gcsfs.GCSFileSystem(token='anon')
base = {'EC': 'gs://cmip6/CMIP6/ScenarioMIP/EC-Earth-Consortium/EC-Earth3-Veg/{s}/r12i1p1f1/Eyr/{v}/gr/v20200925/',
        'MPI': 'gs://cmip6/CMIP6/ScenarioMIP/DKRZ/MPI-ESM1-2-HR/{s}/r1i1p1f1/Eyr/{v}/gn/v20190710/'}
for k, b in base.items():
    for s in ['ssp245', 'ssp585']:
        out = {}
        for v in ['treeFrac', 'shrubFrac', 'grassFrac', 'cropFrac', 'baresoilFrac']:
            d = xr.open_zarr(fs.get_mapper(b.format(s=s, v=v)), consolidated=True)
            da = d[v].drop_vars([c for c in d[v].coords if c not in ('time', 'lat', 'lon')])
            da = da.assign_coords(lon=((da.lon + 180) % 360) - 180).sortby('lon').sel(lat=slice(2, 18), lon=slice(-10, 6)).load()
            da['time'] = da.time.dt.year; out[v] = da
        ds = xr.Dataset(out); ds.to_netcdf(f'data/esm_lc/{k}_{s}.nc'); print(k, s, dict(ds.sizes), int(ds.time[0]), int(ds.time[-1]))
