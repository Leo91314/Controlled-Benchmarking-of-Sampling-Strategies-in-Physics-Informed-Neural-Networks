"""Training entry for PINN experiments (1D baselines + 2D heat plate extension)."""
from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import torch

from src.losses.pinn_losses import pinn_loss_terms
from src.models.pinn import PINN
from src.pde import Burgers1DSteady, Heat2DPlate, Helmholtz1D, Poisson1D
from src.samplers.hybrid_rb import sample_interior_hybrid_rb
from src.samplers.residual import sample_interior_residual
from src.samplers.uniform import sample_boundary, sample_interior
from src.utils import ensure_dir, load_config, resolve_device, save_yaml, set_seed


SUPPORTED_SAMPLERS = {"uniform", "residual", "hybrid_rb"}
SUPPORTED_PDE = {"poisson_1d", "helmholtz_1d", "burgers_1d_steady", "heat2d_plate"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train PINN for 1D PDEs")
    parser.add_argument("--config", type=str, default="configs/poisson.yaml")
    parser.add_argument("--run_name", type=str, default=None)
    parser.add_argument("--run_dir", type=str, default=None)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--device", type=str, default=None)
    parser.add_argument("--lr", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    return parser.parse_args()


def relative_l2(pred: torch.Tensor, target: torch.Tensor) -> float:
    num = torch.linalg.norm(pred - target)
    den = torch.linalg.norm(target)
    return (num / den).item()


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


def sample_interior_by_name(
    sampler_name: str,
    pde,
    model: torch.nn.Module,
    n_points: int,
    domain: tuple[float, float],
    device: str,
    sampler_cfg: dict,
) -> torch.Tensor:
    if sampler_name == "uniform":
        return sample_interior(n_points, domain, device)

    if sampler_name == "residual":
        return sample_interior_residual(
            pde=pde,
            model=model,
            n_points=n_points,
            domain=domain,
            device=device,
            n_candidates_factor=float(sampler_cfg.get("n_candidates_factor", 6.0)),
            residual_temperature=float(sampler_cfg.get("residual_temperature", 1.0)),
            mix_uniform=float(sampler_cfg.get("mix_uniform", 0.1)),
        )

    if sampler_name == "hybrid_rb":
        return sample_interior_hybrid_rb(
            pde=pde,
            model=model,
            n_points=n_points,
            domain=domain,
            device=device,
            n_candidates_factor=float(sampler_cfg.get("n_candidates_factor", 6.0)),
            residual_temperature=float(sampler_cfg.get("residual_temperature", 1.0)),
            mix_uniform=float(sampler_cfg.get("mix_uniform", 0.1)),
            boundary_fraction=float(sampler_cfg.get("boundary_fraction", 0.3)),
            band_width_fraction=float(sampler_cfg.get("band_width_fraction", 0.1)),
        )

    raise ValueError(f"Unsupported sampler: {sampler_name}")


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)

    run_cfg = cfg.setdefault("run", {})
    train_cfg = cfg.setdefault("train", {})
    pde_cfg = cfg.setdefault("pde", {})
    model_cfg = cfg.setdefault("model", {})
    sampler_cfg = cfg.setdefault("sampler", {})

    sampler_name = str(sampler_cfg.get("name", "uniform"))
    if sampler_name not in SUPPORTED_SAMPLERS:
        raise ValueError(f"sampler.name must be one of {sorted(SUPPORTED_SAMPLERS)}")

    seed = int(args.seed if args.seed is not None else run_cfg.get("seed", 42))
    set_seed(seed)

    device = resolve_device(args.device or run_cfg.get("device", "cpu"))
    pde_name, domain, pde = build_pde(pde_cfg, device)

    run_name_default = f"{pde_name.replace('_1d', '')}_{sampler_name}_smoke"
    run_name = args.run_name or run_cfg.get("run_name", run_name_default)
    base_dir = Path(run_cfg.get("base_dir", "experiments/runs"))
    run_dir = Path(args.run_dir) if args.run_dir else (base_dir / run_name)

    ensure_dir(run_dir)
    ensure_dir(run_dir / "figures")

    model = PINN(
        input_dim=int(model_cfg.get("input_dim", 1)),
        output_dim=int(model_cfg.get("output_dim", 1)),
        width=int(model_cfg.get("width", 64)),
        depth=int(model_cfg.get("depth", 3)),
        activation=str(model_cfg.get("activation", "tanh")),
    ).to(device)

    learning_rate = float(args.lr if args.lr is not None else train_cfg.get("learning_rate", 1e-3))
    epochs = int(args.epochs if args.epochs is not None else train_cfg.get("epochs", 500))
    n_interior = int(train_cfg.get("n_interior", 128))
    n_boundary = int(train_cfg.get("n_boundary", 32))
    lambda_boundary = float(train_cfg.get("lambda_boundary", 10.0))
    log_every = int(train_cfg.get("log_every", 50))
    n_eval_points = int(cfg.get("eval", {}).get("n_eval_points", 400))

    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)

    cfg["runtime"] = {
        "seed": seed,
        "device": device,
        "resolved_run_dir": str(run_dir),
    }
    save_yaml(run_dir / "config_snapshot.yaml", cfg)

    checkpoint_name = cfg.get("artifacts", {}).get("checkpoint", "model.pt")
    checkpoint_path = run_dir / checkpoint_name
    log_csv_path = run_dir / "train_log.csv"

    rows: list[dict[str, float]] = []
    t0 = time.time()

    for epoch in range(1, epochs + 1):
        model.train()

        x_interior = sample_interior_by_name(
            sampler_name=sampler_name,
            pde=pde,
            model=model,
            n_points=n_interior,
            domain=domain,
            device=device,
            sampler_cfg=sampler_cfg,
        ).requires_grad_(True)
        x_boundary = sample_boundary(n_boundary, domain, device)

        losses = pinn_loss_terms(
            model=model,
            pde=pde,
            x_interior=x_interior,
            x_boundary=x_boundary,
            lambda_boundary=lambda_boundary,
        )

        optimizer.zero_grad()
        losses["total_loss"].backward()
        optimizer.step()

        model.eval()
        with torch.no_grad():
            x_eval = pde.make_eval_grid(n_eval_points)
            pred = model(x_eval)
            target = pde.exact_solution(x_eval)
            rel_l2 = relative_l2(pred, target)

        elapsed = time.time() - t0
        row = {
            "epoch": epoch,
            "total_loss": float(losses["total_loss"].item()),
            "residual_loss": float(losses["residual_loss"].item()),
            "boundary_loss": float(losses["boundary_loss"].item()),
            "relative_l2": rel_l2,
            "wall_clock_sec": elapsed,
        }
        rows.append(row)

        if epoch == 1 or epoch % log_every == 0 or epoch == epochs:
            print(
                f"[train][{pde_name}][{sampler_name}] epoch={epoch:04d} total={row['total_loss']:.4e} "
                f"res={row['residual_loss']:.4e} bnd={row['boundary_loss']:.4e} rel_l2={row['relative_l2']:.4e}"
            )

    torch.save({"model_state_dict": model.state_dict()}, checkpoint_path)
    torch.save(
        {
            "x_interior": x_interior.detach().cpu(),
            "x_boundary": x_boundary.detach().cpu(),
        },
        run_dir / "sampling_snapshot.pt",
    )

    with open(log_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["epoch", "total_loss", "residual_loss", "boundary_loss", "relative_l2", "wall_clock_sec"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[train] pde={pde_name} sampler={sampler_name} checkpoint saved: {checkpoint_path}")
    print(f"[train] pde={pde_name} sampler={sampler_name} log csv saved: {log_csv_path}")


if __name__ == "__main__":
    main()
