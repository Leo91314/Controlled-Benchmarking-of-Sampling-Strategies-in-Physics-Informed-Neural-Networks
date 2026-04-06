# Burgers Main Result Audit

Date: 2026-04-02
Mode: Tier 1 formal auxiliary result audit (real runs only)

## 1) Audited Burgers run directories

### Formal comparable set (9 runs)
- burgers_uniform_main_seed42
- burgers_uniform_main_seed43
- burgers_uniform_main_seed44
- burgers_residual_main_seed42
- burgers_residual_main_seed43
- burgers_residual_main_seed44
- burgers_hybrid_main_seed42
- burgers_hybrid_main_seed43
- burgers_hybrid_main_seed44

### Smoke / auxiliary (not in Tier 1 formal set)
- burgers_uniform_smoke

### Artifact completeness
All 9 formal runs contain:
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/*.png`

Result: PASS.

## 2) Protocol consistency check (fairness except sampler)

Checked fields across the 9 formal runs:
- `model.width=64`
- `model.depth=3`
- `model.activation=tanh`
- `train.epochs=400`
- `train.learning_rate=1e-3`
- `train.n_interior=128`
- `train.n_boundary=32`
- `train.lambda_boundary=20.0`
- `pde.name=burgers_1d_steady`
- `pde.domain=[-1,1]`
- `pde.nu=0.01`

Sampler-specific block differs by design:
- uniform / residual / hybrid_rb

Result: Protocol consistent for Tier 1 comparison.

## 3) Registry / table / figure chain check

Validated files:
- `experiments/registry.csv`
- `reports/tables/main_results.csv`
- `reports/figures/burgers_relative_l2_bar.png`
- `reports/figures/burgers_wall_clock_bar.png`
- `reports/figures/burgers_convergence_curves.png`

Validation outcome:
1. Registry contains exactly 9 rows for `burgers_*_main_seed{42,43,44}`.
2. `reports/tables/main_results.csv` contains 3 Burgers rows (`uniform`, `residual`, `hybrid_rb`) with `n_runs=3`.
3. Burgers figures exist and are non-empty.

Result: PASS.

## 4) Key observed metrics (from current main_results)

- uniform: `relative_l2_mean=1.0046`, `wall_clock_sec_mean=1.3077`
- residual: `relative_l2_mean=0.8601`, `wall_clock_sec_mean=2.9135`
- hybrid_rb: `relative_l2_mean=1.2134`, `wall_clock_sec_mean=2.7834`

Interpretation boundary:
- Residual currently gives lower mean relative L2 than uniform, but shows larger variability.
- Hybrid_rb under this protocol is not better than residual on Burgers mean relative L2.
- These are accepted as formal auxiliary evidence, not global cross-PDE conclusion.

## 5) Can Burgers enter formal auxiliary results now?

Yes.

Reason:
- Formal 3-sampler x 3-seed set is complete and protocol-consistent.
- Artifacts and aggregation chain are complete.

Caveat:
- Burgers error level is still high overall; should be discussed as a current limitation of this training setup.
