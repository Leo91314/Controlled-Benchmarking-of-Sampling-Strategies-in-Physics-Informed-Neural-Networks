"""Regenerate publication-quality figures from audited experiment artifacts.

This module never alters experiment data. It only re-reads existing
metrics, train logs, checkpoints, and configuration snapshots to produce a
unified figure set under ``reports/figures_final``.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from cycler import cycler
from matplotlib import colors as mcolors

from src.models.pinn import PINN
from src.pde import Burgers1DSteady, Helmholtz1D, Poisson1D
from src.utils import ensure_dir, load_yaml, resolve_device


SAMPLER_ORDER = ["uniform", "residual", "hybrid_rb"]
SAMPLER_COLOR = {
    "uniform": "#1f77b4",
    "residual": "#ff7f0e",
    "hybrid_rb": "#2ca02c",
}
SAMPLER_LINESTYLE = {
    "uniform": "--",
    "residual": "-",
    "hybrid_rb": "-.",
}
SAMPLER_MARKER = {
    "uniform": "o",
    "residual": "s",
    "hybrid_rb": "^",
}
PDE_LABEL = {
    "poisson_1d": "Poisson",
    "burgers_1d_steady": "Burgers",
    "helmholtz_1d": "Helmholtz",
}
PDE_SLUG = {
    "poisson_1d": "poisson",
    "burgers_1d_steady": "burgers",
    "helmholtz_1d": "helmholtz",
}
SINGLE_COL = (3.15, 2.35)
DOUBLE_COL = (6.70, 2.70)
DOUBLE_COL_TALL = (6.70, 4.60)
RUNTIME_COL = (3.15, 1.50)
OUTPUT_FORMATS = ("pdf", "png", "svg")
REPRESENTATIVE_SEED = 42


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Redraw publication-quality figures from real experiment data.")
    parser.add_argument("--runs_dir", type=str, default="experiments/runs")
    parser.add_argument("--summary_csv", type=str, default="reports/tables/main_results.csv")
    parser.add_argument("--output_dir", type=str, default="reports/figures_final")
    parser.add_argument("--device", type=str, default=None)
    parser.add_argument("--dpi", type=int, default=320)
    return parser.parse_args()


def apply_publication_style() -> None:
    """Use a consistent journal-style theme without matplotlib defaults."""
    plt.rcdefaults()
    plt.rcParams.update(
        {
            "figure.dpi": 100,
            "savefig.dpi": 320,
            "savefig.bbox": None,
            "savefig.pad_inches": 0.02,
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 8.5,
            "axes.titlesize": 9.0,
            "axes.labelsize": 8.5,
            "axes.linewidth": 0.85,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
            "axes.axisbelow": True,
            "axes.prop_cycle": cycler(color=[SAMPLER_COLOR[s] for s in SAMPLER_ORDER]),
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "xtick.major.width": 0.8,
            "ytick.major.width": 0.8,
            "xtick.minor.width": 0.6,
            "ytick.minor.width": 0.6,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "legend.frameon": False,
            "legend.fontsize": 8.0,
            "legend.handlelength": 2.2,
            "lines.linewidth": 1.4,
            "lines.markersize": 4.2,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def sampler_pretty(name: str) -> str:
    return {"uniform": "Uniform", "residual": "Residual", "hybrid_rb": "Hybrid-RB"}.get(name, name)


def pde_label(name: str) -> str:
    return PDE_LABEL.get(name, name)


def pde_slug(name: str) -> str:
    return PDE_SLUG.get(name, name.replace("/", "_").replace(" ", "_"))


def add_light_ygrid(ax: plt.Axes) -> None:
    ax.yaxis.grid(True, which="major", color="#c7c7c7", alpha=0.18, linewidth=0.6)


def add_panel_labels(axes: list[plt.Axes]) -> None:
    for idx, ax in enumerate(axes):
        ax.text(
            0.0,
            1.02,
            f"({chr(ord('a') + idx)})",
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )


def save_figure(fig: plt.Figure, output_dir: Path, stem: str, dpi: int) -> list[Path]:
    paths: list[Path] = []
    for ext in OUTPUT_FORMATS:
        path = output_dir / f"{stem}.{ext}"
        if ext == "png":
            fig.savefig(path, dpi=max(dpi, 320), transparent=False)
        else:
            fig.savefig(path)
        paths.append(path)
    plt.close(fig)
    return paths


def build_pde(pde_cfg: dict[str, Any], device: str):
    pde_name = str(pde_cfg.get("name", "poisson_1d"))
    if pde_name == "poisson_1d":
        return Poisson1D(domain=tuple(pde_cfg.get("domain", [0.0, 1.0])), device=device)
    if pde_name == "burgers_1d_steady":
        return Burgers1DSteady(
            domain=tuple(pde_cfg.get("domain", [-1.0, 1.0])),
            nu=float(pde_cfg.get("nu", 0.01)),
            device=device,
        )
    if pde_name == "helmholtz_1d":
        return Helmholtz1D(
            domain=tuple(pde_cfg.get("domain", [0.0, 1.0])),
            wave_number=float(pde_cfg.get("wave_number", 3.0)),
            device=device,
        )
    raise ValueError(f"Unsupported pde.name={pde_name}")


def discover_runs(runs_dir: Path) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    seed_pattern = re.compile(r"_seed\d+$")
    for run_dir in sorted(runs_dir.iterdir()):
        if not run_dir.is_dir():
            continue

        config_path = run_dir / "config_snapshot.yaml"
        metrics_path = run_dir / "metrics.json"
        train_log_path = run_dir / "train_log.csv"
        if not (config_path.exists() and metrics_path.exists() and train_log_path.exists()):
            continue
        if not seed_pattern.search(run_dir.name):
            continue

        cfg = load_yaml(config_path)
        with open(metrics_path, "r", encoding="utf-8") as f:
            metrics = json.load(f)

        rows.append(
            {
                "exp_id": run_dir.name,
                "run_dir": run_dir,
                "pde": str(cfg.get("pde", {}).get("name", metrics.get("pde", "unknown"))),
                "sampler": str(cfg.get("sampler", {}).get("name", metrics.get("sampler", "unknown"))),
                "seed": int(cfg.get("runtime", {}).get("seed", cfg.get("run", {}).get("seed", -1))),
                "relative_l2": float(metrics.get("relative_l2_error", np.nan)),
                "boundary_error": float(metrics.get("boundary_error", np.nan)),
                "residual_mse": float(metrics.get("residual_mse", np.nan)),
                "wall_clock_sec": float(metrics.get("wall_clock_sec", np.nan)),
            }
        )
    if not rows:
        raise FileNotFoundError(f"No seed-based completed runs found under {runs_dir}")
    df = pd.DataFrame(rows)
    df["sampler"] = pd.Categorical(df["sampler"], categories=SAMPLER_ORDER, ordered=True)
    return df.sort_values(["pde", "sampler", "seed"]).reset_index(drop=True)


def load_train_log(run_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(run_dir / "train_log.csv")
    if df.empty:
        raise ValueError(f"Empty train log: {run_dir / 'train_log.csv'}")
    return df


def select_representative_row(group_df: pd.DataFrame) -> pd.Series:
    seed42 = group_df[group_df["seed"] == REPRESENTATIVE_SEED]
    if not seed42.empty:
        return seed42.iloc[0]
    ordered = group_df.sort_values("relative_l2").reset_index(drop=True)
    return ordered.iloc[len(ordered) // 2]


def load_model_and_solution(row: pd.Series, device_hint: str | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    run_dir = Path(row["run_dir"])
    cfg = load_yaml(run_dir / "config_snapshot.yaml")
    device = resolve_device(device_hint or cfg.get("runtime", {}).get("device") or cfg.get("run", {}).get("device", "cpu"))

    model_cfg = cfg.get("model", {})
    model = PINN(
        input_dim=int(model_cfg.get("input_dim", 1)),
        output_dim=int(model_cfg.get("output_dim", 1)),
        width=int(model_cfg.get("width", 64)),
        depth=int(model_cfg.get("depth", 3)),
        activation=str(model_cfg.get("activation", "tanh")),
    ).to(device)
    checkpoint_path = run_dir / str(cfg.get("artifacts", {}).get("checkpoint", "model.pt"))
    try:
        checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    except TypeError:
        checkpoint = torch.load(checkpoint_path, map_location=device)
    state_dict = checkpoint["model_state_dict"] if "model_state_dict" in checkpoint else checkpoint
    model.load_state_dict(state_dict)
    model.eval()

    pde = build_pde(cfg.get("pde", {}), device)
    n_eval = int(cfg.get("eval", {}).get("n_eval_points", 400))
    x_eval = pde.make_eval_grid(n_eval)
    with torch.no_grad():
        pred = model(x_eval)
        truth = pde.exact_solution(x_eval)

    x_np = x_eval.squeeze(-1).detach().cpu().numpy()
    pred_np = pred.squeeze(-1).detach().cpu().numpy()
    truth_np = truth.squeeze(-1).detach().cpu().numpy()
    signed_err_np = pred_np - truth_np
    return x_np, pred_np, truth_np, signed_err_np


def plot_convergence_for_pde(pde_name: str, runs_df: pd.DataFrame, output_dir: Path, dpi: int) -> list[Path]:
    fig, ax = plt.subplots(figsize=DOUBLE_COL)
    final_stats: list[tuple[str, float, float]] = []

    for sampler in SAMPLER_ORDER:
        sampler_rows = runs_df[runs_df["sampler"] == sampler]
        if sampler_rows.empty:
            continue
        series_list: list[pd.Series] = []
        epoch_ref: np.ndarray | None = None
        for _, row in sampler_rows.iterrows():
            train_df = load_train_log(Path(row["run_dir"]))
            epoch = train_df["epoch"].to_numpy(dtype=float)
            rel = np.maximum(train_df["relative_l2"].to_numpy(dtype=float), 1e-12)
            if epoch_ref is None:
                epoch_ref = epoch
            series_list.append(pd.Series(rel, index=epoch))
        stacked = pd.concat(series_list, axis=1)
        mean = stacked.mean(axis=1).to_numpy(dtype=float)
        std = stacked.std(axis=1, ddof=0).to_numpy(dtype=float)
        x = stacked.index.to_numpy(dtype=float)
        color = SAMPLER_COLOR[sampler]
        ax.plot(
            x,
            mean,
            color=color,
            linestyle=SAMPLER_LINESTYLE[sampler],
            marker=SAMPLER_MARKER[sampler],
            markevery=max(1, len(x) // 5),
            label=sampler_pretty(sampler),
        )
        lower = np.maximum(mean - std, 1e-12)
        upper = np.maximum(mean + std, 1e-12)
        ax.fill_between(x, lower, upper, color=color, alpha=0.14, linewidth=0.0)
        final_stats.append((sampler, float(mean[-1]), float(std[-1])))

    ax.set_yscale("log")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Relative $L_2$ error")
    ax.set_title(f"{pde_label(pde_name)}: convergence comparison across sampling methods")
    add_light_ygrid(ax)
    ax.legend(loc="upper right", ncols=1)

    if final_stats:
        best_sampler, best_final, _ = min(final_stats, key=lambda item: item[1])
        stable_sampler, _, stable_std = min(final_stats, key=lambda item: item[2])
        note = (
            f"Lowest terminal error: {sampler_pretty(best_sampler)}\n"
            f"Narrowest seed spread: {sampler_pretty(stable_sampler)}"
        )
        ax.text(
            0.02,
            0.03,
            note,
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=7.8,
            bbox={"boxstyle": "round,pad=0.22", "facecolor": "white", "edgecolor": "#bdbdbd", "alpha": 0.95},
        )

    add_panel_labels([ax])
    return save_figure(fig, output_dir, f"{pde_slug(pde_name)}_convergence_comparison", dpi)


def plot_error_bars_for_pde(pde_name: str, summary_df: pd.DataFrame, output_dir: Path, dpi: int) -> list[Path]:
    pde_df = summary_df[summary_df["pde"] == pde_name].copy()
    pde_df["sampler"] = pd.Categorical(pde_df["sampler"], categories=SAMPLER_ORDER, ordered=True)
    pde_df = pde_df.sort_values("sampler")

    fig, axes = plt.subplots(1, 2, figsize=DOUBLE_COL, sharex=False)
    metrics = [
        ("relative_l2_mean", "relative_l2_std", "Relative $L_2$ error"),
        ("boundary_error_mean", "boundary_error_std", "Boundary error"),
    ]
    for ax, (mean_col, std_col, ylabel) in zip(axes, metrics):
        x = np.arange(len(pde_df))
        means = pde_df[mean_col].to_numpy(dtype=float)
        stds = np.nan_to_num(pde_df[std_col].to_numpy(dtype=float), nan=0.0)
        for idx, (_, row) in enumerate(pde_df.iterrows()):
            sampler = str(row["sampler"])
            ax.bar(
                idx,
                means[idx],
                yerr=stds[idx],
                width=0.62,
                color=SAMPLER_COLOR[sampler],
                edgecolor="black",
                linewidth=0.6,
                capsize=3.0,
            )
        ax.set_yscale("log")
        ax.set_ylabel(ylabel)
        ax.set_xticks(x, [sampler_pretty(str(s)) for s in pde_df["sampler"]])
        add_light_ygrid(ax)
        best_idx = int(np.argmin(means))
        ymin, ymax = ax.get_ylim()
        y_annot = min(max(means[best_idx] * 1.12, ymin * 1.03), ymax / 1.08)
        ax.text(best_idx, y_annot, "best", ha="center", va="bottom", fontsize=7.4)

    add_panel_labels(list(axes))
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.18, top=0.90, wspace=0.30)
    return save_figure(fig, output_dir, f"{pde_slug(pde_name)}_error_comparison", dpi)


def plot_wall_clock_for_pde(pde_name: str, summary_df: pd.DataFrame, output_dir: Path, dpi: int) -> list[Path]:
    pde_df = summary_df[summary_df["pde"] == pde_name].copy()
    pde_df["sampler"] = pd.Categorical(pde_df["sampler"], categories=SAMPLER_ORDER, ordered=True)
    pde_df = pde_df.sort_values("sampler")

    fig, ax = plt.subplots(figsize=RUNTIME_COL)
    x = np.arange(len(pde_df))
    means = pde_df["wall_clock_sec_mean"].to_numpy(dtype=float)
    stds = np.nan_to_num(pde_df["wall_clock_sec_std"].to_numpy(dtype=float), nan=0.0)
    for idx, (_, row) in enumerate(pde_df.iterrows()):
        sampler = str(row["sampler"])
        ax.bar(
            idx,
            means[idx],
            yerr=stds[idx],
            width=0.62,
            color=SAMPLER_COLOR[sampler],
            edgecolor="black",
            linewidth=0.6,
            capsize=3.0,
        )
    ax.set_xticks(x, [sampler_pretty(str(s)) for s in pde_df["sampler"]], rotation=0)
    ax.set_ylabel("Wall-clock time (s)")
    add_light_ygrid(ax)
    fastest_idx = int(np.argmin(means))
    ymin, ymax = ax.get_ylim()
    y_annot = min(means[fastest_idx] + stds[fastest_idx] + (0.03 * means.max()), ymax * 0.95)
    y_annot = max(y_annot, ymin + 0.08 * (ymax - ymin))
    ax.text(fastest_idx, y_annot, "fastest", ha="center", fontsize=7.4)
    add_panel_labels([ax])
    fig.subplots_adjust(left=0.11, right=0.99, bottom=0.22, top=0.90)
    return save_figure(fig, output_dir, f"{pde_slug(pde_name)}_wall_clock_comparison", dpi)


def make_strip(values: np.ndarray, height: int = 36) -> np.ndarray:
    return np.repeat(values[np.newaxis, :], height, axis=0)


def plot_solution_error_for_pde(
    pde_name: str,
    runs_df: pd.DataFrame,
    output_dir: Path,
    device_hint: str | None,
    dpi: int,
) -> list[Path]:
    representative_rows: list[pd.Series] = []
    pred_list: list[np.ndarray] = []
    truth_list: list[np.ndarray] = []
    err_list: list[np.ndarray] = []

    for sampler in SAMPLER_ORDER:
        group_df = runs_df[runs_df["sampler"] == sampler]
        if group_df.empty:
            continue
        row = select_representative_row(group_df)
        representative_rows.append(row)
        _, pred_np, truth_np, err_np = load_model_and_solution(row, device_hint)
        pred_list.append(pred_np)
        truth_list.append(truth_np)
        err_list.append(err_np)

    if not representative_rows:
        return []

    x_np, _, _, _ = load_model_and_solution(representative_rows[0], device_hint)
    solution_values = np.concatenate(pred_list + truth_list)
    solution_norm = mcolors.Normalize(vmin=float(solution_values.min()), vmax=float(solution_values.max()))
    err_values = np.concatenate(err_list)
    err_max = float(np.max(np.abs(err_values)))
    err_norm = mcolors.TwoSlopeNorm(vmin=-err_max, vcenter=0.0, vmax=err_max)

    fig, axes = plt.subplots(
        len(representative_rows),
        3,
        figsize=(DOUBLE_COL[0], 1.25 * len(representative_rows) + 0.60),
        sharex=True,
    )
    if len(representative_rows) == 1:
        axes = np.array([axes])

    sol_im = None
    err_im = None
    for idx, row in enumerate(representative_rows):
        x_np, pred_np, truth_np, err_np = load_model_and_solution(row, device_hint)
        sampler = str(row["sampler"])
        seed = int(row["seed"])
        panels = [
            (pred_np, "viridis", solution_norm, "Prediction"),
            (truth_np, "viridis", solution_norm, "Ground truth"),
            (err_np, "coolwarm", err_norm, "Signed error"),
        ]
        for col, (values, cmap, norm, title) in enumerate(panels):
            ax = axes[idx, col]
            im = ax.imshow(
                make_strip(values),
                extent=[float(x_np.min()), float(x_np.max()), 0.0, 1.0],
                aspect="auto",
                origin="lower",
                cmap=cmap,
                norm=norm,
                interpolation="nearest",
            )
            ax.set_yticks([])
            if idx == 0:
                ax.set_title(title)
            if idx == len(representative_rows) - 1:
                ax.set_xlabel("$x$")
            if col == 0:
                ax.set_ylabel(f"{sampler_pretty(sampler)}\nseed {seed}", rotation=0, labelpad=25, va="center")
            ax.set_box_aspect(1.0)
            if col < 2:
                sol_im = im
            else:
                err_im = im

    add_panel_labels(list(axes[0, :]))
    # Reserve right margin explicitly so both colorbars stay outside the heatmap panels.
    fig.subplots_adjust(left=0.11, right=0.76, bottom=0.11, top=0.95, wspace=0.18, hspace=0.10)

    if sol_im is not None and err_im is not None:
        # Place both colorbars on the far-right margin (never over any heatmap panel).
        col2_top = axes[0, 1].get_position()
        col2_bot = axes[-1, 1].get_position()
        col3_top = axes[0, 2].get_position()
        col3_bot = axes[-1, 2].get_position()
        cbar_w = 0.012
        cax_sol = fig.add_axes([0.80, col2_bot.y0, cbar_w, col2_top.y1 - col2_bot.y0])
        cax_err = fig.add_axes([0.86, col3_bot.y0, cbar_w, col3_top.y1 - col3_bot.y0])
        fig.colorbar(sol_im, cax=cax_sol, label="Solution value")
        fig.colorbar(err_im, cax=cax_err, label="Prediction - truth")
    else:
        if sol_im is not None:
            fig.colorbar(sol_im, ax=axes[:, :2].ravel().tolist(), fraction=0.025, pad=0.02, aspect=30, label="Solution value")
        if err_im is not None:
            fig.colorbar(err_im, ax=axes[:, 2].ravel().tolist(), fraction=0.040, pad=0.03, aspect=30, label="Prediction - truth")
    return save_figure(fig, output_dir, f"{pde_slug(pde_name)}_solution_error_comparison", dpi)


def plot_helmholtz_failure_case(
    runs_df: pd.DataFrame,
    output_dir: Path,
    device_hint: str | None,
    dpi: int,
) -> list[Path]:
    common_seed_rows = runs_df[runs_df["seed"] == REPRESENTATIVE_SEED].copy()
    if common_seed_rows.empty:
        return []
    common_seed_rows["sampler"] = pd.Categorical(common_seed_rows["sampler"], categories=SAMPLER_ORDER, ordered=True)
    common_seed_rows = common_seed_rows.sort_values("sampler")

    fig, axes = plt.subplots(1, len(common_seed_rows), figsize=(DOUBLE_COL[0], 2.35), sharex=True, sharey=True)
    if len(common_seed_rows) == 1:
        axes = np.array([axes])

    err_values: list[np.ndarray] = []
    loaded: list[tuple[pd.Series, np.ndarray, np.ndarray]] = []
    for _, row in common_seed_rows.iterrows():
        x_np, _, _, err_np = load_model_and_solution(row, device_hint)
        loaded.append((row, x_np, err_np))
        err_values.append(err_np)

    err_max = float(np.max(np.abs(np.concatenate(err_values))))
    err_norm = mcolors.TwoSlopeNorm(vmin=-err_max, vcenter=0.0, vmax=err_max)
    err_im = None
    for idx, (ax, (row, x_np, err_np)) in enumerate(zip(axes, loaded)):
        sampler = str(row["sampler"])
        rel_l2 = float(row["relative_l2"])
        err_im = ax.imshow(
            make_strip(err_np),
            extent=[float(x_np.min()), float(x_np.max()), 0.0, 1.0],
            aspect="auto",
            origin="lower",
            cmap="coolwarm",
            norm=err_norm,
            interpolation="nearest",
        )
        ax.set_title(f"{sampler_pretty(sampler)}\n$L_2={rel_l2:.3f}$", pad=4)
        ax.set_xlabel("$x$")
        ax.set_yticks([])
        ax.set_box_aspect(1.0)
    add_panel_labels(list(axes))
    if err_im is not None:
        top = axes[0].get_position()
        bottom = axes[-1].get_position()
        cax = fig.add_axes([0.86, bottom.y0, 0.014, top.y1 - bottom.y0])
        fig.colorbar(err_im, cax=cax, label="Prediction - truth")
    fig.subplots_adjust(left=0.07, right=0.80, bottom=0.16, top=0.84, wspace=0.14)
    return save_figure(fig, output_dir, "helmholtz_failure_case_comparison", dpi)


def main() -> None:
    args = parse_args()
    apply_publication_style()

    root_summary = Path(args.summary_csv)
    runs_dir = Path(args.runs_dir)
    output_dir = ensure_dir(Path(args.output_dir))

    summary_df = pd.read_csv(root_summary)
    if summary_df.empty:
        raise ValueError(f"Summary table is empty: {root_summary}")
    summary_df["sampler"] = pd.Categorical(summary_df["sampler"], categories=SAMPLER_ORDER, ordered=True)

    runs_df = discover_runs(runs_dir)

    created_paths: list[Path] = []
    for pde_name in summary_df["pde"].dropna().unique():
        pde_runs = runs_df[runs_df["pde"] == pde_name].copy()
        if pde_runs.empty:
            continue
        created_paths.extend(plot_convergence_for_pde(pde_name, pde_runs, output_dir, args.dpi))
        created_paths.extend(plot_error_bars_for_pde(pde_name, summary_df, output_dir, args.dpi))
        created_paths.extend(plot_wall_clock_for_pde(pde_name, summary_df, output_dir, args.dpi))
        created_paths.extend(plot_solution_error_for_pde(pde_name, pde_runs, output_dir, args.device, args.dpi))

    helmholtz_runs = runs_df[runs_df["pde"] == "helmholtz_1d"].copy()
    if not helmholtz_runs.empty:
        created_paths.extend(plot_helmholtz_failure_case(helmholtz_runs, output_dir, args.device, args.dpi))

    print(f"[redraw] output_dir={output_dir}")
    print(f"[redraw] figures_created={len(created_paths)}")
    for path in created_paths:
        print(f"[redraw] {path}")


if __name__ == "__main__":
    main()
