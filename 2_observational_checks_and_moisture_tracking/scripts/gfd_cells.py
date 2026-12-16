"""Aggregate Global Flood Database (v1.4) event rasters to the 0.25-degree NEX-GDDP grid
inside the DEM-delineated Volta Basin. Output: analysis/gfd_cell_event_stats.csv"""
import zipfile, numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.windows import from_bounds
from rasterio import features
basin = gpd.read_file('data/volta_basin.gpkg').geometry.iloc[0]
W, S, E, N = basin.bounds
ev = pd.read_csv('data/gfd_events.csv')
cs = ['GHANA', 'BURKINA', 'TOGO', 'BENIN', 'MALI', 'IVOIRE']
ev = ev[ev.gfd_country_name.str.upper().apply(lambda s: any(c in s for c in cs))]
rows = []
for _, e in ev.iterrows():
    zf = zipfile.ZipFile(e.zip)
    for n in [x for x in zf.namelist() if x.endswith('.tif')]:
        with rasterio.open('/vsizip/' + e.zip + '/' + n) as r:
            b = r.bounds
            if b.left > E or b.right < W or b.bottom > N or b.top < S:
                continue
            win = from_bounds(max(W, b.left), max(S, b.bottom), min(E, b.right), min(N, b.top), r.transform).round_offsets().round_lengths()
            if win.width < 1 or win.height < 1:
                continue
            A = r.read(window=win); tr = r.window_transform(win)
        h, w = A.shape[1:]
        inb = features.geometry_mask([basin], (h, w), tr, invert=True)
        if inb.sum() == 0:
            continue
        fl, du, cv, cp, pw = A
        valid = inb & np.isfinite(fl)
        flood = valid & (fl == 1) & ~(pw == 1)
        xs = tr.c + (np.arange(w) + 0.5) * tr.a; ys = tr.f + (np.arange(h) + 0.5) * tr.e
        ix = np.floor((xs + 7.5) / 0.25).astype(int); iy = np.floor((ys - 4.5) / 0.25).astype(int)
        IX, IY = np.meshgrid(ix, iy)
        cid = IY * 100 + IX
        def agg(mask, val=None):
            c = cid[mask]
            return pd.Series(np.ones(c.size) if val is None else val[mask]).groupby(c).sum()
        nval = agg(valid); nfl = agg(flood); dsum = agg(flood, du); cpsum = agg(valid, np.nan_to_num(cp))
        dmax = pd.Series(du[flood]).groupby(cid[flood]).max()
        df = pd.DataFrame({'n_valid': nval, 'n_flood': nfl, 'dur_sum': dsum, 'clearperc_sum': cpsum, 'dur_max': dmax}).fillna(0)
        df['event_id'] = e.id; df['began'] = e.began; df['ended'] = e.ended; df['tif'] = n
        rows.append(df.reset_index().rename(columns={'index': 'cid'}))
        print(e.id, e.began, n, int(nfl.sum()), flush=True)
out = pd.concat(rows)
out['iy'] = out.cid // 100; out['ix'] = out.cid % 100
out['lat'] = 4.5 + 0.25 * out.iy + 0.125; out['lon'] = -7.5 + 0.25 * out.ix + 0.125
g = out.groupby(['event_id', 'began', 'ended', 'cid', 'lat', 'lon'], as_index=False).agg(n_valid=('n_valid', 'sum'), n_flood=('n_flood', 'sum'), dur_sum=('dur_sum', 'sum'), clearperc_sum=('clearperc_sum', 'sum'), dur_max=('dur_max', 'max'))
import os; os.makedirs('analysis', exist_ok=True)
g.to_csv('analysis/gfd_cell_event_stats.csv', index=False)
