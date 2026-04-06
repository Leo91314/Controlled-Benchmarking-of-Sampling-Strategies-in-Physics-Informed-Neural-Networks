# Poisson Main Result Audit

Date: 2026-04-02
Mode: Evidence-only audit (no new training, no code changes)

## 1) Audited Poisson run directories

### Full audited set
- poisson_uniform_sanity
- poisson_uniform_smoke
- poisson_uniform_smoke_seed42
- poisson_uniform_smoke_seed43
- poisson_uniform_smoke_seed44
- poisson_residual_smoke
- poisson_residual_smoke_seed42
- poisson_residual_smoke_seed43
- poisson_residual_smoke_seed44
- poisson_hybrid_smoke
- poisson_hybrid_smoke_seed42
- poisson_hybrid_smoke_seed43
- poisson_hybrid_smoke_seed44

### Artifact completeness check
All above directories contain:
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/*.png`

Result: PASS.

## 2) Protocol consistency check (main comparable set)

Main comparable set is fixed as:
- `poisson_uniform_smoke_seed{42,43,44}`
- `poisson_residual_smoke_seed{42,43,44}`
- `poisson_hybrid_smoke_seed{42,43,44}`

Checked fields across all 9 runs:
- model.input_dim
- model.output_dim
- model.width
- model.depth
- model.activation
- train.epochs
- train.learning_rate
- train.n_interior
- train.n_boundary
- train.lambda_boundary

Observed uniqueness:
- All above fields are single-valued across 9 runs.
- Only sampler block differs by design (`uniform` vs `residual` vs `hybrid_rb`).

Result: Protocol consistent; training budget fairness preserved.

## 3) Asset chain consistency

Checked consistency among:
- `experiments/registry.csv`
- `reports/tables/main_results.csv`
- `reports/figures/poisson_*`

Validation outcome:
1. From registry, selecting `pde=poisson_1d` and `exp_id` matching `_seedN` gives exactly 9 runs.
2. Recomputed sampler-wise means/std from those 9 runs match `reports/tables/main_results.csv` exactly (within numerical tolerance).
3. Poisson figures exist and are non-empty:
   - `poisson_relative_l2_bar.png`
   - `poisson_wall_clock_bar.png`
   - `poisson_convergence_curves.png`

Result: PASS.

## 4) What is main result vs smoke/auxiliary

### Directly usable as Poisson main result baseline
- 9 seed runs (42/43/44 × uniform/residual/hybrid_rb)
- `reports/tables/main_results.csv` (Poisson rows)
- `reports/figures/poisson_*`

### Smoke / auxiliary only (not main comparison set)
- `poisson_uniform_sanity` (epoch=30 sanity run)
- non-seed legacy smoke runs:
  - `poisson_uniform_smoke`
  - `poisson_residual_smoke`
  - `poisson_hybrid_smoke`

## 5) Need for minimal rerun

Decision: No rerun required now.

Reason:
- Protocol consistency passed.
- Registry/table/figure chain is internally consistent.
- Main result subset is clearly definable and complete (9 runs).

## 6) Is current Poisson evidence enough for main text result paragraph?

Yes, for a **Poisson-only main result paragraph** in draft form.

Boundary:
- This supports Poisson sampling comparison claims.
- It does not by itself complete cross-PDE conclusion for full-paper scope.
