# Controlled Benchmarking of Sampling Strategies in Physics-Informed Neural Networks

This repository accompanies a controlled benchmarking study of sampling strategies for physics-informed neural networks (PINNs). The project compares `uniform`, `residual`, and `hybrid_rb` collocation rules under matched architectures, optimization settings, and training budgets. The emphasis is not on reporting a universally superior sampler, but on documenting when adaptive sampling helps, when it fails, and when its additional runtime is not justified.

Repository URL:

```text
https://github.com/Leo91314/Controlled-Benchmarking-of-Sampling-Strategies-in-Physics-Informed-Neural-Networks
```

## Project Overview

The repository is organized around a reproducible experimental protocol for PINN benchmarking on canonical PDEs and selected engineering-style test cases. The core goals are:

- isolate the effect of collocation design under fixed budgets;
- preserve positive, negative, and inconclusive outcomes under the same audit discipline;
- provide code, configuration, and decision logs that allow reviewers to inspect how conclusions were reached.

## Methodological Rigor

This project is intentionally audit-heavy. In addition to the source code, the repository exposes the decision and review trail that produced the reported conclusions.

- `DECISIONS.md`: protocol locks, environment shifts, and rationale for experimental choices.
- `PROJECT_STATUS.md`: staged execution record with verification checkpoints and failure handling.
- `RUNBOOK.md`: reproducible environment and execution instructions.
- `reports/notes/`: audit notes for main results, ablations, sensitivity studies, and failure cases.

The repository is designed to make p-hacking difficult to hide. Negative and inconclusive results are retained rather than discarded, and the notes document where additional seeds were stopped because the pre-declared budget had been reached.

## Environment Setup

The reference environment targets Python 3.11 with PyTorch-based PINN training.

### Conda

```bash
conda env create -f environment/environment.yml
conda activate pinn311
```

### Pip

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r environment/requirements.txt
```

## Reproducing the Core Cases

### Canonical Poisson main comparison

```bash
bash scripts/run_multiseed.sh configs/poisson.yaml "42 43 44" poisson_main
```

### Heat 2D failure case

Uniform baseline:

```bash
bash scripts/run_multiseed.sh configs/engineering/heat2d_plate_uniform.yaml "42 43 44" heat2d_uniform
```

Residual sampling:

```bash
bash scripts/run_multiseed.sh configs/engineering/heat2d_plate_residual.yaml "42 43 44" heat2d_residual
```

Hybrid sampling:

```bash
bash scripts/run_multiseed.sh configs/engineering/heat2d_plate_hybrid.yaml "42 43 44" heat2d_hybrid
```

### Notes on Darcy 2D v3

The manuscript discusses an audited Darcy 2D v3 engineering benchmark as a cost-benefit reflection case. The current public snapshot includes the audited manuscript-side figures and summary assets, but it does not include a runnable Darcy configuration in `configs/engineering/`. The repository therefore distinguishes between:

- cases that are directly rerunnable from the current snapshot; and
- cases whose audited outcomes are preserved in the paper assets and review notes.

This distinction is intentional. The README does not advertise reproduction commands for assets that are not present in the public snapshot.

## Directory Structure

```text
.
├── configs/               # Benchmark and ablation configurations
├── environment/           # Conda / pip / Docker environment definitions
├── experiments/           # Registry and lightweight experiment artifacts
├── figure/                # Paper-ready figures
├── reports/               # Tables, figures, audit notes, failure-case writeups
├── sakana/                # Controlled template scaffolding for experiment automation
├── scripts/               # Single-run, multi-seed, batch, and paper-asset entry points
├── src/                   # PDEs, samplers, models, losses, train/eval/plot utilities
├── submission/            # Submission-side supporting materials
├── DECISIONS.md
├── PROJECT_STATUS.md
├── RUNBOOK.md
└── TODO.md
```

## Repository Scope

To keep the public repository lightweight and reviewable:

- local virtual environments and conda environments are excluded;
- model checkpoints are excluded;
- large raw runtime directories are excluded from version control by default;
- representative figures, registries, and audit notes are retained.

## Anonymous Review

For double-anonymous review, do not cite the personal GitHub profile URL directly in the manuscript. Instead, generate an anonymized mirror from the public repository using Anonymous GitHub:

```text
https://anonymous.4open.science/
```

The public repository URL above is the source repository from which an anonymous mirror can be generated for review.

## License

This repository is released under the MIT License. See `LICENSE` for details.
