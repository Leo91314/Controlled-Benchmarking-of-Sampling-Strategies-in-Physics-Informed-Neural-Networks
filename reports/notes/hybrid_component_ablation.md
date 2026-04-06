# Hybrid Component Ablation (Task 1)

Date: 2026-04-03
Mode: minimal, auditable ablation
Execution context: local mirror repository (CPU execution)

## Scope
- Objective: test whether boundary-aware allocation in `hybrid_rb` contributes beyond residual-only behavior.
- Controlled factors: same backbone/training budget (`MLP+tanh`, epochs=400, lr=1e-3, n_interior=128, n_boundary=32).
- Changed component: `sampler.boundary_fraction` in hybrid sampler.
- Compared references:
  - Poisson residual baseline: `poisson_residual_smoke_seed42`
  - Burgers residual baseline: `burgers_residual_main_seed42`

## Runs produced
### Poisson
- `poisson_hybrid_ablation_bf0_s42`
- `poisson_hybrid_ablation_bf10_s42`
- `poisson_hybrid_ablation_bf30_s42`
- `poisson_hybrid_ablation_bf50_s42`

### Burgers (single-seed precheck)
- `burgers_hybrid_ablation_bf0_s42`
- `burgers_hybrid_ablation_bf30_s42`
- `burgers_hybrid_ablation_bf50_s42`

All runs contain:
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/loss_curve.png`, `figures/solution_error.png`

## Summary table
- Table file: `reports/tables/hybrid_component_ablation_summary.csv`

Key values (seed42):
- Poisson residual baseline: relative_l2 = 0.003433
- Poisson hybrid bf=0.0: 0.003386
- Poisson hybrid bf=0.1: 0.001218
- Poisson hybrid bf=0.3: 0.003675
- Poisson hybrid bf=0.5: 0.005316

- Burgers residual baseline: relative_l2 = 1.012792
- Burgers hybrid bf=0.0: 1.980274
- Burgers hybrid bf=0.3: 1.982450
- Burgers hybrid bf=0.5: 1.983876

## Component-level interpretation
1. Poisson:
- `boundary_fraction` changes produce non-trivial performance movement.
- Best observed single-seed point is `bf=0.1`, substantially better than both residual baseline and other bf settings.
- This supports that boundary-aware allocation is an active mechanism, not pure noise.

2. Burgers (single-seed precheck):
- All tested hybrid bf settings remain much worse than residual baseline in relative L2.
- Changing `boundary_fraction` between 0.0/0.3/0.5 does not recover residual-level behavior.
- For Burgers under this setup, current evidence does **not** support a robust positive contribution from boundary-aware allocation.

## Hypothesis check
- Hypothesis: “boundary-aware component has independent contribution.”
- Conclusion:
  - Poisson: supported (single-seed evidence).
  - Burgers: not supported in current precheck.

## Figures
- [Insert Figure: Hybrid ablation on Poisson]
  - `reports/figures/hybrid_ablation_poisson.png`
- [Insert Figure: Hybrid ablation on Burgers]
  - `reports/figures/hybrid_ablation_burgers.png`
- [Insert Table: Component-wise hybrid ablation summary]
  - `reports/tables/hybrid_component_ablation_summary.csv`

## Notes
- These ablation runs use `_s42` naming by design to avoid contaminating seed-only main-result aggregation.
- Main formal table `reports/tables/main_results.csv` remains unchanged after registry refresh.
