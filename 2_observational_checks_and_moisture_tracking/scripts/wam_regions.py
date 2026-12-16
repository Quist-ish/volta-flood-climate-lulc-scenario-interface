"""Source-region masks on the 1-degree WAM grid: land fraction from Natural Earth 50m countries (10x10 subsampling)."""
import numpy as np, xarray as xr, geopandas as gpd
from shapely import contains_xy
from shapely.ops import unary_union
m = xr.open_dataarray('wam/volta_mask_1deg.nc')
lat, lon = m.latitude.values, m.longitude.values
land = unary_union(gpd.read_file('zip://data/ne/ne_50m_admin_0_countries.zip').geometry.values)
off = (np.arange(10) + 0.5) / 10 - 0.5
LA, LO = np.meshgrid(lat, lon, indexing='ij')
frac = np.zeros(LA.shape)
for a in off:
    for b in off:
        frac += contains_xy(land, LO + b, LA + a)
frac /= 100
basin = m.values
wa_box = (LA >= 0) & (LA <= 25) & (LO >= -20) & (LO < 15)
ocean = 1 - frac
gog = (LA >= -6) & (LA < 7) & (LO >= -10) & (LO < 12)                  # Gulf of Guinea / eastern equatorial Atlantic
atl = (LO < 20) & (LA < 23.5) & ~((LO > 30)) & ~gog                    # rest of tropical and South Atlantic
io = (LO >= 20) & (LA < 30)                                             # Indian Ocean (incl. Red Sea, Arabian Sea)
R = {
 'Volta Basin (recycling)': basin,
 'West African land': np.clip(frac * wa_box - basin, 0, None),
 'Other land': frac * ~wa_box,
 'Gulf of Guinea': ocean * gog,
 'Other tropical & South Atlantic': ocean * atl,
 'Indian Ocean': ocean * io,
 'Mediterranean & North Atlantic': ocean * ~(gog | atl | io),
}
tot = sum(R.values())
print('max partition error', float(np.abs(tot - 1).max()))
ds = xr.Dataset({k.replace(' ', '_').replace('&', 'and').replace('(', '').replace(')', ''): (('latitude', 'longitude'), v.astype('float32')) for k, v in R.items()}, coords=m.coords)
ds['land_frac'] = (('latitude', 'longitude'), frac.astype('float32'))
ds.attrs['names'] = '|'.join(R.keys())
ds.to_netcdf('wam/source_regions_1deg.nc'); print(list(ds.data_vars))
