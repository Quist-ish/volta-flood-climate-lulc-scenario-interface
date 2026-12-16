# Run order
1. Use a clean checkout of this branch. Run `python code/validate_public_snapshot.py`.
2. Install `requirements-cap500.txt`; run `python code/reproduce_all.py` for archived CAP500 direct-period checks only.
3. Inspect the source notebooks/scripts in the two workstream directories. They require additional inputs; do not execute download steps without reviewing provider access and licence terms.
4. Compare the reference tables under outputs/tables/ with the manuscript. The full primary-model pipeline and the new input data/figures are not supplied in this review candidate.
