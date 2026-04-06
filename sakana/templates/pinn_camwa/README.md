# pinn_camwa Template (Controlled)

This template defines a constrained automation role for AI Scientist v1 in this repo.

## Allowed
- edit files under `configs/`
- schedule and run scripts: `scripts/run_single.sh`, `scripts/run_multiseed.sh`, `scripts/run_batch.sh`
- call `python -m src.aggregate_results`
- generate draft text under `paper/` and `submission/` with explicit Draft label

## Forbidden on mainline
- direct edits to `src/pde/*`, `src/models/*`, `src/losses/*` without protocol decision + separate branch
- changing core metrics definitions
- changing baseline fairness budget without recording decision
- claiming publication-ready conclusions without verified runs

## Execution Contract
1. update configs only;
2. run train/eval/plot/aggregate;
3. update `experiments/registry.csv`;
4. write draft narrative snippets with links to real artifacts.
