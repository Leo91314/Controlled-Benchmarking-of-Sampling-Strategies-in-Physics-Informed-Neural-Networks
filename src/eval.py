"""Evaluation entry for PINN experiments (1D baselines + 2D heat plate extension)."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import torch

from src.models.pinn import PINN
from src.pde import Burgers1DSteady, Heat2DPlate, Helmholtz1D, Poisson1D
from src.utils import load_config, load_yaml, resolve_device, save_json


SUPPORTED_PDE = {"poisson_1d", "helmholtz_1d", "burgers_1d_steady", "heat2d_plate"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate PINN for 1D PDEs")
    parser.add_argument("--config", type=str, default="configs/poisson.yaml")
    parser.add_argument("--run_dir", type=str, default="experiments/runs/poisson_uniform_smoke")
    parser.add_argument("--checkpoint", type=str, default=None)
    parser.add_argument("--device", type=str, default=None)
    return parser.parse_args()


def read_last_train_row(train_log_csv: Path) -> dict[str, float]:
    with open(train_log_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if not rows:
        raise ValueError(f"train_log.csv has no rows: {train_log_csv}")
    last = rows[-1]
    return {
        "epoch": int(last["epoch"]),
        "wall_clock_sec": float(last["wall_clock_sec"]),
        "train_relative_l2": float(last["relative_l2"]),
    }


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

    pde_cfg = cfg.get("pde", {})
    pde_name, domain, pde = build_pde(pde_cfg, device)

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
        target = pde.exact_solution(x_eval)
        relative_l2_error = (torch.linalg.norm(pred - target) / torch.linalg.norm(target)).item()

    if hasattr(pde, "evaluate_boundary_error"):
        boundary_error = pde.evaluate_boundary_error(
            model,
            n_points_per_side=int(cfg.get("eval", {}).get("boundary_eval_points_per_side", 64)),
        )
    else:
        x_boundary = torch.tensor([[domain[0]], [domain[1]]], device=device)
        boundary_error = torch.mean(torch.abs(model(x_boundary) - pde.boundary_values(x_boundary))).item()

    x_eval_grad = x_eval.clone().detach().requires_grad_(True)
    residual = pde.residual(model, x_eval_grad)
    residual_mse = torch.mean(residual ** 2).item()

    train_info = read_last_train_row(run_dir / "train_log.csv")

    metrics = {
        "pde": pde_name,
        "sampler": str(cfg.get("sampler", {}).get("name", "uniform")),
        "run_dir": str(run_dir),
        "device": device,
        "epoch": train_info["epoch"],
        "wall_clock_sec": train_info["wall_clock_sec"],
        "relative_l2_error": relative_l2_error,
        "boundary_error": boundary_error,
        "residual_mse": residual_mse,
        "train_relative_l2_last": train_info["train_relative_l2"],
    }

    metrics_path = run_dir / "metrics.json"
    save_json(metrics_path, metrics)
    print(f"[eval] metrics saved: {metrics_path}")
    print(metrics)


if __name__ == "__main__":
    main()
