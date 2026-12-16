"""Redraw supplementary Figs. S6 and S7 from the published values (fixes label/legend overlaps)."""
import matplotlib; import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5})
# Fig. S6: year-cluster bootstrap intervals (values as published in the original Fig. S6)
M = [('ROC-AUC', .833, .780, .880, '#257de0'), ('PR-AUC', .342, .200, .566, '#257de0'), ('Normalized PR skill', .253, .140, .469, '#257de0'),
     ('Balanced accuracy', .768, .711, .816, '#008a17'), ('Critical success index', .273, .127, .422, '#008a17'), ('Brier score', .096, .076, .118, '#ec4647')]
Cc = [('Calibration intercept', -.669, -1.854, .722, 0.0), ('Calibration slope', .690, .543, 1.101, 1.0)]
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw=dict(width_ratios=[1.3, 1]))
for i, (n, v, lo, hi, c) in enumerate(M[::-1]):
    a.plot([lo, hi], [i, i], color=c, lw=2.2); a.plot(v, i, 'o', ms=6, color=c, mec='white', mew=0.8)
    a.text(1.02, i, f'{v:.3f} [{lo:.3f}, {hi:.3f}]', va='center', fontsize=7, transform=a.get_yaxis_transform())
a.set_yticks(range(len(M))); a.set_yticklabels([m[0] for m in M[::-1]]); a.set_xlim(0, 1); a.grid(axis='x', color='#e6e6e6', lw=0.6)
a.set_xlabel('Metric value (95% year-cluster bootstrap interval)'); a.set_title('(a) Performance metrics', loc='left', fontweight='bold')
for i, (n, v, lo, hi, ref) in enumerate(Cc[::-1]):
    b.plot([lo, hi], [i, i], color='#6a4ce2', lw=2.2); b.plot(v, i, 'o', ms=6, color='#6a4ce2', mec='white', mew=0.8)
    b.plot([ref, ref], [i - .15, i + .15], color='#666666', lw=1, ls='--')
    b.text(-2.15, i + 0.28, f'{n}\n{v:.3f} [{lo:.3f}, {hi:.3f}]', ha='left', va='bottom', fontsize=7)
b.set_yticks([]); b.set_ylim(-0.5, 1.8); b.set_xlim(-2.2, 1.6)
b.set_xlabel('Value (dashed: ideal)'); b.set_title('(b) Calibration', loc='left', fontweight='bold'); b.grid(axis='x', color='#e6e6e6', lw=0.6)
for ax in (a, b):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.subplots_adjust(wspace=0.75, left=0.2)
fig.savefig('figures/FigS6_bootstrap_intervals.png', dpi=300)
# Fig. S7: observation-support sensitivity (Table S6 values)
rules = ['All labels', 'Valid ≥25%', 'Valid ≥50%', 'Valid ≥75%', 'Valid ≥90%']
neg = [100.0, 71.1, 70.2, 67.9, 63.2]
met = {'ROC-AUC': [.897, .914, .914, .912, .912], 'Specificity': [.909, .964, .964, .958, .951], 'Balanced accuracy': [.733, .746, .746, .745, .747],
       'Sensitivity': [.542] * 5, 'CSI': [.291, .333, .333, .333, .333]}
cols = ['#257de0', '#f47230', '#00b894', '#6a4ce2', '#ec4647']
brier = [.079, .091, .092, .094, .099]
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.9))
x = np.arange(5)
ax[0].bar(x, neg, color='#257de0', width=0.6)
for xi, v in zip(x, neg): ax[0].text(xi, v + 1.5, f'{v:.1f}', ha='center', fontsize=6.5)
ax[0].set_ylim(0, 112); ax[0].set_ylabel('Negative labels retained (%)'); ax[0].set_title('(a) Label retention', loc='left', fontweight='bold')
for (k, v), c in zip(met.items(), cols): ax[1].plot(x, v, '-o', ms=4, color=c, lw=1.5, label=k)
ax[1].set_ylim(0.2, 1.0); ax[1].set_ylabel('Median held-out value'); ax[1].set_title('(b) Skill', loc='left', fontweight='bold')
ax[1].legend(loc='upper center', bbox_to_anchor=(0.5, -0.42), ncol=2, fontsize=6.5, frameon=False)
ax[2].plot(x, brier, '-o', color='#191919', ms=4); ax[2].set_ylabel('Median Brier score'); ax[2].set_title('(c) Probability error', loc='left', fontweight='bold')
for a_ in ax:
    a_.set_xticks(x); a_.set_xticklabels(rules, rotation=35, ha='right', fontsize=6.5)
    for s in ('top', 'right'): a_.spines[s].set_visible(False)
    a_.grid(axis='y', color='#e6e6e6', lw=0.6)
fig.tight_layout(); fig.subplots_adjust(bottom=0.42)
fig.savefig('figures/FigS7_observation_support.png', dpi=300)
