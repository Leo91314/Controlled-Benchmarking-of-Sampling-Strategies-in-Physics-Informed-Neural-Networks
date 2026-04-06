# Tier 3 Failure Case Note

Date: 2026-04-02
Scope: small-value enhancement (failure case evidence), no new training.

## Selected failure case
- Run: `burgers_hybrid_main_seed42`
- Reason for selection: highest relative L2 among all current seed runs (`relative_l2=1.563989`).

## Available artifacts
- `reports/failure_cases/burgers_hybrid_main_seed42_solution_error.png`
- `reports/failure_cases/burgers_hybrid_main_seed42_loss_curve.png`
- Original run directory: `experiments/runs/burgers_hybrid_main_seed42`

## Observation
1. This run shows clear non-ideal convergence behavior under current setup.
2. It supports a limitation statement: hybrid_rb on Burgers is not consistently stable across seeds under fixed smoke/main budget.

## Usage rule
- This case is limitation evidence only.
- It must not be used to claim global failure of hybrid_rb across all PDE settings.
