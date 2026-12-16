"""GFD cell-year label diagnostics (flooded fraction, duration, observation support) and
the share of flood-positive cell-years in reservoir-regulated cells (Lake Volta and main stems
downstream of Akosombo/Kpong, Bagre and Kompienga dams, traced on the DEM flow directions)."""
import numpy as np
if not hasattr(np, 'in1d'): np.in1d = np.isin
import pandas as pd, rasterio, json
from pysheds.grid import Grid
cells = pd.read_csv('analysis/cell_terrain_landcover.csv')
s = pd.read_csv('analysis/gfd_cell_event_stats.csv')
s['m'] = s.began.str[5:7].astype(int); s['year'] = s.began.str[:4].astype(int)
s = s[(s.m >= 4) & (s.m <= 10) & s.cid.isin(cells.cid)]
YRS = [2001, 2003, 2006, 2007, 2009, 2010, 2018]
y = s.groupby(['year', 'cid'], as_index=False).agg(n_valid=('n_valid', 'max'), n_flood=('n_flood', 'sum'), dur_sum=('dur_sum', 'sum'), dur_max=('dur_max', 'max'), clearperc_sum=('clearperc_sum', 'max'))
full = pd.MultiIndex.from_product([YRS, cells.cid], names=['year', 'cid']).to_frame(index=False)
L = full.merge(y, on=['year', 'cid'], how='left').fillna({'n_valid': 0, 'n_flood': 0, 'dur_sum': 0, 'dur_max': 0, 'clearperc_sum': 0})
# GFD pixel ~ 0.0022458 deg; pixel area depends on latitude
L = L.merge(cells[['cid', 'lat', 'lon', 'area_km2']], on='cid')
px_km2 = (0.002245788 * 111.32) ** 2 * np.cos(np.deg2rad(L.lat))
L['flood_km2'] = L.n_flood * px_km2
L['flood_frac'] = L.flood_km2 / L.area_km2
L['mean_dur_d'] = np.where(L.n_flood > 0, L.dur_sum / L.n_flood.clip(lower=1), 0)
L['clear_perc'] = np.where(L.n_valid > 0, L.clearperc_sum / L.n_valid.clip(lower=1), np.nan)
L['label'] = (L.n_flood > 0).astype(int)
# regulated cells: trace downstream from dams on flow directions; lake = WorldCover water > 5%
grid = Grid.from_raster('data/dem300.tif'); dem = grid.read_raster('data/dem300.tif')
d2 = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
fdir = grid.flowdir(d2); acc = grid.accumulation(fdir)
dams = {'Akosombo/Kpong': (0.06, 6.30), 'Bagre': (-0.55, 11.48), 'Kompienga': (0.70, 11.08)}
dirmap = (64, 128, 1, 2, 4, 8, 16, 32)
mv = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
tr = grid.affine; F = np.asarray(fdir); A = np.asarray(acc)
reg = {}
for name, (x, yv) in dams.items():
    xs, ys = grid.snap_to_mask(acc > 20000, (x, yv))
    col = int((xs - tr.c) / tr.a); row = int((ys - tr.f) / tr.e)
    path = set()
    for _ in range(200000):
        cid = int(np.floor((tr.f + (row + .5) * tr.e - 4.5) / .25)) * 100 + int(np.floor((tr.c + (col + .5) * tr.a + 7.5) / .25))
        path.add(cid)
        d = F[row, col]
        if d not in mv: break
        dr, dc = mv[d]; row += dr; col += dc
        if not (0 <= row < F.shape[0] and 0 <= col < F.shape[1]): break
    reg[name] = sorted(c for c in path if c in set(cells.cid))
lake = set(cells.loc[cells.wc_water > 0.05, 'cid'])
regcells = set().union(*reg.values()) | lake
cells['regulated'] = cells.cid.isin(regcells).astype(int)
cells['reg_lake'] = cells.cid.isin(lake).astype(int)
for k, v in reg.items(): cells['down_' + k.split('/')[0]] = cells.cid.isin(v).astype(int)
L = L.merge(cells[['cid', 'regulated', 'reg_lake']], on='cid')
L.to_csv('analysis/gfd_labels_celly.csv', index=False)
cells.to_csv('analysis/cell_terrain_landcover.csv', index=False)
P = L[L.label == 1]
out = dict(
    n_cellyears=len(L), n_pos=int(L.label.sum()), n_neg=int((L.label == 0).sum()), prevalence=round(L.label.mean(), 4),
    pos_by_year=L.groupby('year').label.sum().to_dict(),
    flood_frac_pos_quantiles={q: round(float(P.flood_frac.quantile(q)), 5) for q in (0.1, 0.25, 0.5, 0.75, 0.9)},
    pos_frac_ge_0001=int((P.flood_frac >= 0.001).sum()), pos_frac_ge_001=int((P.flood_frac >= 0.01).sum()), pos_frac_ge_005=int((P.flood_frac >= 0.05).sum()),
    single_pixel_pos=int((P.n_flood == 1).sum()), pos_le_5px=int((P.n_flood <= 5).sum()),
    dur_pos_median=float(P.mean_dur_d.median()), dur_pos_p90=float(P.mean_dur_d.quantile(.9)),
    share_floodarea_top10pct_cells=round(float(P.flood_km2.sort_values(ascending=False).head(int(len(P) * .1)).sum() / P.flood_km2.sum()), 3),
    regulated_cells=int(cells.regulated.sum()), regulated_area_share=round(float(cells.loc[cells.regulated == 1, 'area_km2'].sum() / cells.area_km2.sum()), 4),
    lake_cells=len(lake), reg_counts={k: len(v) for k, v in reg.items()},
    pos_in_regulated=int(P.regulated.sum()), pos_share_regulated=round(float(P.regulated.mean()), 4),
    floodarea_share_regulated=round(float(P.loc[P.regulated == 1, 'flood_km2'].sum() / P.flood_km2.sum()), 4),
    pos_share_regulated_by_year=P.groupby('year').regulated.mean().round(3).to_dict(),
    floodarea_share_regulated_by_year=(P[P.regulated == 1].groupby('year').flood_km2.sum() / P.groupby('year').flood_km2.sum()).round(3).fillna(0).to_dict(),
    total_flood_km2_by_year=P.groupby('year').flood_km2.sum().round(1).to_dict(),
)
json.dump(out, open('analysis/label_regulation_summary.json', 'w'), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
