# Tier 3 Wall-Clock Stability Summary

Date: 2026-04-02
Scope: small-value enhancement (runtime stability), no new training.

## Data source
- `experiments/registry.csv`
- seed-only runs (`exp_id` matching `_seedN`)

## Output table
- `reports/tables/wall_clock_stability_summary.csv`

## Key observations
1. Across all PDEs, uniform sampling has the lowest runtime mean.
2. residual and hybrid_rb increase runtime and often have higher runtime CV than uniform.
3. Runtime variability is most pronounced in Poisson-hybrid_rb and Burgers-residual in current runs.

## Interpretation boundary
- This summary quantifies runtime stability only.
- It does not by itself imply accuracy superiority.
