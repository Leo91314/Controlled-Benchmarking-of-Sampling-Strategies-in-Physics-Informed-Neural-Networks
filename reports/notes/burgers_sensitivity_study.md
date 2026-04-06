# Burgers Sensitivity Study (Task 2)

Date: 2026-04-03  
Mode: controlled staged search, no large sweep

## Objective
Assess whether the current Burgers result (`hybrid_rb` not outperforming `residual`) is caused by an obviously suboptimal hybrid configuration, or reflects a more structural limitation under the current training budget.

## Scope and protocol
- PDE: `burgers_1d_steady`
- Compared methods: `residual` vs `hybrid_rb`
- Base budget (kept fixed): MLP+tanh, epochs=400, lr=1e-3, n_interior=128, n_boundary=32, lambda_boundary=20
- Search policy: staged (not full Cartesian sweep)
  1. Stage-1: `boundary_fraction` sweep (single-seed)
  2. Stage-2: `band_width_fraction` sweep (single-seed, fixed `boundary_fraction=0.3`)
  3. Stage-3: `mix_uniform` skipped because Stage-1/2 did not show clear improvement potential
- Representative 3-seed follow-up:
  - `residual_sensitivity`: s42/s43/s44
  - `hybrid_tuned_bf0`: s42/s43/s44
  - `hybrid_default_bf30`: s42/s43/s44

## Stage-1: boundary_fraction sweep (single-seed)
Source table: `reports/tables/burgers_sensitivity_stage1_boundary_fraction.csv`

- residual baseline (s42): relative_l2 = 1.990583
- hybrid bf=0.0: 1.980274
- hybrid bf=0.3: 1.982450
- hybrid bf=0.5: 1.983876

Interpretation:
- On seed42, lowering `boundary_fraction` from 0.3 to 0.0 slightly improves hybrid.
- But all values remain in the same high-error regime; no clear robust separation is visible from Stage-1 alone.

## Stage-2: band_width_fraction sweep (single-seed)
Source table: `reports/tables/burgers_sensitivity_stage2_band_width.csv`

- bf=0.3, bw=0.05: relative_l2 = 1.991417
- bf=0.3, bw=0.10: relative_l2 = 1.982450
- bf=0.3, bw=0.20: relative_l2 = 1.983977

Interpretation:
- `band_width_fraction` variation did not produce a decisive improvement in single-seed screening.
- Best Stage-2 point (bw=0.1) is still in the same high-error band.

## Representative 3-seed comparison
Source tables:
- `reports/tables/burgers_tuned_vs_default_runs.csv`
- `reports/tables/burgers_tuned_vs_default_comparison.csv`

Summary (mean ± std, relative_l2):
- hybrid_default_bf30: 1.985067 ± 0.002052
- hybrid_tuned_bf0: 0.999927 ± 0.806831
- residual_sensitivity: 1.002963 ± 0.811211

Interpretation:
1. `hybrid_default_bf30` is consistently poor but low-variance in this batch.
2. `hybrid_tuned_bf0` improves the mean relative to default, but variance is extremely high.
3. `residual_sensitivity` shows a similar high-variance pattern.
4. No tuned hybrid setting was found that is both clearly better and stable against residual under this controlled budget.

## Conclusion
- Current evidence does **not** support a stable Burgers-specific tuned hybrid advantage.
- The result should be reported as a controlled negative/limited result, not as a positive method claim.
- For manuscript positioning, this study strengthens the limitation discussion: hybrid effectiveness is PDE-dependent and can be unstable on Burgers under fixed budget.

## Outputs for manuscript integration
- [Insert Figure: Burgers sensitivity to boundary_fraction]
  - `reports/figures/burgers_sensitivity_boundary_fraction.png`
- [Insert Figure: Burgers sensitivity to band_width_fraction]
  - `reports/figures/burgers_sensitivity_band_width_fraction.png`
- [Insert Table: Burgers tuned-vs-default comparison]
  - `reports/tables/burgers_tuned_vs_default_comparison.csv`
