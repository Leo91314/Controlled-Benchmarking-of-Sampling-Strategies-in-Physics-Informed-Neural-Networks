"""Hybrid residual-and-boundary-aware interior sampler."""
from __future__ import annotations

import torch

from src.samplers.residual import sample_interior_residual
from src.samplers.uniform import normalize_domain


def sample_interior_hybrid_rb(
    pde,
    model: torch.nn.Module,
    n_points: int,
    domain: tuple[float, float],
    device: str,
    n_candidates_factor: float = 6.0,
    residual_temperature: float = 1.0,
    mix_uniform: float = 0.1,
    boundary_fraction: float = 0.3,
    band_width_fraction: float = 0.1,
) -> torch.Tensor:
    if n_points <= 0:
        return torch.empty((0, 1), device=device)

    bounds = normalize_domain(domain)

    boundary_fraction = float(max(0.0, min(0.9, boundary_fraction)))
    n_boundary_band = int(round(n_points * boundary_fraction))
    n_residual = n_points - n_boundary_band

    if n_residual > 0:
        x_residual = sample_interior_residual(
            pde=pde,
            model=model,
            n_points=n_residual,
            domain=domain,
            device=device,
            n_candidates_factor=n_candidates_factor,
            residual_temperature=residual_temperature,
            mix_uniform=mix_uniform,
        )
    else:
        x_residual = torch.empty((0, 1), device=device)

    if n_boundary_band > 0:
        if len(bounds) == 1:
            x_min, x_max = bounds[0]
            width = max((x_max - x_min) * band_width_fraction, 1e-6)
            n_left = n_boundary_band // 2
            n_right = n_boundary_band - n_left

            x_left = x_min + width * torch.rand((n_left, 1), device=device)
            x_right = x_max - width * torch.rand((n_right, 1), device=device)
            x_band = torch.cat([x_left, x_right], dim=0)
        elif len(bounds) == 2:
            (x_min, x_max), (y_min, y_max) = bounds
            width_x = max((x_max - x_min) * band_width_fraction, 1e-6)
            width_y = max((y_max - y_min) * band_width_fraction, 1e-6)
            counts = [n_boundary_band // 4] * 4
            for idx in range(n_boundary_band % 4):
                counts[idx] += 1
            n_left, n_right, n_bottom, n_top = counts

            left = torch.cat(
                [
                    x_min + width_x * torch.rand((n_left, 1), device=device),
                    y_min + (y_max - y_min) * torch.rand((n_left, 1), device=device),
                ],
                dim=1,
            )
            right = torch.cat(
                [
                    x_max - width_x * torch.rand((n_right, 1), device=device),
                    y_min + (y_max - y_min) * torch.rand((n_right, 1), device=device),
                ],
                dim=1,
            )
            bottom = torch.cat(
                [
                    x_min + (x_max - x_min) * torch.rand((n_bottom, 1), device=device),
                    y_min + width_y * torch.rand((n_bottom, 1), device=device),
                ],
                dim=1,
            )
            top = torch.cat(
                [
                    x_min + (x_max - x_min) * torch.rand((n_top, 1), device=device),
                    y_max - width_y * torch.rand((n_top, 1), device=device),
                ],
                dim=1,
            )
            x_band = torch.cat([left, right, bottom, top], dim=0)
        else:
            raise ValueError(f"Unsupported domain for hybrid_rb: {bounds}")
    else:
        dims = len(bounds)
        x_band = torch.empty((0, dims), device=device)

    x_all = torch.cat([x_residual, x_band], dim=0)
    perm = torch.randperm(x_all.shape[0], device=device)
    return x_all[perm]
