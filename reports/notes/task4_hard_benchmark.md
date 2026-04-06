# Task4 Hard Benchmark (Completed)

Date: 2026-04-03
Benchmark type: convection-dominated extension (Burgers, lower viscosity)

## Design
- Chosen benchmark: harder convection-dominated Burgers case
- PDE: `burgers_1d_steady`
- Key change vs baseline Burgers: `nu: 0.01 -> 0.001`
- Samplers: `uniform`, `residual`, `hybrid_rb`
- Budget: unchanged (`MLP+tanh`, epochs=400, lr=1e-3, n_interior=128, n_boundary=32)

## Execution protocol
1. Single-seed precheck (s42) completed for all three samplers.
2. Because runs were stable (all artifacts generated), upgraded to 3 seeds (`s42/s43/s44`).
3. Naming uses `_sN` to avoid contaminating seed-only formal main table.

## Produced runs
- `burgers_hardconv_uniform_s42/s43/s44`
- `burgers_hardconv_residual_s42/s43/s44`
- `burgers_hardconv_hybrid_s42/s43/s44`

Each run contains:
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/`

## Result summary
Source:
- `reports/tables/task4_hardconv_runs.csv`
- `reports/tables/task4_hardconv_summary.csv`

3-seed mean ± std (relative_l2):
- uniform: 0.710442 ± 0.500079
- residual: 0.668416 ± 0.571028
- hybrid_rb: 1.024463 ± 0.834269

Interpretation:
1. Harder benchmark exhibits strong seed sensitivity for all samplers.
2. `hybrid_rb` shows the worst mean relative_l2 and largest instability among the three.
3. This benchmark strengthens limitation evidence instead of supporting a universal hybrid gain.

## Figures
- `reports/figures/task4_hardconv_relative_l2_bar.png`
- `reports/figures/task4_hardconv_wallclock_bar.png`
- `reports/figures/task4_hardconv_convergence_seed42.png`

## Decision impact
- Task4 is marked completed.
- Outcome is valuable as negative evidence: under stronger convection dominance, adaptive sampling does not guarantee improvement and may become unstable.
