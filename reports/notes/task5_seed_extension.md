# Task5 Seed Extension (Completed)

Date: 2026-04-03
Scope: extend Poisson main comparison from 3 seeds to 5 seeds

## Design
- Target set: Poisson main comparison (`uniform/residual/hybrid_rb`)
- Added seeds: 45, 46
- Existing seeds retained: 42, 43, 44
- Total after extension: 5 seeds per sampler

## Produced runs
- `poisson_uniform_smoke_seed45`, `poisson_uniform_smoke_seed46`
- `poisson_residual_smoke_seed45`, `poisson_residual_smoke_seed46`
- `poisson_hybrid_smoke_seed45`, `poisson_hybrid_smoke_seed46`

Each run contains:
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/`

## Aggregation update
Command executed:
- `python3 -m src.aggregate_results --analysis_mode seed_only`

Effect:
- `reports/tables/main_results.csv` now reports Poisson rows with `n_runs=5`.
- Main 5-seed Poisson summary (from main_results):
  - uniform: relative_l2_mean=0.008381, std=0.006878
  - residual: relative_l2_mean=0.004004, std=0.002719
  - hybrid_rb: relative_l2_mean=0.007256, std=0.006177

## 3-seed vs 5-seed comparison assets
- `reports/tables/task5_poisson_seed_extension_comparison.csv`
- `reports/figures/task5_poisson_seed_extension_relative_l2.png`
- `reports/figures/task5_poisson_seed_extension_wallclock.png`

## Interpretation
1. Poisson ranking remains `residual < hybrid_rb < uniform` in relative_l2 mean under 5 seeds.
2. Variance estimates increased after seed expansion, especially for hybrid/uniform.
3. Task5 improves robustness of the Poisson main claim by reducing dependence on a 3-seed estimate.
