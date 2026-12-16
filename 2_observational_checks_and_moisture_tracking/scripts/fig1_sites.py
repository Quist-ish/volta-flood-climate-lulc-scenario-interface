"""Fig. 1: Volta Basin location, topography, reservoirs and the 0.25-degree analytical grid."""
import numpy as np, pandas as pd, geopandas as gpd, rasterio, matplotlib
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
from rasterio import features
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8})
basin = gpd.read_file('data/volta_basin.gpkg')
cty = gpd.read_file('zip://data/ne/ne_10m_admin_0_countries.zip')
cty50 = gpd.read_file('zip://data/ne/ne_50m_admin_0_countries.zip')
lakes = gpd.read_file('zip://data/ne/ne_10m_lakes.zip')
cells = gpd.read_file('data/cells025.gpkg')
ct = pd.read_csv('analysis/cell_terrain_landcover.csv')
cells = cells.merge(ct[['cid', 'regulated', 'reg_lake']], on='cid')
with rasterio.open('data/dem300.tif') as r:
    Z = r.read(1); tr = r.transform; ext = (r.bounds.left, r.bounds.right, r.bounds.bottom, r.bounds.top)
with rasterio.open('data/acc300.tif') as r:
    A = r.read(1)
inb = features.geometry_mask(basin.geometry, Z.shape, tr, invert=True)
fig = plt.figure(figsize=(7.2, 4.6))
# (a) locator
axa = fig.add_axes([0.02, 0.55, 0.2, 0.38])
afr = cty50[cty50.CONTINENT == 'Africa']
afr.plot(ax=axa, color='#ececec', edgecolor='#9a9a9a', lw=0.3)
basin.plot(ax=axa, color='#257de0', lw=0)
axa.add_patch(Rectangle((-6, 5), 9, 10, fill=False, ec='#191919', lw=0.8))
axa.set_xlim(-19, 53); axa.set_ylim(-36, 38); axa.set_xticks([]); axa.set_yticks([])
axa.set_title('(a) Location', loc='left', fontsize=8, fontweight='bold')
# legend panel under locator
axl = fig.add_axes([0.01, 0.04, 0.22, 0.45]); axl.axis('off')
# (b) topography and hydrography
axb = fig.add_axes([0.25, 0.06, 0.37, 0.88])
ls = LightSource(azdeg=315, altdeg=45)
Zm = np.where(inb, Z, np.nan)
hs = ls.hillshade(np.where(inb, Z, 0).astype(float), vert_exag=8, dx=370, dy=370)
axb.imshow(np.where(inb, hs, np.nan), extent=ext, cmap='Greys_r', alpha=0.45, zorder=1)
im = axb.imshow(Zm, extent=ext, cmap='terrain', vmin=-50, vmax=800, alpha=0.75, zorder=2)
riv = np.where(inb & (A > 3000), 1.0, np.nan)
axb.imshow(riv, extent=ext, cmap=matplotlib.colors.ListedColormap(['#1f5fa8']), interpolation='nearest', zorder=3)
lk = gpd.clip(lakes, basin)
lk.plot(ax=axb, color='#8fc3f2', edgecolor='#1f5fa8', lw=0.3, zorder=4)
cty.boundary.plot(ax=axb, color='#555555', lw=0.5, ls='--', zorder=5)
basin.boundary.plot(ax=axb, color='#191919', lw=1.0, zorder=6)
dams = {'Akosombo/Kpong': (0.06, 6.30, -72, -3), 'Bagre': (-0.55, 11.48, -30, 6), 'Kompienga': (0.70, 11.08, 6, 4)}
for n, (x, y, dx, dy) in dams.items():
    axb.plot(x, y, marker='^', ms=6, color='#ec4647', mec='white', mew=0.6, zorder=8)
    axb.annotate(n, (x, y), xytext=(dx, dy), textcoords='offset points', fontsize=7, zorder=9,
                 bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85))
labels = {'BURKINA FASO': (-2.3, 12.6), 'GHANA': (-1.6, 8.9), 'TOGO': (1.05, 9.4), 'BENIN': (2.45, 10.0), "CÔTE\nD'IVOIRE": (-4.9, 8.4), 'MALI': (-5.0, 14.3)}
for t, (x, y) in labels.items():
    axb.text(x, y, t, fontsize=6.5, color='#333333', ha='center', zorder=7, style='italic', bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.8))
axb.text(-0.9, 7.3, 'Lake\nVolta', fontsize=6.5, color='#1f5fa8', ha='center', zorder=7, bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.8))
axb.set_xlim(-6, 3); axb.set_ylim(5.5, 14.8); axb.set_aspect('equal')
axb.set_xticks([-5, -3, -1, 1]); axb.set_xticklabels(['5°W', '3°W', '1°W', '1°E'])
axb.set_yticks([6, 8, 10, 12, 14]); axb.set_yticklabels([f'{v}°N' for v in [6, 8, 10, 12, 14]])
axb.set_title('(b) Topography, rivers and reservoirs', loc='left', fontsize=8, fontweight='bold')
# scale bar 200 km at ~ 6 N
kmdeg = 111.32 * np.cos(np.deg2rad(6))
axb.plot([-5.6, -5.6 + 200 / kmdeg], [5.85, 5.85], color='#191919', lw=2, zorder=9)
axb.text(-5.6 + 100 / kmdeg, 5.95, '200 km', ha='center', fontsize=6.5)
cax = fig.add_axes([0.03, 0.08, 0.17, 0.025])
cb = fig.colorbar(im, cax=cax, orientation='horizontal'); cb.set_label('Elevation (m a.s.l.)', fontsize=7); cb.ax.tick_params(labelsize=6.5)
# (c) analytical grid
axc = fig.add_axes([0.63, 0.06, 0.36, 0.88])
cells.plot(ax=axc, color='#f2f2f2', edgecolor='#bdbdbd', lw=0.25)
cells[cells.regulated == 1].plot(ax=axc, color='#f47230', edgecolor='#bdbdbd', lw=0.25)
cells[cells.reg_lake == 1].plot(ax=axc, color='#6a4ce2', edgecolor='#bdbdbd', lw=0.25)
basin.boundary.plot(ax=axc, color='#191919', lw=1.0)
axc.set_xlim(-6, 3); axc.set_ylim(5.5, 14.8); axc.set_aspect('equal')
axc.set_xticks([-5, -3, -1, 1]); axc.set_xticklabels(['5°W', '3°W', '1°W', '1°E']); axc.set_yticks([])
axc.set_title('(c) 0.25° analytical grid', loc='left', fontsize=8, fontweight='bold')
h = [Line2D([], [], color='#191919', lw=1.0, label='Volta Basin boundary'),
     Line2D([], [], color='#555555', lw=0.5, ls='--', label='National boundary'),
     Line2D([], [], color='#1f5fa8', lw=1.2, label='River (>400 km² upstream)'),
     Patch(fc='#8fc3f2', ec='#1f5fa8', lw=0.3, label='Lake / reservoir'),
     Line2D([], [], marker='^', ls='', color='#ec4647', ms=6, label='Dam'),
     Patch(fc='#f2f2f2', ec='#bdbdbd', label='Grid cell (594)'),
     Patch(fc='#6a4ce2', label='Reservoir cell (water >5%; 31)'),
     Patch(fc='#f47230', label='Main stem below a dam (43)')]
axl.legend(handles=h, loc='upper left', fontsize=6.3, frameon=False, borderaxespad=0, handlelength=1.6)
for a in (axa, axb, axc): a.set_xlabel(''); a.set_ylabel('')
fig.savefig('figures/Fig1_study_area.png', dpi=400)
