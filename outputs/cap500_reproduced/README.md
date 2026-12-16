# CAP500 direct-period reproduced outputs

These two CSV files were generated during assembly of release 1.0.0 by running `python code/reproduce_all.py` against the included CAP500 prediction archive.

- `CAP500_model_level_direct_periods.csv`: area-weighted model-level four-state contrasts for the three directly evaluated periods.
- `CAP500_basin_headline_direct_periods.csv`: median model-level contrasts and absolute-component shares by SSP and period.

These are CAP500 archived-prediction summaries, not new model refits and not the manuscript's primary RAW or full Direct-Hou results. The maximum four-state closure residual was 1.1102230246251565e-16. The `code/01_reproduce_cap500_direct_periods.py` script writes fresh run outputs to the ignored `generated_outputs/` folder when executed.
