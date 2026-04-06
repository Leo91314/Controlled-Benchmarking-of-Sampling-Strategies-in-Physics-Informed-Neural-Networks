# Reference Alignment Check

Date: 2026-04-02
Mode: minimal real bibliography completion + citation alignment

## Added/updated references in `paper/refs.bib`
1. `raissi2019pinn` — Journal of Computational Physics (2019), doi:10.1016/j.jcp.2018.10.045
2. `karniadakis2021piml` — Nature Reviews Physics (2021), doi:10.1038/s42254-021-00314-5
3. `wang2021grad` — SIAM Journal on Scientific Computing (2021), doi:10.1137/20M1318043
4. `wang2022ntk` — Journal of Computational Physics (2022), doi:10.1016/j.jcp.2021.110768
5. `lu2021deepxde` — SIAM Review (2021), doi:10.1137/19M1274067
6. `wu2023sampling` — Computer Methods in Applied Mechanics and Engineering (2023), doi:10.1016/j.cma.2022.115671
7. `sirignano2018dgm` — Journal of Computational Physics (2018), doi:10.1016/j.jcp.2018.08.029
8. `e2018deepritz` — Communications in Mathematics and Statistics (2018), doi:10.1007/s40304-018-0127-z
9. `han2018highdim` — Proceedings of the National Academy of Sciences (2018), doi:10.1073/pnas.1718942115
10. `lagaris1998annpde` — IEEE Transactions on Neural Networks (1998), doi:10.1109/72.712178

## Sections with new citations
- `paper/sections/01_introduction.tex`
  - Added foundational PINN/review citations and related neural-PDE background citations.
- `paper/sections/02_method.tex`
  - Added PINN method citation and sampling/optimization-stability motivation citations.
- `paper/sections/03_experiments.tex`
  - Added citation support for selected optimization diagnostics context.
- `paper/sections/04_results.tex`
  - No bibliography citation added (kept results section evidence-only).

## Compile verification
Command run:
- `cd /data/pinn_camwa_sakana/paper`
- `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`

Result:
- `LATEXMK_EXIT=0`
- PDF generated successfully: `paper/main.pdf`

Natbib/bibliography warnings after final run:
- No `Empty thebibliography` warning.
- No undefined citation warning.

## Remaining notes
- Minor overfull box warnings remain in non-reference text layout; bibliography/citation alignment itself is complete.
