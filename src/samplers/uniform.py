"""Uniform samplers for interior and boundary points."""
from __future__ import annotations

import torch


def normalize_domain(domain) -> list[tuple[float, float]]:
    if len(domain) == 2 and not isinstance(domain[0], (list, tuple)):
        return [(float(domain[0]), float(domain[1]))]
    return [(float(bounds[0]), float(bounds[1])) for bounds in domain]


def sample_interior(
    n_points: int,
    domain,
    device: str,
) -> torch.Tensor:
    bounds = normalize_domain(domain)
    dims = len(bounds)
    coords = []
    for low, high in bounds:
        coords.append(low + (high - low) * torch.rand((n_points, 1), device=device))
    if dims == 1:
        return coords[0]
    return torch.cat(coords, dim=1)


def sample_boundary(
    n_points: int,
    domain,
    device: str,
) -> torch.Tensor:
    bounds = normalize_domain(domain)
    if len(bounds) == 1:
        x_min, x_max = bounds[0]
        n_left = n_points // 2
        n_right = n_points - n_left
        left = torch.full((n_left, 1), x_min, device=device)
        right = torch.full((n_right, 1), x_max, device=device)
        return torch.cat([left, right], dim=0)

    if len(bounds) != 2:
        raise ValueError(f"sample_boundary only supports 1D or 2D rectangular domains, got {bounds}")

    (x_min, x_max), (y_min, y_max) = bounds
    counts = [n_points // 4] * 4
    for idx in range(n_points % 4):
        counts[idx] += 1

    n_left, n_right, n_bottom, n_top = counts
    left = torch.cat(
        [
            torch.full((n_left, 1), x_min, device=device),
            y_min + (y_max - y_min) * torch.rand((n_left, 1), device=device),
        ],
        dim=1,
    )
    right = torch.cat(
        [
            torch.full((n_right, 1), x_max, device=device),
            y_min + (y_max - y_min) * torch.rand((n_right, 1), device=device),
        ],
        dim=1,
    )
    bottom = torch.cat(
        [
            x_min + (x_max - x_min) * torch.rand((n_bottom, 1), device=device),
            torch.full((n_bottom, 1), y_min, device=device),
        ],
        dim=1,
    )
    top = torch.cat(
        [
            x_min + (x_max - x_min) * torch.rand((n_top, 1), device=device),
            torch.full((n_top, 1), y_max, device=device),
        ],
        dim=1,
    )
    boundary = torch.cat([left, right, bottom, top], dim=0)
    perm = torch.randperm(boundary.shape[0], device=device)
    return boundary[perm]
