# Pre-Submission Checklist Audit (Doc-Only)

Date: 2026-04-02
Scope: terminology consistency, figure/table reference integrity, and draft-marker consistency

## Checks executed
1. Bibliography style and citation command consistency
- `paper/main.tex` uses `\bibliographystyle{elsarticle-num}` and `\bibliography{refs}`.
- Citations in sections 01--04 use `\cite{...}` consistently.

2. Label/ref integrity
- Parsed labels and refs from sections 01--06.
- Result:
  - total labels: 4
  - total refs: 4
  - duplicate labels: none
  - missing refs: none

3. Draft-marker consistency
- All sections 01--06 include explicit draft markers (`\textbf{Draft...}`).

4. Compile check
- Command: `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`
- Result: `LATEXMK_EXIT=0`
- No bibliography/citation undefined warnings.

## Minimal wording adjustment applied
- `paper/sections/03_experiments.tex`
  - Changed `Burgers/Helmholtz` to `Burgers and Helmholtz`.
  - Purpose: reduce line-breaking pressure without changing technical meaning.

## Remaining issues
- One minor overfull warning remains in `main.log`:
  - `Overfull \hbox (2.22221pt too wide) has occurred while \output is active`
- This is a layout-level minor issue and does not affect reference integrity or compile success.
