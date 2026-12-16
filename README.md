# Volta Basin flood occurrence: public reviewer materials

**Study:** When does omitting land-cover harmonization reverse projected flood-occurrence changes? A controlled attribution experiment in the Volta Basin.

**Status:** v1.1.0 public review candidate (16 December 2026), not a finalized archival release.

This branch retains the existing public repository and adds the author-supplied Paper A replicate/terrain/regulation scripts, Paper B observational/moisture-tracking scripts, notebooks with outputs cleared, and manuscript/Supplement reference table exports. The full prepared package is not published here. New provider-derived data, intermediate geospatial files, NetCDF/WAM arrays and figure assets remain withheld pending file-level redistribution review. See [deferred file inventory](docs/DEFERRED_DATA_INVENTORY.csv) and [source data and licences](docs/SOURCE_DATA_AND_LICENCES.md).

## Review and reproduction
- [Archived CAP500 predictions and climatologies](data/analysis_ready/): existing public 103,992-row precipitation-tail sensitivity archive, not primary RAW or Direct-Hou predictions.
- [CAP500 code](code/): structural verification and direct-period four-state closure/area-weighted summaries.
- [Paper A source workflow](1_replicate_translation_and_terrain_checks/): replicate translation, offset injection, terrain and regulation checks.
- [Paper B source workflow](2_observational_checks_and_moisture_tracking/): independent observational checks and moisture tracking.
- [Reference tables](outputs/tables/): 4 main and 29 Supplement table components; reference exports, not independent numerical regeneration.
- [Editor/reviewer guidance](docs/EDITOR_REVIEWER_GUIDE.md), [run order](docs/RUN_ORDER.md), [scope](docs/REPRODUCIBILITY_SCOPE.md).
- [Current snapshot manifest](FILE_MANIFEST.csv) and [SHA-256 checksums](SHA256SUMS.txt). Older manifests retained for historical provenance are not the inventory of this review candidate.

From a clean checkout, run:
```bash
python code/validate_public_snapshot.py
python -m pip install -r requirements-cap500.txt
python code/reproduce_all.py
```
The two additional notebooks require inputs not yet released on this branch; they are supplied for source inspection and cannot be assumed runnable from this branch alone.

## Important limits
The frozen primary random-forest model, complete RAW and Direct-Hou factorial predictions, historical training-feature/outer-fold prediction data and original execution scripts for every stage are not available in this package. The 2061–2080 and spatial meta-learning scripts are reimplementations. CAP500 is a sensitivity treatment; it does not establish end-to-end reproducibility of the primary attribution. Statistical model-response contrasts are not causal or mass-balanced physical attribution.

The supplied Supplement contains S1–S21, Tables S1–S27 plus S26b (S17 split into two components), and Figs S1–S19. The manuscript references S22 and Tables S28–S30; these require author reconciliation. Table S30 must not be reconstructed using CAP500 as a substitute. No public Zenodo DOI is asserted. A final v1.1.0 tag/archive is pending the licensing and scientific checks.

Original repository history and existing public data remain preserved.
