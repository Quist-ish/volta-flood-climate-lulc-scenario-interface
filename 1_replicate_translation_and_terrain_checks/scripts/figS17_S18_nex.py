"""Fig. S17 (NEX vs PERSIANN) and Fig. S18 (direct vs estimated 2061-2080)."""
import numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5, 'axes.edgecolor': '#666666', 'axes.linewidth': 0.6})
IDX = ['PRCPTOT', 'Rx1day', 'R10mm', 'R20mm', 'SDII']
V = pd.read_csv('analysis/nex_vs_persiann.csv'); V = V[V.model != 'PERSIANN-CDR']
N = pd.read_csv('analysis/nex_indices_cell_year.csv'); N = N[N.scen == 'historical']
P = pd.read_csv('analysis/persiann_indices_cell_year.csv'); P = P[P.year.between(1985, 2014)]
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), dpi=300, gridspec_kw=dict(wspace=0.3, left=0.08, right=0.99, bottom=0.27, top=0.88))
a = axs[0]
for i, v in enumerate(IDX):
    x = V[f'{v}_bias_pct']; a.plot([i] * len(x), x, 'o', ms=3.5, color='#257de0', alpha=0.6, mec='none'); a.plot([i - 0.25, i + 0.25], [x.median()] * 2, color='#0e3d7e', lw=2)
a.axhline(0, color='#191919', lw=0.6); a.set_xticks(range(5)); a.set_xticklabels(IDX); a.set_ylabel('Bias vs PERSIANN-CDR (%)')
a.grid(axis='y', color='#e7e7e7', lw=0.5); a.set_axisbelow(True); a.set_title('(a) Basin-mean bias, 1985–2014', loc='left', fontweight='bold', fontsize=8)
a = axs[1]; ms = sorted(N.model.unique()); data = [N[N.model == m].Rx1day.values for m in ms] + [P.Rx1day.values]
bp = a.boxplot(data, whis=(1, 99), showfliers=False, patch_artist=True, widths=0.6, medianprops=dict(color='#191919', lw=1))
for k, b in enumerate(bp['boxes']): b.set_facecolor('#f47230' if k == len(data) - 1 else '#9dc8f7'); b.set_edgecolor('#666666'); b.set_linewidth(0.5)
a.set_xticks(range(1, len(data) + 1)); a.set_xticklabels(ms + ['PERSIANN-\nCDR'], rotation=45, ha='right', fontsize=6.5)
a.set_ylabel('Rx1day (mm)'); a.grid(axis='y', color='#e7e7e7', lw=0.5); a.set_axisbelow(True)
a.set_title('(b) Cell-year Rx1day', loc='left', fontweight='bold', fontsize=8)
for a in axs: a.spines[['top', 'right']].set_visible(False)
fig.savefig('figures/FigS17_nex_vs_persiann.png', dpi=300)
X = pd.read_csv('analysis/nex_2061_2080_check.csv')
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), dpi=300, gridspec_kw=dict(wspace=0.3, left=0.08, right=0.99, bottom=0.15, top=0.88))
a = axs[0]; cols = dict(zip(IDX, ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']))
for v in IDX:
    g = X[X['index'] == v]
    for s, mk in [('ssp245', 'o'), ('ssp585', '^')]:
        gg = g[g.scen == s]; a.plot(gg.basin_change_direct_pct, gg.basin_change_est_pct, mk, ms=3.5, color=cols[v], alpha=0.8, mec='none')
lim = [min(X.basin_change_direct_pct.min(), X.basin_change_est_pct.min()) - 2, max(X.basin_change_direct_pct.max(), X.basin_change_est_pct.max()) + 2]
a.plot(lim, lim, color='#191919', lw=0.6); a.set_xlim(lim); a.set_ylim(lim)
a.set_xlabel('Direct 2061–2080 change (%)'); a.set_ylabel('Bracket-mean estimate (%)')
for v in IDX: a.plot([], [], 's', color=cols[v], label=v)
a.plot([], [], 'o', color='#888888', label='SSP2-4.5'); a.plot([], [], '^', color='#888888', label='SSP5-8.5')
a.legend(frameon=False, fontsize=6, loc='upper left', ncol=2); a.set_title('(a) Basin-mean change vs 1985–2014', loc='left', fontweight='bold', fontsize=8)
a = axs[1]
for i, v in enumerate(IDX):
    g = X[X['index'] == v]
    a.plot([i - 0.12] * len(g), g.cell_absdiff_pct_median, 'o', ms=3, color='#257de0', alpha=0.6, mec='none')
    a.plot([i + 0.12] * len(g), g.cell_absdiff_pct_p95, 'o', ms=3, color='#f47230', alpha=0.6, mec='none')
a.plot([], [], 'o', color='#257de0', label='Cellwise median'); a.plot([], [], 'o', color='#f47230', label='Cellwise 95th percentile')
a.set_xticks(range(5)); a.set_xticklabels(IDX); a.set_ylabel('|Direct − estimate| (% of direct)'); a.legend(frameon=False, fontsize=6.5, loc='upper left')
a.grid(axis='y', color='#e7e7e7', lw=0.5); a.set_axisbelow(True); a.set_title('(b) Cellwise climatology difference', loc='left', fontweight='bold', fontsize=8)
for a in axs: a.spines[['top', 'right']].set_visible(False)
fig.savefig('figures/FigS18_direct_2061_2080.png', dpi=300); print('ok')
