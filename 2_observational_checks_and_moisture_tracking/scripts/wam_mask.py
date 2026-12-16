"""Fractional Volta Basin tagging mask on the 1-degree WAM-2layers grid, plus source-region map."""
import numpy as np, xarray as xr, geopandas as gpd, shapely.geometry as sg
b = gpd.read_file('data/volta_basin.gpkg').to_crs('+proj=cea').geometry.iloc[0]
bw = gpd.read_file('data/volta_basin.gpkg').geometry.iloc[0]
lat = np.arange(45, -41, -1.0); lon = np.arange(-80, 71, 1.0)
M = np.zeros((lat.size, lon.size), dtype='float32')
for i, la in enumerate(lat):
    for j, lo in enumerate(lon):
        bx = sg.box(lo - .5, la - .5, lo + .5, la + .5)
        if bx.intersects(bw):
            cell = gpd.GeoSeries([bx], crs='EPSG:4326').to_crs('+proj=cea').iloc[0]
            M[i, j] = cell.intersection(b).area / cell.area
da = xr.DataArray(M, dims=('latitude', 'longitude'), coords=dict(latitude=lat, longitude=lon), name='tagging_region')
da.to_netcdf('wam/volta_mask_1deg.nc')
print('mask sum (1-deg cells)', M.sum(), 'n>0', (M > 0).sum())
