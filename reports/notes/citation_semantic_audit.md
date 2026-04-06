# Citation Semantic Audit

Date: 2026-04-02
Scope: semantic alignment audit for citation-claim matching in Introduction / Method / Experiments only

## Sections audited
- `paper/sections/01_introduction.tex`
- `paper/sections/02_method.tex`
- `paper/sections/03_experiments.tex`
- (Checked but not modified for citation insertion) `paper/sections/04_results.tex`

## Sentence-level adjustments made (minimal)
1. `01_introduction.tex` (first paragraph)
- Before: adaptive-sampling claim jointly attributed to `wu2023sampling` and `lu2021deepxde`.
- Issue: `lu2021deepxde` is primarily a software/library reference, not a dedicated adaptive-sampling analysis paper.
- After: adaptive-sampling claim is attributed primarily to `wu2023sampling`; `lu2021deepxde` is reframed as implementation-convention support.

2. `02_method.tex` (final paragraph)
- Before: residual/adaptive sampling analyses cited as `wu2023sampling,lu2021deepxde` together.
- Issue: same semantic mismatch as above.
- After: `wu2023sampling` supports adaptive sampling rationale; `lu2021deepxde` supports implementation practice wording; `wang2021grad,wang2022ntk` remain tied specifically to optimization-stability diagnostics.

3. `03_experiments.tex` (metrics paragraph)
- Before: full metric set described as “consistent with” `wang2021grad,wang2022ntk`.
- Issue: these two papers more directly support optimization-stability analysis than exhaustive metric taxonomy.
- After: metric list kept unchanged, and citation role narrowed to “optimization-sensitive behavior / training stability” motivation.

## Citation points judged well-matched (no change)
- `raissi2019pinn` for standard PINN framework statement.
- `karniadakis2021piml` for broad PINN/PIML context.
- `lagaris1998annpde,sirignano2018dgm,e2018deepritz,han2018highdim` for broader neural-PDE lineage context.

## Remaining potentially weak points
- No high-risk mismatch found after revisions.
- Minor residual weakness: `lu2021deepxde` is still an implementation/library citation rather than a methodological proof source; current wording explicitly treats it as implementation-context support, which is acceptable.
