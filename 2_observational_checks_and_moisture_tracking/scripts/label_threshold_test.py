"""Sensitivity of held-out skill to the flood-label definition (Reviewer 1, comment 2).
Labels: any non-permanent inundated pixel (as in the paper), flooded fraction >=0.1%, >=1%.
Also: among positive cell-years, Spearman rank correlation between held-out probability and flooded fraction."""
import numpy as np, pandas as pd, json
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from scipy.stats import spearmanr
L = pd.read_csv('analysis/gfd_labels_celly.csv'); C = pd.read_csv('analysis/cell_terrain_landcover.csv')
R = pd.read_csv('analysis/persiann_indices_cell_year.csv')
D = L[['year', 'cid', 'label', 'flood_frac', 'mean_dur_d']].merge(R, on=['cid', 'year']).merge(C, on='cid')
F = ['PRCPTOT', 'Rx1day', 'R10mm', 'R20mm', 'SDII', 'hand_m', 'elev_m', 'slope_deg', 'log10_upa_km2',
     'wc_forest', 'wc_ssg', 'wc_wetland', 'wc_cropland', 'wc_urban', 'wc_barren']
out, rho = [], []
for nm, thr in [('any pixel', 0.0), ('>=0.1% of cell', 0.001), ('>=1% of cell', 0.01)]:
    y = ((D.label == 1) & (D.flood_frac >= thr)).astype(int)
    for yr in sorted(D.year.unique()):
        tr, te = D.year != yr, D.year == yr
        if y[te].sum() < 5: continue
        m = RandomForestClassifier(500, class_weight='balanced_subsample', min_samples_leaf=3, n_jobs=4, random_state=0).fit(D.loc[tr, F], y[tr])
        p = m.predict_proba(D.loc[te, F])[:, 1]; prev = y[te].mean()
        ap = average_precision_score(y[te], p)
        out.append(dict(label=nm, year=yr, pos=int(y[te].sum()), prev=prev, auc=roc_auc_score(y[te], p), prauc=ap, pr_skill=(ap - prev) / (1 - prev)))
        if thr == 0:
            pos = (D.loc[te, 'label'] == 1).values
            rho.append(dict(year=yr, n=int(pos.sum()), rho_frac=spearmanr(p[pos], D.loc[te, 'flood_frac'].values[pos])[0],
                            rho_dur=spearmanr(p[pos], D.loc[te, 'mean_dur_d'].values[pos])[0]))
O = pd.DataFrame(out); O.to_csv('analysis/label_threshold_folds.csv', index=False)
S = O.groupby('label').agg(n_pos=('pos', 'sum'), auc_med=('auc', 'median'), auc_min=('auc', 'min'), auc_max=('auc', 'max'), prskill_med=('pr_skill', 'median')).round(3)
S.to_csv('analysis/label_threshold_summary.csv'); Rh = pd.DataFrame(rho); Rh.to_csv('analysis/label_magnitude_rank.csv', index=False)
print(S); print(Rh.round(3)); print('median rho frac', Rh.rho_frac.median(), 'dur', Rh.rho_dur.median())
