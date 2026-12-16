> **Public review branch:** This is source code only. The prepared full archive includes inputs and derived files which are held pending redistribution review. Do not assume bundled inputs or WAM outputs are available here. See the root README and docs/DEFERRED_DATA_INVENTORY.csv.

# Independent observational and atmospheric-moisture checks (Paper B)

This folder contains the independent observational workflow: rebuilt Global Flood Database cell labels, terrain and land-cover aggregation, reservoir-regulated-cell checks, label-threshold and confounding diagnostics, ERA5 preprocessing, and WAM-2layers v3 moisture tracking.

## Scope relative to the supplied manuscript and Supplement

The workflow supports the independent observational checks described in main-text Section 2.4 and Results Sections 3.7–3.8, including main-text Figures 9–10. It contributes to Supplementary Sections S17 and S20 and the associated label/terrain and moisture-tracking tables/figures. See the root `docs/MANUSCRIPT_SUPPLEMENT_TRACEABILITY.csv` for item-level mapping.

This is an independent observational/atmospheric check, not a process-based hydraulic model and not a replacement for the frozen primary random-forest archive.

## Run

Use Python 3.11+ and install:

```bash
python -m pip install -r requirements.txt
jupyter lab PaperB_analysis.ipynb
```

Run the notebook from this directory. Keep `RUN_DOWNLOADS = False` to use the bundled `data/`, `analysis/` and `wam/` files. Setting it to `True` triggers external data acquisition and/or intensive ERA5 preprocessing and WAM tracking; consult the scripts and provider terms first.

The included WAM files are archived run outputs and masks. A full rerun requires the specified ERA5/ARCO-ERA5 inputs and WAM-2layers v3.3.1 environment.
