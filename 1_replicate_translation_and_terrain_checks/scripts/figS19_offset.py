"""Fig. S19: offset-injection test (replicate model) against the frozen model."""
import matplotlib; import matplotlib.pyplot as plt, pandas as pd, numpy as np, json
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5})
I = pd.read_csv('analysis/offset_injection_models_2081.csv'); O = json.load(open('analysis/offset_ratio_by_config.json'))
CFG = ['Reference', 'Recalibrated', 'Label >=0.1%', 'Label >=1%', 'Observation-support screening', 'Regulated cells excluded', 'Gradient boosting']
LAB = ['Reference', 'Out-of-fold recalibration', 'Label ≥0.1%', 'Label ≥1%', 'Observation screening', 'Regulated cells excluded', 'Gradient boosting']
KEY = ['Reference (any flooded pixel)', 'Recalibrated (isotonic, out-of-fold)', 'Label: >=0.1% of cell flooded', 'Label: >=1% of cell flooded', 'Observation-support screening', 'Regulated cells excluded', 'Gradient boosting learner']
COL = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2']
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw=dict(width_ratios=[1.35, 1], wspace=0.55))
a = ax[0]; F = I[I.scen != 'baseline']
for c, l, col in zip(CFG, LAB, COL):
    g = F[F.config == c].groupby('k').comb
    a.plot(g.median().index, g.median().values, '-o', color=col, lw=2, ms=4, label=l)
a.axhline(0, color='#191919', lw=0.8)
a.set_xticks([0, 1, 2, 4, 8]); a.set_xlabel('Multiple of the Hou–MODIS 2015 offset added (k)')
a.set_ylabel('Combined change, 2081–2100\n(median of 28 cases)'); a.set_title('(a) Replicate model: response to injected offset', loc='left', fontweight='bold', fontsize=7.5)
a.grid(axis='y', color='#e5e5e5', lw=0.6); a.spines[['top', 'right']].set_visible(False)
a.legend(frameon=False, fontsize=6.3, loc='upper center', bbox_to_anchor=(0.5, -0.22), ncol=3)
b = ax[1]; y = np.arange(len(KEY))[::-1]
b.axvspan(0.75, 1.86, color='#ec4647', alpha=0.12, lw=0); b.axvspan(0.32, 0.38, color='#9c9c9c', alpha=0.3, lw=0)
b.text(1.30, len(KEY) - 0.35, 'Frozen model\nSSP5-8.5\n(sign reversed)', ha='center', va='top', fontsize=6, color='#b02a2b')
b.text(0.35, -0.75, 'Frozen\nSSP2-4.5', ha='center', va='bottom', fontsize=6, color='#555555')
for yi, k, col in zip(y, KEY, COL): b.plot([0, O[k]], [yi, yi], color=col, lw=2); b.plot(O[k], yi, 'o', color=col, ms=5)
b.set_yticks(y); b.set_yticklabels(LAB, fontsize=6.5); b.set_xlim(0, 2.0); b.set_ylim(-0.9, len(KEY) - 0.2)
b.set_xlabel('|Offset effect| / ΔC'); b.set_title('(b) Offset response relative to climate', loc='left', fontweight='bold', fontsize=7.5)
b.spines[['top', 'right']].set_visible(False); b.grid(axis='x', color='#e5e5e5', lw=0.6)
fig.savefig('figures/FigS19_offset_injection.png', dpi=400, bbox_inches='tight', pad_inches=0.05)
