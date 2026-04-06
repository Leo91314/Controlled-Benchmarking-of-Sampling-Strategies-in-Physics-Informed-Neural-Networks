"""Loss terms for PINN training (minimal Poisson smoke scope)."""
from __future__ import annotations

import torch
import torch.nn.functional as F


def pinn_loss_terms(
    model: torch.nn.Module,
    pde,
    x_interior: torch.Tensor,
    x_boundary: torch.Tensor,
    lambda_boundary: float,
) -> dict[str, torch.Tensor]:
    residual = pde.residual(model, x_interior)
    residual_loss = torch.mean(residual ** 2)

    if hasattr(pde, "boundary_loss"):
        boundary_loss = pde.boundary_loss(model, x_boundary)
    else:
        u_boundary = model(x_boundary)
        u_boundary_target = pde.boundary_values(x_boundary)
        boundary_loss = F.mse_loss(u_boundary, u_boundary_target)

    total_loss = residual_loss + lambda_boundary * boundary_loss
    return {
        "total_loss": total_loss,
        "residual_loss": residual_loss,
        "boundary_loss": boundary_loss,
    }
