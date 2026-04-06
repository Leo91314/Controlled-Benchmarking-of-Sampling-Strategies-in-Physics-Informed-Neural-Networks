"""Plotting entry for PINN experiments (1D baselines + 2D heat plate extension)."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import torch

from src.models.pinn import PINN
from src.pde import Burgers1DSteady, Heat2DPlate, Helmholtz1D, Poisson1D
from src.utils import ensure_dir, load_config, load_yaml, resolve_device


SUPPORTED_PDE = {"poisson_1d", "helmholtz_1d", "burgers_1d_steady", "heat2d_plate"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot PINN artifacts")
    parser.add_argument("--config", type=str, default="configs/poisson.yaml")
    parser.add_argument("--run_dir", type=str, default="experiments/runs/poisson_uniform_smoke")
    parser.add_argument("--checkpoint", type=str, default=None)
    parser.add_argument("--device", type=str, default=None)
    return parser.parse_args()


def build_pde(pde_cfg: dict, device: str):
    pde_name = str(pde_cfg.get("name", "poisson_1d"))

    if pde_name == "poisson_1d":
        domain = tuple(pde_cfg.get("domain", [0.0, 1.0]))
        return pde_name, domain, Poisson1D(domain=domain, device=device)

    if pde_name == "helmholtz_1d":
        domain = tuple(pde_cfg.get("domain", [0.0, 1.0]))
        k = float(pde_cfg.get("wave_number", 3.0))
        return pde_name, domain, Helmholtz1D(domain=domain, wave_number=k, device=device)

    if pde_name == "burgers_1d_steady":
        domain = tuple(pde_cfg.get("domain", [-1.0, 1.0]))
        nu = float(pde_cfg.get("nu", 0.01))
        return pde_name, domain, Burgers1DSteady(domain=domain, nu=nu, device=device)

    if pde_name == "heat2d_plate":
        domain_cfg = pde_cfg.get("domain", [[0.0, 1.0], [0.0, 1.0]])
        domain = (
            (float(domain_cfg[0][0]), float(domain_cfg[0][1])),
            (float(domain_cfg[1][0]), float(domain_cfg[1][1])),
        )
        hotspot_center_cfg = pde_cfg.get("hotspot_center", [0.25, 0.75])
        return pde_name, domain, Heat2DPlate(
            domain=domain,
            hotspot_center=(float(hotspot_center_cfg[0]), float(hotspot_center_cfg[1])),
            hotspot_beta=float(pde_cfg.get("hotspot_beta", 24.0)),
            hotspot_amplitude=float(pde_cfg.get("hotspot_amplitude", 1.0)),
            linear_x=float(pde_cfg.get("linear_x", 0.15)),
            linear_y=float(pde_cfg.get("linear_y", 0.05)),
            boundary_eval_points_per_side=int(pde_cfg.get("boundary_eval_points_per_side", 64)),
            device=device,
        )

    raise ValueError(f"Unsupported pde.name={pde_name}; supported={sorted(SUPPORTED_PDE)}")


def main() -> None:
    args = parse_args()
    run_dir = Path(args.run_dir)
    cfg_snapshot_path = run_dir / "config_snapshot.yaml"
    if cfg_snapshot_path.exists():
        cfg = load_yaml(cfg_snapshot_path)
    else:
        cfg = load_config(args.config)

    device = resolve_device(args.device or cfg.get("runtime", {}).get("device") or cfg.get("run", {}).get("device", "cpu"))

    figures_dir = ensure_dir(run_dir / "figures")

    train_log_path = run_dir / "train_log.csv"
    if not train_log_path.exists():
        raise FileNotFoundError(f"missing train_log.csv: {train_log_path}")

    df = pd.read_csv(train_log_path)

    pde_name, _, pde = build_pde(cfg.get("pde", {}), device)

    fig_loss = figures_dir / "loss_curve.png"
    plt.figure(figsize=(7, 4))
    plt.plot(df["epoch"], df["total_loss"], label="total")
    plt.plot(df["epoch"], df["residual_loss"], label="residual")
    plt.plot(df["epoch"], df["boundary_loss"], label="boundary")
    plt.yscale("log")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.title(f"{pde_name} PINN Training Loss")
    plt.legend()
    plt.tight_layout()
    plt.savefig(fig_loss, dpi=180)
    plt.close()

    model_cfg = cfg.get("model", {})
    model = PINN(
        input_dim=int(model_cfg.get("input_dim", 1)),
        output_dim=int(model_cfg.get("output_dim", 1)),
        width=int(model_cfg.get("width", 64)),
        depth=int(model_cfg.get("depth", 3)),
        activation=str(model_cfg.get("activation", "tanh")),
    ).to(device)

    checkpoint_name = cfg.get("artifacts", {}).get("checkpoint", "model.pt")
    checkpoint_path = Path(args.checkpoint) if args.checkpoint else (run_dir / checkpoint_name)
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"checkpoint not found: {checkpoint_path}")

    ckpt = torch.load(checkpoint_path, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    n_eval_points = int(cfg.get("eval", {}).get("n_eval_points", 400))
    x_eval = pde.make_eval_grid(n_eval_points)
    with torch.no_grad():
        pred = model(x_eval)
        exact = pde.exact_solution(x_eval)

    fig_solution = figures_dir / "solution_error.png"
    if getattr(pde, "spatial_dim", 1) == 1:
        x_np = x_eval.squeeze(-1).detach().cpu().numpy()
        pred_np = pred.squeeze(-1).detach().cpu().numpy()
        exact_np = exact.squeeze(-1).detach().cpu().numpy()
        err_np = abs(pred_np - exact_np)

        plt.figure(figsize=(7, 4))
        plt.plot(x_np, exact_np, label="exact", linewidth=2)
        plt.plot(x_np, pred_np, "--", label="pinn")
        plt.plot(x_np, err_np, label="abs error")
        plt.xlabel("x")
        plt.ylabel("value")
        plt.title(f"{pde_name} Solution and Error")
        plt.legend()
        plt.tight_layout()
        plt.savefig(fig_solution, dpi=180)
        plt.close()
    else:
        n_side = int(cfg.get("eval", {}).get("n_eval_points", 81))
        shape = (n_side, n_side)
        pred_np = pred.reshape(*shape).detach().cpu().numpy()
        exact_np = exact.reshape(*shape).detach().cpu().numpy()
        err_np = abs(pred_np - exact_np)

        fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
        panels = [
            ("Prediction", pred_np),
            ("Ground truth", exact_np),
            ("Absolute error", err_np),
        ]
        for ax, (title, panel) in zip(axes, panels):
            image = ax.imshow(panel, origin="lower", extent=[pde.x_min, pde.x_max, pde.y_min, pde.y_max], cmap="viridis")
            ax.set_title(title)
            ax.set_xlabel("x")
            ax.set_ylabel("y")
            fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
        fig.suptitle(f"{pde_name} field comparison")
        fig.tight_layout()
        fig.savefig(fig_solution, dpi=180)
        plt.close(fig)

    sampling_snapshot = run_dir / "sampling_snapshot.pt"
    if sampling_snapshot.exists():
        data = torch.load(sampling_snapshot, map_location="cpu", weights_only=True)
        x_interior = data.get("x_interior")
        x_boundary = data.get("x_boundary")
        fig_sampling = figures_dir / "sampling_points.png"
        if x_interior is not None and x_boundary is not None:
            if x_interior.ndim == 2 and x_interior.shape[1] == 1:
                plt.figure(figsize=(7, 2.8))
                plt.scatter(x_interior[:, 0].numpy(), [0.0] * x_interior.shape[0], s=12, alpha=0.6, label="interior")
                plt.scatter(x_boundary[:, 0].numpy(), [0.05] * x_boundary.shape[0], s=18, alpha=0.8, label="boundary")
                plt.yticks([])
                plt.xlabel("x")
                plt.title(f"{pde_name} sampling snapshot")
                plt.legend()
                plt.tight_layout()
                plt.savefig(fig_sampling, dpi=180)
                plt.close()
            elif x_interior.ndim == 2 and x_interior.shape[1] == 2:
                plt.figure(figsize=(5.4, 4.6))
                plt.scatter(x_interior[:, 0].numpy(), x_interior[:, 1].numpy(), s=10, alpha=0.5, label="interior")
                plt.scatter(x_boundary[:, 0].numpy(), x_boundary[:, 1].numpy(), s=16, alpha=0.8, label="boundary")
                plt.xlabel("x")
                plt.ylabel("y")
                plt.title(f"{pde_name} sampling snapshot")
                plt.legend()
                plt.tight_layout()
                plt.savefig(fig_sampling, dpi=180)
                plt.close()

    print(f"[plot] figure saved: {fig_loss}")
    print(f"[plot] figure saved: {fig_solution}")


if __name__ == "__main__":
    main()
