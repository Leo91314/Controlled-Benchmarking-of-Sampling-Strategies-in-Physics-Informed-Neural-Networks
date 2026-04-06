"""Aggregate experiment runs into registry, summary tables, and report figures."""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.utils import ensure_dir, load_yaml


REGISTRY_COLUMNS = [
    "exp_id",
    "timestamp",
    "pde",
    "sampler",
    "seed",
    "status",
    "epochs",
    "relative_l2",
    "boundary_error",
    "residual_mse",
    "wall_clock_sec",
    "epochs_to_threshold",
    "run_dir",
    "notes",
]


@dataclass
class RunRecord:
    exp_id: str
    timestamp: str
    pde: str
    sampler: str
    seed: int | None
    status: str
    epochs: int | None
    relative_l2: float | None
    boundary_error: float | None
    residual_mse: float | None
    wall_clock_sec: float | None
    epochs_to_threshold: int | None
    run_dir: str
    notes: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "exp_id": self.exp_id,
            "timestamp": self.timestamp,
            "pde": self.pde,
            "sampler": self.sampler,
            "seed": self.seed if self.seed is not None else "",
            "status": self.status,
            "epochs": self.epochs if self.epochs is not None else "",
            "relative_l2": self.relative_l2 if self.relative_l2 is not None else "",
            "boundary_error": self.boundary_error if self.boundary_error is not None else "",
            "residual_mse": self.residual_mse if self.residual_mse is not None else "",
            "wall_clock_sec": self.wall_clock_sec if self.wall_clock_sec is not None else "",
            "epochs_to_threshold": self.epochs_to_threshold if self.epochs_to_threshold is not None else "",
            "run_dir": self.run_dir,
            "notes": self.notes,
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate PINN experiment results")
    parser.add_argument("--runs_dir", type=str, default="experiments/runs")
    parser.add_argument("--registry_csv", type=str, default="experiments/registry.csv")
    parser.add_argument("--summaries_dir", type=str, default="experiments/summaries")
    parser.add_argument("--reports_tables_dir", type=str, default="reports/tables")
    parser.add_argument("--reports_figures_dir", type=str, default="reports/figures")
    parser.add_argument("--error_threshold", type=float, default=1e-2)
    parser.add_argument(
        "--analysis_mode",
        type=str,
        choices=["seed_only", "all"],
        default="seed_only",
        help="seed_only excludes non *_seedN runs from summary stats",
    )
    return parser.parse_args()


def read_train_log(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    df = pd.read_csv(path)
    if df.empty:
        return None
    return df


def compute_epochs_to_threshold(df: pd.DataFrame, threshold: float) -> int | None:
    hits = df[df["relative_l2"] <= threshold]
    if hits.empty:
        return None
    return int(hits.iloc[0]["epoch"])


def load_config_seed(cfg: dict[str, Any]) -> int | None:
    runtime_seed = cfg.get("runtime", {}).get("seed")
    run_seed = cfg.get("run", {}).get("seed")
    seed = runtime_seed if runtime_seed is not None else run_seed
    if seed is None:
        return None
    return int(seed)


def collect_run_record(run_dir: Path, threshold: float) -> RunRecord:
    metrics_path = run_dir / "metrics.json"
    config_path = run_dir / "config_snapshot.yaml"
    train_log_path = run_dir / "train_log.csv"
    figures_dir = run_dir / "figures"

    missing: list[str] = []
    if not metrics_path.exists():
        missing.append("metrics.json")
    if not config_path.exists():
        missing.append("config_snapshot.yaml")
    if not train_log_path.exists():
        missing.append("train_log.csv")
    if not figures_dir.exists() or not any(figures_dir.glob("*.png")):
        missing.append("figures/*.png")

    metrics: dict[str, Any] = {}
    cfg: dict[str, Any] = {}
    train_df: pd.DataFrame | None = None

    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as f:
            metrics = json.load(f)
    if config_path.exists():
        cfg = load_yaml(config_path)
    if train_log_path.exists():
        train_df = read_train_log(train_log_path)

    pde = str(metrics.get("pde") or cfg.get("pde", {}).get("name", "unknown"))
    sampler = str(metrics.get("sampler") or cfg.get("sampler", {}).get("name", "unknown"))
    seed = load_config_seed(cfg)

    epochs: int | None = None
    wall_clock_sec: float | None = None
    if train_df is not None:
        epochs = int(train_df.iloc[-1]["epoch"])
        wall_clock_sec = float(train_df.iloc[-1]["wall_clock_sec"])

    if metrics.get("wall_clock_sec") is not None:
        wall_clock_sec = float(metrics["wall_clock_sec"])

    epochs_to_threshold = None
    if train_df is not None:
        epochs_to_threshold = compute_epochs_to_threshold(train_df, threshold)

    status = "completed" if not missing else "failed"
    notes = "" if not missing else ("missing: " + ", ".join(missing))

    timestamp = ""
    if metrics_path.exists():
        timestamp = pd.Timestamp(metrics_path.stat().st_mtime, unit="s").isoformat()

    return RunRecord(
        exp_id=run_dir.name,
        timestamp=timestamp,
        pde=pde,
        sampler=sampler,
        seed=seed,
        status=status,
        epochs=epochs,
        relative_l2=float(metrics["relative_l2_error"]) if metrics.get("relative_l2_error") is not None else None,
        boundary_error=float(metrics["boundary_error"]) if metrics.get("boundary_error") is not None else None,
        residual_mse=float(metrics["residual_mse"]) if metrics.get("residual_mse") is not None else None,
        wall_clock_sec=wall_clock_sec,
        epochs_to_threshold=epochs_to_threshold,
        run_dir=str(run_dir),
        notes=notes,
    )


def write_registry(path: Path, records: list[RunRecord]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=REGISTRY_COLUMNS)
        writer.writeheader()
        for r in sorted(records, key=lambda x: x.exp_id):
            writer.writerow(r.as_dict())


def select_analysis_subset(df_completed: pd.DataFrame, analysis_mode: str) -> pd.DataFrame:
    if df_completed.empty:
        return df_completed
    if analysis_mode == "all":
        return df_completed

    seed_rows = df_completed[df_completed["exp_id"].astype(str).str.contains(r"_seed\d+$", regex=True)].copy()
    if not seed_rows.empty:
        return seed_rows
    return df_completed


def summarize_completed(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()

    group_cols = ["pde", "sampler"]
    value_cols = ["relative_l2", "boundary_error", "residual_mse", "wall_clock_sec", "epochs_to_threshold"]

    agg_rows: list[dict[str, Any]] = []
    grouped = df.groupby(group_cols, dropna=False)
    for (pde, sampler), group_df in grouped:
        row: dict[str, Any] = {"pde": pde, "sampler": sampler, "n_runs": int(len(group_df))}
        for col in value_cols:
            series = pd.to_numeric(group_df[col], errors="coerce").dropna()
            row[f"{col}_mean"] = float(series.mean()) if not series.empty else np.nan
            row[f"{col}_std"] = float(series.std(ddof=0)) if not series.empty else np.nan
        agg_rows.append(row)
    return pd.DataFrame(agg_rows).sort_values(["pde", "sampler"])


def save_tables(summary_df: pd.DataFrame, reports_tables_dir: Path, summaries_dir: Path) -> None:
    ensure_dir(reports_tables_dir)
    ensure_dir(summaries_dir)

    main_results_path = summaries_dir / "main_results.csv"
    summary_df.to_csv(main_results_path, index=False)

    (reports_tables_dir / "main_results.csv").write_text(main_results_path.read_text(encoding="utf-8"), encoding="utf-8")

    wall_cols = ["pde", "sampler", "n_runs", "wall_clock_sec_mean", "wall_clock_sec_std", "epochs_to_threshold_mean"]
    wall_df = summary_df[wall_cols] if not summary_df.empty else pd.DataFrame(columns=wall_cols)
    wall_df.to_csv(reports_tables_dir / "wall_clock_cost.csv", index=False)

    ablation_cols = [
        "pde",
        "sampler",
        "n_runs",
        "relative_l2_mean",
        "relative_l2_std",
        "boundary_error_mean",
        "boundary_error_std",
        "residual_mse_mean",
        "residual_mse_std",
    ]
    ablation_df = summary_df[ablation_cols] if not summary_df.empty else pd.DataFrame(columns=ablation_cols)
    ablation_df.to_csv(reports_tables_dir / "ablation_results.csv", index=False)


def pde_slug(pde_name: str) -> str:
    mapping = {
        "poisson_1d": "poisson",
        "burgers_1d_steady": "burgers",
        "helmholtz_1d": "helmholtz",
        "heat2d_plate": "heat2d_plate",
    }
    if pde_name in mapping:
        return mapping[pde_name]
    return pde_name.replace("/", "_").replace(" ", "_")


def plot_summary(summary_df: pd.DataFrame, reports_figures_dir: Path) -> None:
    ensure_dir(reports_figures_dir)
    if summary_df.empty:
        return

    order = ["uniform", "residual", "hybrid_rb"]
    for pde_name in sorted(summary_df["pde"].dropna().unique()):
        pde_df = summary_df[summary_df["pde"] == pde_name]
        if pde_df.empty:
            continue
        pde_df = pde_df.assign(sampler=pd.Categorical(pde_df["sampler"], order)).sort_values("sampler")
        slug = pde_slug(str(pde_name))

        fig1 = reports_figures_dir / f"{slug}_relative_l2_bar.png"
        plt.figure(figsize=(7, 4))
        means = pde_df["relative_l2_mean"].to_numpy(dtype=float)
        stds = np.nan_to_num(pde_df["relative_l2_std"].to_numpy(dtype=float), nan=0.0)
        plt.bar(pde_df["sampler"].astype(str), means, yerr=stds, capsize=3)
        plt.yscale("log")
        plt.ylabel("Relative L2 Error")
        plt.title(f"{pde_name} Sampler Comparison")
        plt.tight_layout()
        plt.savefig(fig1, dpi=180)
        plt.close()

        fig2 = reports_figures_dir / f"{slug}_wall_clock_bar.png"
        plt.figure(figsize=(7, 4))
        means = pde_df["wall_clock_sec_mean"].to_numpy(dtype=float)
        stds = np.nan_to_num(pde_df["wall_clock_sec_std"].to_numpy(dtype=float), nan=0.0)
        plt.bar(pde_df["sampler"].astype(str), means, yerr=stds, capsize=3)
        plt.ylabel("Wall-clock (sec)")
        plt.title(f"{pde_name} Runtime Cost")
        plt.tight_layout()
        plt.savefig(fig2, dpi=180)
        plt.close()


def plot_convergence(df_for_analysis: pd.DataFrame, reports_figures_dir: Path) -> None:
    ensure_dir(reports_figures_dir)
    if df_for_analysis.empty:
        return

    for pde_name in sorted(df_for_analysis["pde"].dropna().unique()):
        pde_rows = df_for_analysis[df_for_analysis["pde"] == pde_name]
        if pde_rows.empty:
            continue

        plt.figure(figsize=(8, 4.5))
        drawn = 0
        for _, row in pde_rows.iterrows():
            run_dir = Path(str(row["run_dir"]))
            train_log = run_dir / "train_log.csv"
            cfg_path = run_dir / "config_snapshot.yaml"
            if not train_log.exists() or not cfg_path.exists():
                continue

            train_df = pd.read_csv(train_log)
            if train_df.empty:
                continue

            cfg = load_yaml(cfg_path)
            sampler = str(cfg.get("sampler", {}).get("name", "unknown"))
            seed = cfg.get("runtime", {}).get("seed", cfg.get("run", {}).get("seed", "na"))
            label = f"{sampler}-seed{seed}"
            plt.plot(train_df["epoch"], train_df["relative_l2"], alpha=0.7, linewidth=1.2, label=label)
            drawn += 1

        if drawn == 0:
            plt.close()
            continue

        plt.yscale("log")
        plt.xlabel("Epoch")
        plt.ylabel("Relative L2")
        plt.title(f"{pde_name} Convergence Curves")
        plt.legend(fontsize=7, ncol=2)
        plt.tight_layout()
        slug = pde_slug(str(pde_name))
        plt.savefig(reports_figures_dir / f"{slug}_convergence_curves.png", dpi=180)
        plt.close()


def main() -> None:
    args = parse_args()
    runs_dir = Path(args.runs_dir)
    registry_csv = Path(args.registry_csv)
    summaries_dir = Path(args.summaries_dir)
    reports_tables_dir = Path(args.reports_tables_dir)
    reports_figures_dir = Path(args.reports_figures_dir)

    ensure_dir(runs_dir)
    ensure_dir(registry_csv.parent)
    ensure_dir(summaries_dir)
    ensure_dir(reports_tables_dir)
    ensure_dir(reports_figures_dir)

    run_dirs = [p for p in runs_dir.iterdir() if p.is_dir()]
    records = [collect_run_record(run_dir, args.error_threshold) for run_dir in run_dirs]

    write_registry(registry_csv, records)
    df_registry = pd.DataFrame([r.as_dict() for r in records])

    completed_all = df_registry[df_registry["status"] == "completed"].copy() if not df_registry.empty else pd.DataFrame()
    completed_for_analysis = select_analysis_subset(completed_all, args.analysis_mode)
    summary_df = summarize_completed(completed_for_analysis)

    save_tables(summary_df, reports_tables_dir, summaries_dir)
    plot_summary(summary_df, reports_figures_dir)
    plot_convergence(completed_for_analysis, reports_figures_dir)

    print(f"[aggregate] registry: {registry_csv}")
    print(f"[aggregate] completed runs: {len(completed_all)} / total runs: {len(df_registry)}")
    print(f"[aggregate] runs used for summary: {len(completed_for_analysis)} (mode={args.analysis_mode})")
    if not summary_df.empty:
        print(f"[aggregate] summary tables: {summaries_dir}")
        print(f"[aggregate] report tables: {reports_tables_dir}")
        print(f"[aggregate] report figures: {reports_figures_dir}")


if __name__ == "__main__":
    main()
