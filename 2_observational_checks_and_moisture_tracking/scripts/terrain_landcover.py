"""Cell-level terrain (Copernicus GLO-90 DEM at 1/300 deg) and ESA WorldCover 2020 class fractions
on the 0.25-degree analytical grid. HAND is computed with pysheds (channels: >=100 upstream cells, ~14 km2).
Output: analysis/cell_terrain_landcover.csv, data/hand300.tif"""
import numpy as np
if not hasattr(np, 'in1d'): np.in1d = np.isin
import pandas as pd, rasterio, geopandas as gpd
from rasterio.enums import Resampling
from rasterio import features
from pysheds.grid import Grid
cells = gpd.read_file('data/cells025.gpkg')
basin = gpd.read_file('data/volta_basin.gpkg').geometry.iloc[0]
grid = Grid.from_raster('data/dem300.tif')
dem = grid.read_raster('data/dem300.tif')
d2 = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
fdir = grid.flowdir(d2); acc = grid.accumulation(fdir)
hand = grid.compute_hand(fdir, d2, acc > 100)
H = np.asarray(hand, dtype='float32'); A = np.asarray(acc, dtype='float64'); Z = np.asarray(dem, dtype='float32')
with rasterio.open('data/dem300.tif') as r:
    tr = r.transform; prof = r.profile
with rasterio.open('data/hand300.tif', 'w', **prof) as d: d.write(H, 1)
# slope (degrees) from the DEM
lat = tr.f + (np.arange(Z.shape[0]) + 0.5) * tr.e
dy = abs(tr.e) * 111320.0; dx = tr.a * 111320.0 * np.cos(np.deg2rad(lat))[:, None]
gy, gx = np.gradient(Z.astype('float64'))
slope = np.degrees(np.arctan(np.hypot(gx / dx, gy / dy)))
pix_km2 = (dy * dx) / 1e6
inb = features.geometry_mask([basin], Z.shape, tr, invert=True)
lon = tr.c + (np.arange(Z.shape[1]) + 0.5) * tr.a
IX = np.floor((lon + 7.5) / 0.25).astype(int)[None, :].repeat(Z.shape[0], 0)
IY = np.floor((lat - 4.5) / 0.25).astype(int)[:, None].repeat(Z.shape[1], 1)
cid = IY * 100 + IX
m = inb
df = pd.DataFrame({'cid': cid[m], 'z': Z[m], 'hand': H[m], 'lt5': (H[m] < 5).astype(float), 'slope': slope[m], 'upa_km2': (A * pix_km2)[m]})
g = df.groupby('cid')
T = pd.DataFrame({'elev_m': g.z.mean(), 'hand_m': g.hand.mean(), 'hand_p10_m': g.hand.quantile(0.10),
                  'frac_hand_lt5': g.lt5.mean(), 'slope_deg': g.slope.mean(),
                  'log10_upa_km2': np.log10(g.upa_km2.max())}).reset_index()
# ESA WorldCover 2020 (v100), read at 1/16 overview resolution (~160 m), nearest sampling
tiles = [(la, lo) for la in (3, 6, 9, 12) for lo in (-9, -6, -3, 0)]
cls_map = {10: 'forest', 95: 'forest', 20: 'ssg', 30: 'ssg', 90: 'wetland', 40: 'cropland', 50: 'urban', 60: 'barren', 80: 'water'}
parts = []
for la, lo in tiles:
    nm = f"N{la:02d}{'W' if lo < 0 else 'E'}{abs(lo):03d}"
    url = f"https://esa-worldcover.s3.amazonaws.com/v100/2020/map/ESA_WorldCover_10m_2020_v100_{nm}_Map.tif"
    try:
        with rasterio.open(url) as r:
            f = 16
            a = r.read(1, out_shape=(r.height // f, r.width // f), resampling=Resampling.nearest)
            t2 = r.transform * r.transform.scale(r.width / a.shape[1], r.height / a.shape[0])
    except Exception as e:
        print('skip', nm, e); continue
    la_ = t2.f + (np.arange(a.shape[0]) + 0.5) * t2.e; lo_ = t2.c + (np.arange(a.shape[1]) + 0.5) * t2.a
    mk = features.geometry_mask([basin], a.shape, t2, invert=True)
    if mk.sum() == 0: continue
    ix = np.floor((lo_ + 7.5) / 0.25).astype(int); iy = np.floor((la_ - 4.5) / 0.25).astype(int)
    C = (iy[:, None] * 100 + ix[None, :])
    parts.append(pd.DataFrame({'cid': C[mk], 'cls': a[mk]}))
    print(nm, int(mk.sum()), flush=True)
L = pd.concat(parts, ignore_index=True)
L['c'] = L.cls.map(cls_map).fillna('other')
F = pd.crosstab(L.cid.values, L.c.values, normalize='index').rename_axis('cid').add_prefix('wc_').reset_index()
out = cells.drop(columns='geometry').merge(T, on='cid', how='left').merge(F, on='cid', how='left')
out.to_csv('analysis/cell_terrain_landcover.csv', index=False)
print(out.describe().T[['mean', 'min', 'max']])
