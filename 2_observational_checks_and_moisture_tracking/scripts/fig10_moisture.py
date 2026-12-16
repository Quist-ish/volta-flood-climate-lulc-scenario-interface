"""Fig. 10: evaporative sources of April-October Volta Basin rainfall (ERA5 + WAM-2layers v3)."""
import numpy as np, pandas as pd, xarray as xr, geopandas as gpd, glob, matplotlib as mpl
mpl.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm, TwoSlopeNorm
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5, 'axes.edgecolor': '#666666', 'axes.linewidth': 0.6,
                     'xtick.color': '#444444', 'ytick.color': '#444444', 'axes.labelcolor': '#191919'})
S = pd.read_csv('analysis/moisture_shares.csv')
G = {'Volta Basin (recycling)': ['Volta Basin (recycling)'], 'West African land': ['West African land'], 'Other land': ['Other land'],
     'Gulf of Guinea': ['Gulf of Guinea'], 'Other tropical & South Atlantic': ['Other tropical & South Atlantic'],
     'Indian Ocean, Mediterranean & N. Atlantic': ['Indian Ocean', 'Mediterranean & North Atlantic'], 'Not attributed (boundary loss, storage)': ['losses', 'storage']}
COL = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#bdbdbd']
for k, v in G.items(): S[k] = S[v].sum(axis=1)
EV = [2003, 2006, 2007, 2009, 2010, 2018]
coast = gpd.read_file('zip://data/ne/ne_10m_coastline.zip').clip((-40, -25, 60, 40)) if os.path.exists('data/ne/ne_10m_coastline.zip') else gpd.GeoDataFrame(geometry=[], crs='EPSG:4326')
if coast.empty: print('Coastline file missing: run get_natural_earth() with internet access, then re-run this cell.')
basin = gpd.read_file('data/volta_basin.gpkg')
fig = plt.figure(figsize=(7.2, 7.2), dpi=300)
# (a) mean source map
ax = fig.add_axes([0.07, 0.56, 0.50, 0.40])
mp = xr.open_dataarray('analysis/moisture_mean_source_map.nc')
levels = [0, 1, 2, 5, 10, 20, 50, 100, 200]
cm = LinearSegmentedColormap.from_list('b', ['#f4f8fd', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'])
pc = ax.pcolormesh(mp.longitude, mp.latitude, mp.values, cmap=cm, norm=BoundaryNorm(levels, cm.N, extend='max'), shading='nearest', rasterized=True)
(coast.plot(ax=ax, color='#555555', lw=0.4) if not coast.empty else None); basin.boundary.plot(ax=ax, color='#ec4647', lw=1.0)
ax.set_xlim(-40, 60); ax.set_ylim(-25, 40); ax.set_aspect('equal')
ax.set_xticks(range(-40, 61, 20)); ax.set_xticklabels([f'{abs(x)}°{"W" if x < 0 else ("E" if x > 0 else "")}' for x in range(-40, 61, 20)])
ax.set_yticks(range(-20, 41, 20)); ax.set_yticklabels([f'{abs(y)}°{"S" if y < 0 else ("N" if y > 0 else "")}' for y in range(-20, 41, 20)])
ax.set_xlabel(''); ax.set_ylabel('')
ax.set_title(f'(a) Mean tracked evaporation, {S[S.exp=="all"].year.nunique()} seasons', loc='left', fontweight='bold', fontsize=8)
cb = fig.colorbar(pc, ax=ax, orientation='horizontal', fraction=0.05, pad=0.09, aspect=40); cb.set_label('mm per April–October season'); cb.outline.set_linewidth(0.4)
# (b) shares by season (stacked bars)
ax = fig.add_axes([0.66, 0.63, 0.32, 0.33])
A = S[S.exp == 'all'].sort_values('year'); y = np.arange(len(A)); left = np.zeros(len(A))
for (k, _), c in zip(G.items(), COL):
    ax.barh(y, A[k], left=left, color=c, height=0.72, edgecolor='white', lw=0.6, label=k); left += A[k].values
ax.set_yticks(y); ax.set_yticklabels([f'{yr}{" •" if yr in EV else ""}' for yr in A.year]); ax.invert_yaxis()
ax.set_xlim(0, 100); ax.set_xlabel('Share of basin rainfall (%)'); ax.spines[['top', 'right']].set_visible(False)
ax.set_title('(b) Source shares (• flood year)', loc='left', fontweight='bold', fontsize=8)
# legend below (b)
h, l = ax.get_legend_handles_labels()
fig.legend(h, l, loc='lower center', bbox_to_anchor=(0.5, 0.005), frameon=False, fontsize=6.6, ncol=3, handlelength=1.2, columnspacing=1.2)
# (c) heavy minus all, normalised
ax = fig.add_axes([0.07, 0.195, 0.44, 0.27])
H = sorted(glob.glob('wam/season_heavy_*.nc'))
if H:
    def norm(f):
        d = xr.open_dataset(f); a = np.cos(np.deg2rad(d.latitude)); return d.e_track / float((d.tagged_precip * a).sum()) * 100
    yrs = [int(f[-7:-3]) for f in H]
    dh = xr.concat([norm(f) for f in H], 'k').mean('k'); da = xr.concat([norm(f'wam/season_all_{yy}.nc') for yy in yrs], 'k').mean('k')
    diff = (dh - da)
    vm = float(np.nanpercentile(np.abs(diff), 99.5))
    pc = ax.pcolormesh(diff.longitude, diff.latitude, diff, cmap='RdBu_r', norm=TwoSlopeNorm(0, -vm, vm), shading='nearest', rasterized=True)
    (coast.plot(ax=ax, color='#555555', lw=0.4) if not coast.empty else None); basin.boundary.plot(ax=ax, color='#191919', lw=0.9)
    ax.set_xlim(-30, 40); ax.set_ylim(-20, 30); ax.set_aspect('equal')
    cax = fig.add_axes([0.10, 0.13, 0.38, 0.012]); cb = fig.colorbar(pc, cax=cax, orientation='horizontal'); cb.set_label('Difference in source share (percentage points per 1° cell)'); cb.outline.set_linewidth(0.4)
    ax.set_xticks(range(-30, 41, 10)); ax.set_xticklabels([f'{abs(x)}°{"W" if x < 0 else ("E" if x > 0 else "")}' for x in range(-30, 41, 10)])
    ax.set_yticks(range(-20, 31, 10)); ax.set_yticklabels([f'{abs(v)}°{"S" if v < 0 else ("N" if v > 0 else "")}' for v in range(-20, 31, 10)])
ax.set_xlabel(''); ax.set_ylabel('')
ax.set_title('(c) Heavy-rain days minus all days', loc='left', fontweight='bold', fontsize=8)
# (d) bars: all vs heavy, six flood years
ax = fig.add_axes([0.62, 0.20, 0.36, 0.27])
cats = ['Volta Basin (recycling)', 'West African land', 'Other land', 'Gulf of Guinea', 'Other tropical & South Atlantic', 'Indian Ocean, Mediterranean & N. Atlantic']
short = ['Basin', 'W. Afr.\nland', 'Other\nland', 'Gulf of\nGuinea', 'Other\nAtlantic', 'Other\noceans']
a6 = S[(S.exp == 'all') & S.year.isin(EV)]; h6 = S[(S.exp == 'heavy') & S.year.isin(EV)]
x = np.arange(len(cats)); w = 0.36
ax.bar(x - w / 2 - 0.01, a6[cats].mean(), w, color='#9dc8f7', label='All days', edgecolor='white', lw=0.5)
if len(h6): ax.bar(x + w / 2 + 0.01, h6[cats].mean(), w, color='#1b64be', label='Heavy-rain days', edgecolor='white', lw=0.5)
ax.set_xticks(x); ax.set_xticklabels(short, fontsize=6.5); ax.set_ylabel('Share of basin rainfall (%)')
ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', color='#e7e7e7', lw=0.5); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=6.6, loc='upper right')
ax.set_title(f'(d) All vs heavy-rain days ({max(len(h6),len(a6))} flood yrs)', loc='left', fontweight='bold', fontsize=8)
fig.savefig('figures/Fig10_moisture_sources.png', dpi=300); print('saved')
