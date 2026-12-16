"""Fig. S16: diagnostics of the rebuilt GFD flood labels."""
import numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5, 'axes.edgecolor': '#666666', 'axes.linewidth': 0.6})
L = pd.read_csv('analysis/gfd_labels_celly.csv'); P = L[L.label == 1]
T = pd.read_csv('analysis/label_threshold_folds.csv')
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.5), dpi=300, gridspec_kw=dict(wspace=0.42, left=0.07, right=0.99, bottom=0.2, top=0.86))
a = axs[0]; bins = np.logspace(-5, 0, 26)
a.hist(P.flood_frac.clip(lower=1e-5), bins=bins, color='#257de0', edgecolor='white', lw=0.5); a.set_xscale('log')
for v, t in [(0.001, '0.1%'), (0.01, '1%')]:
    a.axvline(v, color='#191919', lw=0.8, ls='--'); a.text(v * 1.15, a.get_ylim()[1] * 0.92, t, fontsize=6.5, va='top')
a.set_xlabel('Flooded fraction of cell (positive cell-years)'); a.set_ylabel('Cell-years')
a.set_title(f'(a) Flooded fraction (n = {len(P)})', loc='left', fontweight='bold', fontsize=8)
a = axs[1]; a.hist(P.mean_dur_d.clip(upper=20), bins=np.arange(0, 21, 1), color='#257de0', edgecolor='white', lw=0.5)
a.set_xlabel('Mean inundation duration (days; ≥20 pooled)'); a.set_ylabel('Cell-years')
a.set_title('(b) Flood duration', loc='left', fontweight='bold', fontsize=8)
a = axs[2]; order = ['any pixel', '>=0.1% of cell', '>=1% of cell']; lab = ['Any pixel', '≥0.1%', '≥1%']
for i, k in enumerate(order):
    g = T[T.label == k]
    for j, (m, c) in enumerate([('auc', '#257de0'), ('pr_skill', '#f47230')]):
        x = i + (j - 0.5) * 0.3
        a.plot([x] * len(g), g[m], 'o', ms=3, color=c, alpha=0.55, mec='none')
        a.plot([x - 0.1, x + 0.1], [g[m].median()] * 2, color=c, lw=2)
a.set_xticks(range(3)); a.set_xticklabels(lab); a.set_xlabel('Label definition'); a.set_ylim(0, 1)
a.plot([], [], 'o', color='#257de0', label='ROC-AUC'); a.plot([], [], 'o', color='#f47230', label='PR skill')
a.legend(frameon=False, fontsize=6.5, loc='lower left'); a.grid(axis='y', color='#e7e7e7', lw=0.5); a.set_axisbelow(True)
a.set_title('(c) Held-out skill', loc='left', fontweight='bold', fontsize=8)
for a in axs: a.spines[['top', 'right']].set_visible(False)
fig.savefig('figures/FigS16_label_diagnostics.png', dpi=300); print('ok')
