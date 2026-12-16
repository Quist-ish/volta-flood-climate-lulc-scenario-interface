"""Builds Table 4 (compact sensitivity table) and Table S26 (full) from the replicate experiments."""
import pandas as pd, numpy as np, json
A = pd.read_csv('analysis/replicate_experiment_models.csv'); Dg = pd.read_csv('analysis/replicate_experiment_diagnostics.csv').set_index('config')
I = pd.read_csv('analysis/offset_injection_models_2081.csv')
imap = {'Reference (any flooded pixel)': 'Reference', 'Recalibrated (isotonic, out-of-fold)': 'Recalibrated', 'Label: >=0.1% of cell flooded': 'Label >=0.1%',
        'Label: >=1% of cell flooded': 'Label >=1%', 'Observation-support screening': 'Observation-support screening', 'Regulated cells excluded': 'Regulated cells excluded',
        'Gradient boosting learner': 'Gradient boosting'}
order = list(Dg.index)
short = {'Reference (any flooded pixel)': 'Reference (any flooded pixel)', 'Recalibrated (isotonic, out-of-fold)': 'Out-of-fold isotonic recalibration',
         'Label: >=0.1% of cell flooded': 'Label ≥0.1% of cell flooded', 'Label: >=1% of cell flooded': 'Label ≥1% of cell flooded',
         'Observation-support screening': 'Observation-support screening', 'Regulated cells excluded': 'Regulated cells excluded',
         'Gradient boosting learner': 'Gradient-boosting learner'}
rows = []; full = []; OCR = {}
a = A[A.window == '2081-2100']
for c in order:
    d = Dg.loc[c]; r = dict(Configuration=short[c], AUC=f"{d.median_auc:.3f}", Slope=f"{d.calib_slope:.2f}", dC=f"{a[a.config == c].dC.median():+.4f}")
    for rule, lab in [('delta', 'Additive'), ('ratio', 'Composition-preserving'), ('direct', 'Direct')]:
        g = a[(a.config == c) & (a.rule == rule)]
        r[lab] = f"{(g.comb > 0).sum()}/28; {g.comb.median():+.4f}; {g.sC.median():.0f}%"
        for (prod, scen), h in g.groupby(['product', 'scen']):
            full.append(dict(Configuration=short[c], Rule=lab, Product=prod, SSP=scen, positive=f"{(h.comb > 0).sum()}/7", dC=h.dC.median(), dL=h.dL.median(), dI=h.dI.median(), comb=h.comb.median(), climate_share=h.sC.median()))
    J = I[I.config == imap[c]]; B = J[J.scen == 'baseline'].set_index('k').dL; F_ = J[J.scen != 'baseline']
    dC = a[a.config == c].dC.median(); eff = B.loc[1]
    r['Offset effect'] = f"{eff:+.4f} ({abs(eff) / dC:.2f})"; OCR[c] = abs(eff) / dC
    neg = F_.groupby('k').comb.apply(lambda x: (x < 0).mean()); kk = [k for k in sorted(neg.index) if k > 0 and neg[k] >= 0.5]
    r['Reversal'] = f"{kk[0]}×" if kk else ">8×"
    rows.append(r)
T = pd.DataFrame(rows); T.to_csv('analysis/table4_sensitivity.csv', index=False)
pd.DataFrame(full).round(4).to_csv('analysis/tableS26_replicate_full.csv', index=False)
print(T.to_string())
# injection effect of the original frozen model, for comparison: Direct-Hou minus harmonized dL (Table 3)
fro = dict(ssp585_2081=(-0.0353 + 0.0059), dC=0.0158)
print('frozen offset effect 2081-2100 SSP5-8.5', fro['ssp585_2081'], 'ratio to dC', abs(fro['ssp585_2081']) / fro['dC'])

json.dump({k: round(v, 3) for k, v in OCR.items()}, open('analysis/offset_ratio_by_config.json', 'w'), indent=1)
