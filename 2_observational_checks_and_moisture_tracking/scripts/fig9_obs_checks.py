"""Fig. 9: Independent observational checks: observed flood frequency, regulation, terrain vs cropland, held-out skill."""
import numpy as np, pandas as pd, geopandas as gpd, matplotlib, json
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5})
cells = gpd.read_file('data/cells025.gpkg'); basin = gpd.read_file('data/volta_basin.gpkg')
L = pd.read_csv('analysis/gfd_labels_celly.csv'); C = pd.read_csv('analysis/cell_terrain_landcover.csv')
fq = L.groupby('cid').label.mean().rename('freq').reset_index()
g = cells.merge(fq, on='cid').merge(C[['cid', 'regulated']], on='cid')
fig = plt.figure(figsize=(7.2, 6.4))
a = fig.add_axes([0.04, 0.50, 0.40, 0.45])
cmap = matplotlib.colormaps['Blues']
g.plot(ax=a, column='freq', cmap=cmap, vmin=0, vmax=1, edgecolor='#d9d9d9', lw=0.2)
g[g.regulated == 1].boundary.plot(ax=a, color='#f47230', lw=0.9)
basin.boundary.plot(ax=a, color='#191919', lw=0.8)
a.set_xlabel(''); a.set_ylabel(''); a.set_xlim(-5.8, 2.8); a.set_ylim(5.6, 14.6); a.set_aspect('equal'); a.set_xticks([]); a.set_yticks([])
for s in a.spines.values(): s.set_visible(False)
a.set_title('(a) Observed flood frequency, 7 event years', loc='left', fontweight='bold')
sm = matplotlib.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.Normalize(0, 1))
cax = fig.add_axes([0.06, 0.52, 0.16, 0.015]); cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
cb.set_label('Share of event years flooded', fontsize=6.5); cb.ax.tick_params(labelsize=6)
a.legend(handles=[Patch(fc='none', ec='#f47230', lw=1.2, label='Regulated cell')], loc='upper left', bbox_to_anchor=(0.0, 0.16), frameon=False, fontsize=6.5)
# (b) flood frequency by HAND tercile and cropland tercile
S = pd.read_csv('analysis/confounding_stratified_freq.csv', index_col=0)
b = fig.add_axes([0.56, 0.56, 0.41, 0.37])
x = np.arange(3); w = 0.26; cols = ['#b9d6f5', '#6aa8ec', '#1f5fa8']
for k, (cl, c) in enumerate(zip(['low', 'mid', 'high'], cols)):
    b.bar(x + (k - 1) * (w + 0.02), S.loc[['low', 'mid', 'high'], cl].values, width=w, color=c, label=f'{cl} cropland')
b.set_xticks(x); b.set_xticklabels(['Low HAND', 'Mid HAND', 'High HAND']); b.set_ylabel('Share of event years flooded')
b.set_title('(b) Flood frequency by terrain and cropland', loc='left', fontweight='bold')
b.legend(title='WorldCover cropland tercile', fontsize=6.5, title_fontsize=6.5, frameon=False, loc='upper right')
b.set_ylim(0, 0.32)
# (c) held-out skill
R = pd.read_csv('analysis/confounding_rf_folds.csv')
order = ['terrain only', 'LC only', 'terrain+LC', 'rain+terrain', 'rain+LC', 'rain+terrain+LC', 'rain+terrain+LC(perm within HAND x UPA strata)', 'excl. regulated: rain+terrain', 'excl. regulated: rain+terrain+LC']
lab = ['Terrain', 'Land cover', 'Terrain + LC', 'Rain + terrain', 'Rain + LC', 'Rain + terrain + LC', 'Same, LC shuffled\nwithin terrain strata', 'No regulated cells:\nrain + terrain', 'No regulated cells:\nrain + terrain + LC']
c_ = fig.add_axes([0.20, 0.07, 0.30, 0.36]); d_ = fig.add_axes([0.66, 0.07, 0.30, 0.36])
for ax, met, ttl in [(c_, 'auc', '(c) Held-out ROC-AUC'), (d_, 'pr_skill', '(d) Held-out PR skill')]:
    for i, e in enumerate(order):
        v = R[R.exp == e][met]
        ax.plot([v.min(), v.max()], [i, i], color='#9bbbe6', lw=2.5, solid_capstyle='round')
        ax.plot(v.median(), i, 'o', color='#1f5fa8', ms=5, mec='white', mew=0.6)
    ax.set_yticks(range(len(order))); ax.set_ylim(len(order) - 0.5, -0.5)
    ax.set_title(ttl, loc='left', fontweight='bold'); ax.grid(axis='x', color='#e6e6e6', lw=0.6)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
c_.set_yticklabels(lab, fontsize=6.5); d_.set_yticklabels(lab, fontsize=6.5)
c_.set_xlim(0.7, 1.0); d_.set_xlim(0, 0.9)
c_.set_xlabel('Median (dot) and range over held-out event years'); d_.set_xlabel('(PR-AUC − prevalence) / (1 − prevalence)')
for s in ('top', 'right'): b.spines[s].set_visible(False)
fig.savefig('figures/Fig9_observational_checks.png', dpi=400)
