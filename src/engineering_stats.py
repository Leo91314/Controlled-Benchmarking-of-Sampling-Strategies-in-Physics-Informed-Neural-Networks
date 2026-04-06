"""Stage-wise statistical audit for the engineering benchmark extension."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute stage-wise stats for engineering benchmark runs")
    parser.add_argument("--registry_csv", type=str, default="experiments/registry.csv")
    parser.add_argument("--pde", type=str, required=True)
    parser.add_argument("--run_prefix", type=str, required=True)
    parser.add_argument("--seeds", type=str, required=True)
    parser.add_argument("--stage_label", type=str, required=True)
    parser.add_argument("--history_csv", type=str, required=True)
    parser.add_argument("--summary_json", type=str, required=True)
    parser.add_argument("--summary_csv", type=str, required=True)
    parser.add_argument("--bootstrap_samples", type=int, default=5000)
    parser.add_argument("--bootstrap_seed", type=int, default=123)
    return parser.parse_args()


def bootstrap_mean_diff(
    baseline: np.ndarray,
    candidate: np.ndarray,
    n_samples: int,
    seed: int,
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_samples):
        boot_baseline = rng.choice(baseline, size=len(baseline), replace=True)
        boot_candidate = rng.choice(candidate, size=len(candidate), replace=True)
        draws.append(float(np.mean(boot_baseline) - np.mean(boot_candidate)))
    low, high = np.percentile(draws, [2.5, 97.5])
    return float(low), float(high)


def cohens_d_from_improvement(baseline: np.ndarray, candidate: np.ndarray) -> float:
    if len(baseline) < 2 or len(candidate) < 2:
        return float("nan")
    pooled_var = (
        ((len(baseline) - 1) * np.var(baseline, ddof=1))
        + ((len(candidate) - 1) * np.var(candidate, ddof=1))
    ) / (len(baseline) + len(candidate) - 2)
    if pooled_var <= 0.0:
        return float("nan")
    return float((np.mean(baseline) - np.mean(candidate)) / np.sqrt(pooled_var))


def collect_formal_rows(df: pd.DataFrame, pde: str, run_prefix: str, seeds: list[int]) -> pd.DataFrame:
    seed_set = set(seeds)
    formal_mask = (
        (df["pde"] == pde)
        & (df["status"] == "completed")
        & df["exp_id"].astype(str).str.match(rf"^{run_prefix}_(uniform|residual|hybrid)_formal_seed\d+$", na=False)
        & df["seed"].astype("Int64").isin(seed_set)
    )
    return df.loc[formal_mask].copy()


def compute_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for sampler in ["uniform", "residual", "hybrid_rb"]:
        sampler_df = df[df["sampler"] == sampler]
        if sampler_df.empty:
            continue
        rows.append(
            {
                "sampler": sampler,
                "n_runs": int(len(sampler_df)),
                "relative_l2_mean": float(sampler_df["relative_l2"].mean()),
                "relative_l2_std": float(sampler_df["relative_l2"].std(ddof=0)),
                "boundary_error_mean": float(sampler_df["boundary_error"].mean()),
                "boundary_error_std": float(sampler_df["boundary_error"].std(ddof=0)),
                "residual_mse_mean": float(sampler_df["residual_mse"].mean()),
                "residual_mse_std": float(sampler_df["residual_mse"].std(ddof=0)),
                "wall_clock_sec_mean": float(sampler_df["wall_clock_sec"].mean()),
                "wall_clock_sec_std": float(sampler_df["wall_clock_sec"].std(ddof=0)),
            }
        )
    return pd.DataFrame(rows)


def comparison_record(
    df: pd.DataFrame,
    baseline_sampler: str,
    candidate_sampler: str,
    bootstrap_samples: int,
    bootstrap_seed: int,
) -> dict[str, float | str | bool]:
    baseline = df[df["sampler"] == baseline_sampler]["relative_l2"].to_numpy(dtype=float)
    candidate = df[df["sampler"] == candidate_sampler]["relative_l2"].to_numpy(dtype=float)
    if len(baseline) == 0 or len(candidate) == 0:
        raise ValueError(f"Missing data for comparison {baseline_sampler} vs {candidate_sampler}")

    ttest = stats.ttest_ind(baseline, candidate, equal_var=False, alternative="two-sided")
    mean_diff = float(np.mean(baseline) - np.mean(candidate))
    ci_low, ci_high = bootstrap_mean_diff(
        baseline=baseline,
        candidate=candidate,
        n_samples=bootstrap_samples,
        seed=bootstrap_seed,
    )
    effect_size = cohens_d_from_improvement(baseline, candidate)
    return {
        "comparison": f"{candidate_sampler}_vs_{baseline_sampler}",
        "baseline_sampler": baseline_sampler,
        "candidate_sampler": candidate_sampler,
        "n_baseline": int(len(baseline)),
        "n_candidate": int(len(candidate)),
        "mean_diff_baseline_minus_candidate": mean_diff,
        "welch_t_pvalue": float(ttest.pvalue),
        "bootstrap_ci_low": ci_low,
        "bootstrap_ci_high": ci_high,
        "effect_size_d": effect_size,
        "candidate_better": bool(mean_diff > 0.0),
    }


def main() -> None:
    args = parse_args()
    registry_csv = Path(args.registry_csv)
    df = pd.read_csv(registry_csv)
    for col in ["relative_l2", "boundary_error", "residual_mse", "wall_clock_sec"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    seeds = [int(token) for token in args.seeds.split(",") if token.strip()]
    formal_df = collect_formal_rows(df=df, pde=args.pde, run_prefix=args.run_prefix, seeds=seeds)
    if formal_df.empty:
        raise ValueError("No formal rows found for requested engineering benchmark stage")

    summary_df = compute_summary(formal_df)
    summary_df.to_csv(args.summary_csv, index=False)

    comparisons = [
        comparison_record(formal_df, "uniform", "residual", args.bootstrap_samples, args.bootstrap_seed),
        comparison_record(formal_df, "residual", "hybrid_rb", args.bootstrap_samples, args.bootstrap_seed + 1),
        comparison_record(formal_df, "uniform", "hybrid_rb", args.bootstrap_samples, args.bootstrap_seed + 2),
    ]

    history_path = Path(args.history_csv)
    stage_rows = []
    for record in comparisons:
        stage_row = {"stage_label": args.stage_label, "pde": args.pde, "seeds": ",".join(map(str, seeds))}
        stage_row.update(record)
        stage_rows.append(stage_row)
    stage_df = pd.DataFrame(stage_rows)
    if history_path.exists():
        prev = pd.read_csv(history_path)
        history_df = pd.concat([prev, stage_df], ignore_index=True)
        history_df = history_df.drop_duplicates(subset=["stage_label", "comparison"], keep="last")
    else:
        history_df = stage_df
    history_df.to_csv(history_path, index=False)

    primary_history = history_df[history_df["comparison"] == "residual_vs_uniform"].copy()
    primary_history["candidate_better"] = primary_history["candidate_better"].astype(bool)
    direction_consistent = bool(primary_history["candidate_better"].nunique() == 1 and primary_history["candidate_better"].iloc[0])
    primary_row = stage_df[stage_df["comparison"] == "residual_vs_uniform"].iloc[0].to_dict()
    primary_established = bool(
        primary_row["welch_t_pvalue"] < 0.05
        and primary_row["bootstrap_ci_low"] > 0.0
        and direction_consistent
    )

    result = {
        "stage_label": args.stage_label,
        "pde": args.pde,
        "seeds": seeds,
        "summary_rows": summary_df.to_dict(orient="records"),
        "comparisons": comparisons,
        "primary_direction_consistent_across_stages": direction_consistent,
        "primary_established": primary_established,
    }
    Path(args.summary_json).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
