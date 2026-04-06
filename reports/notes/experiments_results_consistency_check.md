# Experiments-Results Consistency Check

Date: 2026-04-02
Mode: document-only consistency audit and minimal fixes

## Checked files
- `paper/sections/03_experiments.tex`
- `paper/sections/04_results.tex`
- `reports/notes/poisson_main_result_audit.md`
- `reports/tables/main_results.csv`
- `PROJECT_STATUS.md`
- `DECISIONS.md`

## Check items
1. Whether `03_experiments.tex` states Poisson main result as 3 samplers and 3-seed comparison.
2. Whether protocol fields in `03_experiments.tex` align with audited run snapshots:
   - model width/depth/activation
   - epochs, learning rate, n_interior, n_boundary, lambda_boundary
3. Whether `04_results.tex` clearly separates main results vs smoke/auxiliary runs.
4. Whether metric names/values in `04_results.tex` are consistent with `reports/tables/main_results.csv`.
5. Whether figure references in `04_results.tex` match existing Poisson figure assets.

## Findings
- Issue F1 (fixed): previous `03_experiments.tex` was too generic and did not explicitly pin the audited 9-run Poisson main set or shared protocol values.
- Issue F2 (fixed): sampler naming style in `04_results.tex` table row used `Hybrid_RB`, inconsistent with registry/table naming `hybrid_rb`.

## Fixes applied
- Rewrote `03_experiments.tex` with minimal, evidence-bounded protocol description:
  - main set = 9 runs (3 samplers x 3 seeds)
  - shared budget/config values = input/output 1->1, width 64, depth 3, tanh, epochs 400, lr 1e-3, n_interior 128, n_boundary 32, lambda_boundary 20.0
  - explicit auxiliary/smoke exclusion statement
- Updated naming in `04_results.tex` table row: `Hybrid_RB` -> `hybrid_rb`.

## Remaining gaps
- None found for Poisson main-result consistency within current evidence boundary.
- Full-paper cross-PDE consistency remains out of scope for this round by design.
