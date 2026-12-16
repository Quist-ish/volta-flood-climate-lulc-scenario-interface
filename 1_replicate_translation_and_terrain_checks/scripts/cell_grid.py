"""0.25-degree analytical grid (NEX-GDDP-CMIP6 native) intersected with the Volta Basin polygon."""
import numpy as np, pandas as pd, geopandas as gpd, shapely.geometry as sg
basin = gpd.read_file('data/volta_basin.gpkg')
cells = []
for iy in range(0, 44):
    for ix in range(0, 44):
        x0, y0 = -7.5 + 0.25 * ix, 4.5 + 0.25 * iy
        cells.append(dict(cid=iy * 100 + ix, ix=ix, iy=iy, lon=x0 + 0.125, lat=y0 + 0.125, geometry=sg.box(x0, y0, x0 + 0.25, y0 + 0.25)))
g = gpd.GeoDataFrame(cells, crs='EPSG:4326')
eq = '+proj=cea'
g['cell_km2'] = g.to_crs(eq).area / 1e6
inter = gpd.overlay(g, basin[['geometry']], how='intersection')
inter['area_km2'] = inter.to_crs(eq).area / 1e6
g = g.merge(inter[['cid', 'area_km2']], on='cid', how='inner')
g = g[g.area_km2 > 0.01]
g.to_file('data/cells025.gpkg')
g.drop(columns='geometry').to_csv('analysis/cells025.csv', index=False)
print(len(g), 'cells; basin area', round(g.area_km2.sum()))
