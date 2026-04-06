# Task4/Task5 Manuscript Alignment Check

Date: 2026-04-03
Scope: align manuscript experiment/result wording with post-Task4/Task5 evidence

## Updated files
- `paper/sections/03_experiments.tex`
- `paper/sections/04_results.tex`

## Alignment actions
1. Updated Poisson main protocol from 3-seed to 5-seed.
2. Updated Poisson numeric results in text/table to match `reports/tables/main_results.csv`.
3. Added explicit hierarchy:
   - main result: Poisson (5-seed)
   - auxiliary formal: Burgers/Helmholtz
   - limitation evidence: Task2/Task3/Task4
4. Updated figure captions from 3-seed to 5-seed aggregate for Poisson plots.

## Numeric source
- `reports/tables/main_results.csv` (Poisson rows with `n_runs=5`)
- `reports/tables/task4_hardconv_summary.csv`
- `reports/tables/task5_poisson_seed_extension_comparison.csv`

## Compile check
Command:
- `cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`

Result:
- Failed due to missing LaTeX class in environment: `elsarticle.cls not found`.
- This is an environment dependency issue, not a numeric/content mismatch introduced by the alignment edits.
