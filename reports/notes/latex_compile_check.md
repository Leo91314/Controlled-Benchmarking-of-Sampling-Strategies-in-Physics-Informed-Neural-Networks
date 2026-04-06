# LaTeX Compile Check

Date: 2026-04-02
Scope: compile-level validation for `paper/main.tex` with focus on `03_experiments.tex` and `04_results.tex`

## Compile commands
1. `cd /data/pinn_camwa_sakana/paper`
2. `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`
3. Log scan via `grep -nE` on `main.log` for undefined refs, missing files, label/ref issues, and box warnings.

## Compile result
- `LATEXMK_EXIT=0`
- Output PDF generated: `paper/main.pdf`.

## Checks and outcomes
- Undefined references: none.
- Missing figure files: none for
  - `../reports/figures/poisson_relative_l2_bar.png`
  - `../reports/figures/poisson_wall_clock_bar.png`
  - `../reports/figures/poisson_convergence_curves.png`
- Missing table file used by results evidence chain: none (`reports/tables/main_results.csv` exists).
- Label/ref mismatch: not found after rerun.
- Overfull/Underfull:
  - Remaining minor warnings in `03_experiments.tex`:
    - Overfull `\hbox` 0.56546pt
    - Overfull `\hbox` 2.22221pt (while output active)
  - No severe table-width overflow remains in `04_results.tex` after resize fix.
- Float/layout severe anomaly: not observed in compile log (no fatal float placement failure).

## Minimal LaTeX fixes applied in this round
1. `paper/sections/04_results.tex`
- Wrapped the Poisson results table with `\resizebox{\linewidth}{!}{...}` to resolve large table overflow.
- Kept labels and figure paths unchanged and valid.

2. `paper/sections/03_experiments.tex`
- Reformatted long run-name line into compact list items to reduce overflow pressure.

## Remaining issues
- Minor overfull warnings remain in `03_experiments.tex` and can be tolerated at draft stage.
- `natbib` reports empty bibliography because no citation commands are currently present in the manuscript.
