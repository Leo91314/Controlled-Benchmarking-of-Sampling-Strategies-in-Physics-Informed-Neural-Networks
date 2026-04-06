# Template Compliance Micro-Tune

Date: 2026-04-02
Scope: manuscript wording/style consistency only

## Changes made
1. `paper/sections/01_introduction.tex`
- Expanded first-use abbreviations:
  - physics-informed neural network (PINN)
  - partial differential equation (PDE)
- Expanded journal shorthand on first mention:
  - `Computers \& Mathematics with Applications (CAMWA)`

2. `paper/sections/02_method.tex`
- Expanded first-use abbreviation:
  - multilayer perceptron (MLP)

3. No experiment protocol, numerical values, or result claims were changed.

## Compile check
- Command: `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`
- Result: `LATEXMK_EXIT=0`
- Citation/bibliography status: no empty/undefined citation warnings in `main.log`.
