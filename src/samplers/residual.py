"""Residual-guided interior sampler (minimal Poisson smoke scope)."""
from __future__ import annotations

import torch

from src.samplers.uniform import sample_interior


def sample_interior_residual(
    pde,
    model: torch.nn.Module,
    n_points: int,
    domain: tuple[float, float],
    device: str,
    n_candidates_factor: float = 6.0,
    residual_temperature: float = 1.0,
    mix_uniform: float = 0.1,
) -> torch.Tensor:
    if n_points <= 0:
        return torch.empty((0, 1), device=device)

    n_candidates = max(n_points, int(round(n_points * n_candidates_factor)))
    x_candidates = sample_interior(n_candidates, domain, device).requires_grad_(True)

    with torch.enable_grad():
        residual_abs = torch.abs(pde.residual(model, x_candidates)).detach().squeeze(-1)

    scores = residual_abs + 1e-12
    if residual_temperature != 1.0:
        scores = scores.pow(residual_temperature)

    probs = scores / torch.sum(scores)

    mix_uniform = float(max(0.0, min(1.0, mix_uniform)))
    n_uniform = int(round(n_points * mix_uniform))
    n_residual = n_points - n_uniform

    if n_residual > 0:
        idx = torch.multinomial(probs, n_residual, replacement=n_residual > n_candidates)
        x_residual = x_candidates.detach()[idx]
    else:
        x_residual = torch.empty((0, 1), device=device)

    if n_uniform > 0:
        x_uniform = sample_interior(n_uniform, domain, device)
        x_all = torch.cat([x_residual, x_uniform], dim=0)
    else:
        x_all = x_residual

    perm = torch.randperm(x_all.shape[0], device=device)
    return x_all[perm]
