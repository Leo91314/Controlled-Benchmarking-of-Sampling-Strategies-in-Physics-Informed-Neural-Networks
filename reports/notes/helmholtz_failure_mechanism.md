# Helmholtz Failure Mechanism Analysis (Task 3)

Date: 2026-04-03  
Mode: mechanism-oriented evidence extraction (no large new training)

## Objective
Convert the Helmholtz negative result from a simple "no clear winner" observation into interpretable limitation evidence.

## Data sources
- Formal Helmholtz runs:
  - `helmholtz_uniform_main_seed{42,43,44}`
  - `helmholtz_residual_main_seed{42,43,44}`
  - `helmholtz_hybrid_main_seed{42,43,44}`
- Main summary table: `reports/tables/main_results.csv`
- Newly generated mechanism stats: `reports/tables/helmholtz_failure_mechanism_stats.csv`

## Confirmed negative result
From `reports/tables/main_results.csv` (3-seed mean ± std):
- uniform: relative_l2 = 1.102572 ± 0.021363
- residual: relative_l2 = 1.117615 ± 0.021676
- hybrid_rb: relative_l2 = 1.114097 ± 0.021103

Interpretation:
- No significant separation is observed among the three samplers on Helmholtz under the current fixed budget.
- The ranking is weak and close; this cannot support a strong adaptive-sampling superiority claim.

## Mechanism evidence from visualization
### 1) Sampler-wise signed error comparison
Figure: `reports/figures/helmholtz_sampler_signed_error_comparison.png`

Observation:
- Signed error profiles remain oscillatory and structurally similar across uniform/residual/hybrid_rb.
- Adaptive samplers do not visibly alter the dominant spatial error mode.

### 2) Prediction/exact/error profile view
Figure: `reports/figures/helmholtz_failure_mechanism_visualization.png`

Observation:
- For seed42, all samplers show comparable phase-like deviation patterns.
- Absolute error peaks occur in similar spatial regions across samplers.

### 3) Residual-vs-error spatial relation
Figure: `reports/figures/helmholtz_residual_vs_error_mismatch.png`
Table: `reports/tables/helmholtz_failure_mechanism_stats.csv`

Seed42 stats:
- uniform: corr(|residual|,|error|)=0.745, top-10% overlap=0.90
- residual: corr=0.994, overlap=0.90
- hybrid_rb: corr=0.959, overlap=0.95

Interpretation:
- Residual intensity and true error are not strongly contradictory on this case; in residual/hybrid they are highly aligned.
- Despite that alignment, adaptive samplers still fail to separate final relative L2 clearly.
- This indicates a different limitation mechanism: sampling redistribution alone is insufficient to break the dominant Helmholtz error mode under current model/budget settings.

## Scientific meaning for the paper
- Helmholtz should be retained as limitation evidence, not omitted.
- The limitation is PDE-dependent: in this oscillatory setup, adaptive sampling changes point density but does not materially change the dominant error structure.
- This supports a bounded claim: hybrid advantages are not universal across PDE families.

## Outputs for manuscript integration
- [Insert Figure: Helmholtz sampler-wise signed error comparison]
  - `reports/figures/helmholtz_sampler_signed_error_comparison.png`
- [Insert Figure: Helmholtz failure mechanism visualization]
  - `reports/figures/helmholtz_failure_mechanism_visualization.png`
- [Insert Figure: Residual vs error spatial mismatch on Helmholtz]
  - `reports/figures/helmholtz_residual_vs_error_mismatch.png`
