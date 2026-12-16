> **Public review branch:** This is source code only. The prepared full archive includes inputs and derived files which are held pending redistribution review. Do not assume bundled inputs or WAM outputs are available here. See the root README and docs/DEFERRED_DATA_INVENTORY.csv.

# Replicate translation, rainfall and terrain/regulation checks (Paper A)

This folder contains the independent replicate-model workflow and associated derived inputs/outputs. It does **not** reproduce the frozen primary random forest or the primary RAW/Direct-Hou attribution in main-text Tables 2–3 and Figures 3–8.

## Scope relative to the supplied manuscript and Supplement

The workflow supports the replicate translation and offset-injection analyses, the alternative ESM land-cover product, NEX-GDDP-CMIP6 versus PERSIANN-CDR rainfall checks, direct 2061–2080 climate-input checks, and terrain/regulation sensitivity analyses. Relevant material includes main-text Sections 2.4 and 3.7–3.9, main-text Table 4, and Supplementary Sections S17–S19 and S21 with their associated tables/figures. See the root `docs/MANUSCRIPT_SUPPLEMENT_TRACEABILITY.csv` for item-level mapping.

## Run

Use Python 3.11+ and install:

```bash
python -m pip install -r requirements.txt
jupyter lab PaperA_analysis.ipynb
```

Run the notebook from this directory. Keep `RUN_DOWNLOADS = False` to use the supplied `data/`, `analysis/` and other bundled inputs. Set it to `True` only to reconstruct source inputs from the cited public providers; some retrieval and processing steps take hours and may require provider access.

The standalone terrain/regulation script is:

```bash
python scripts/round3_terrain_regulation.py
```

## Numerical reproducibility note

The source package reports that rerunning with pandas 3.0, NumPy 2.5 and scikit-learn 1.9 changes seven rows in `analysis/replicate_experiment_summary.csv` at the fourth decimal place (largest combined-effect difference 0.00004) and moves two climate shares in Supplementary Table S26 by 0.01–0.02 percentage points. The shipped `analysis/` files are the reference outputs; retain them and record any environment-specific differences rather than silently overwriting them.
