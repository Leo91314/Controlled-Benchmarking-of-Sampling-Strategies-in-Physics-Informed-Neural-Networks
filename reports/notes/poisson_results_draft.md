# Poisson Results Draft Note (CAMWA style, evidence-bounded)

Date: 2026-04-02

## Scope
- This draft is restricted to Poisson main results only.
- No claim is made for Burgers/Helmholtz in this note.

## Data sources used
- `reports/tables/main_results.csv` (Poisson rows)
- `reports/notes/poisson_main_result_audit.md`
- `reports/figures/poisson_relative_l2_bar.png`
- `reports/figures/poisson_wall_clock_bar.png`
- `reports/figures/poisson_convergence_curves.png`
- `DECISIONS.md` (D-0012)

## Main comparison definition
- Main set: 9 audited runs, 3 seeds per sampler.
- Samplers: `uniform`, `residual`, `hybrid_rb`.
- Seeds: 42/43/44.
- Protocol consistency: audited as PASS; non-sampler budget fields are aligned.

## Draft-ready statements (aligned with current evidence)
1. Residual has the lowest Poisson relative L2 mean (`0.003114...`), followed by hybrid_rb (`0.005186...`), then uniform (`0.012619...`).
2. Residual also has the lowest boundary error mean; hybrid_rb is intermediate; uniform is highest.
3. Runtime trade-off exists: uniform is fastest (`1.4095... s` mean), residual/hybrid_rb are slower (`2.1727...` and `2.1346... s`).
4. Auxiliary runs (`poisson_uniform_sanity` and non-seed legacy `poisson_*_smoke`) are smoke/supporting only and are excluded from main statistics.
5. Current evidence supports a Poisson-only results paragraph, not cross-PDE generalization.

## Non-claims (must not be written)
- No statement that one sampler is universally best across all PDEs.
- No cross-task or cross-model generalization claim.
- No claim beyond the audited protocol and current 3-seed Poisson evidence.
