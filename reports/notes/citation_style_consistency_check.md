# Citation Style Consistency Check

Date: 2026-04-02
Scope: citation style consistency only (no experiment/content expansion)

## Checks performed
1. Verified bibliography style in `paper/main.tex`:
   - `\bibliographystyle{elsarticle-num}`
   - `\bibliography{refs}`
2. Verified citation command usage in sections 01-04:
   - all citations use `\cite{...}` consistently.
3. Recompiled manuscript:
   - `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`

## Minimal style fixes applied
- In `paper/refs.bib`, protected acronym capitalization in titles to avoid BibTeX downcasing in `main.bbl`:
  - `{DeepXDE}`
  - `{DGM}`
  - `{PINNs}`

## Compile outcome
- `LATEXMK_EXIT=0`
- No natbib/bibliography warnings for empty or undefined citations.

## Notes
- This check only standardized citation rendering style.
- No changes to experiments, results, or research scope.
