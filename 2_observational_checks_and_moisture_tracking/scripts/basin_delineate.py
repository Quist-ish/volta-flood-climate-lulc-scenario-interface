"""Mosaic Copernicus GLO-90 DEM, aggregate to 1/300 deg and delineate the Volta basin
above the estuary (Ada). Outputs: data/volta_basin.gpkg, data/dem300.tif, data/acc300.tif"""
import glob, numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.merge import merge
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from pysheds.grid import Grid
from pysheds.sview import Raster, ViewFinder
import geopandas as gpd, shapely.geometry as sg
from rasterio import features
fs = sorted(glob.glob('data/dem90/*.tif'))
W, S, E, N = -7, 4, 4, 16
res = 1/300
nx, ny = int((E-W)/res), int((N-S)/res)
arr, tr = merge(fs, bounds=(W, S, E, N), res=res, resampling=Resampling.average, nodata=-9999)
dem = arr[0].astype('float32')
dem[dem == -9999] = 0.0   # ocean -> sea level
prof = dict(driver='GTiff', height=dem.shape[0], width=dem.shape[1], count=1, dtype='float32', crs='EPSG:4326', transform=tr, compress='deflate')
with rasterio.open('data/dem300.tif', 'w', **prof) as d: d.write(dem, 1)
grid = Grid.from_raster('data/dem300.tif')
r = grid.read_raster('data/dem300.tif')
r = grid.fill_pits(r); r = grid.fill_depressions(r); r = grid.resolve_flats(r)
fdir = grid.flowdir(r)
acc = grid.accumulation(fdir)
# snap outlet near Ada estuary
x0, y0 = 0.63, 5.80
xs, ys = grid.snap_to_mask(acc > 300000, (x0, y0))
print('snapped outlet', xs, ys, 'acc', acc[grid.nearest_cell(xs, ys)[::-1]] if False else '')
catch = grid.catchment(x=xs, y=ys, fdir=fdir, xytype='coordinate')
m = np.asarray(catch).astype('uint8')
shapes = [sg.shape(g) for g, v in features.shapes(m, transform=tr) if v == 1]
poly = max(shapes, key=lambda p: p.area)
gdf = gpd.GeoDataFrame(geometry=[poly], crs='EPSG:4326')
area = gdf.to_crs('+proj=cea').area.iloc[0] / 1e6
print('basin area km2', round(area))
gdf['area_km2'] = area
gdf.to_file('data/volta_basin.gpkg')
a = np.asarray(acc).astype('float32')
with rasterio.open('data/acc300.tif', 'w', **prof) as d: d.write(a, 1)
fd = np.asarray(fdir).astype('int16'); p2 = dict(prof, dtype='int16')
with rasterio.open('data/fdir300.tif', 'w', **p2) as d: d.write(fd, 1)
