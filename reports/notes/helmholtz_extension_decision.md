# Helmholtz Extension Decision (Tier 2)

Date: 2026-04-02

## 1) Tier 2 gate precheck

Executed single-seed precheck (seed=42):
- `helmholtz_uniform_precheck_s42`
- `helmholtz_residual_precheck_s42`
- `helmholtz_hybrid_precheck_s42`

All three runs completed with full artifacts:
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/*.png`

Conclusion: no execution instability/blocking found.

## 2) Tier 2 decision and execution

Decision: proceed to formal 3-seed Helmholtz auxiliary comparison.

Executed:
- `helmholtz_uniform_main_seed{42,43,44}`
- `helmholtz_residual_main_seed{42,43,44}`
- `helmholtz_hybrid_main_seed{42,43,44}`

All 9 formal runs completed with full artifacts.

## 3) Current evidence interpretation

From `reports/tables/main_results.csv` (Helmholtz rows):
- uniform: `relative_l2_mean=1.1026`, `wall_clock_sec_mean=1.2118`
- residual: `relative_l2_mean=1.1176`, `wall_clock_sec_mean=2.0612`
- hybrid_rb: `relative_l2_mean=1.1141`, `wall_clock_sec_mean=1.9167`

Interpretation boundary:
1. Under current protocol, Helmholtz absolute error remains high for all three samplers.
2. No clear accuracy gain from residual/hybrid_rb over uniform on Helmholtz in this setting.
3. Helmholtz should be retained as formal auxiliary evidence with explicit limitation discussion.

## 4) Inclusion decision

- Include Helmholtz as **formal auxiliary result** (3 sampler x 3 seed) in tables/figures.
- Also treat it as **limitation evidence** in Discussion due to high absolute error and weak sampler separation.
