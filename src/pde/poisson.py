"""1D Poisson problem with known analytical solution.

Problem:
    u''(x) + pi^2 sin(pi x) = 0, x in [0, 1]
    u(0) = u(1) = 0
Analytical solution:
    u(x) = sin(pi x)
"""
from __future__ import annotations

import math

import torch


class Poisson1D:
    def __init__(self, domain: tuple[float, float] = (0.0, 1.0), device: str = "cpu") -> None:
        self.x_min = float(domain[0])
        self.x_max = float(domain[1])
        self.device = device

    def exact_solution(self, x: torch.Tensor) -> torch.Tensor:
        return torch.sin(math.pi * x)

    def forcing(self, x: torch.Tensor) -> torch.Tensor:
        return (math.pi ** 2) * torch.sin(math.pi * x)

    def boundary_values(self, x: torch.Tensor) -> torch.Tensor:
        return self.exact_solution(x)

    def residual(self, model: torch.nn.Module, x: torch.Tensor) -> torch.Tensor:
        if not x.requires_grad:
            x = x.clone().detach().requires_grad_(True)

        u = model(x)
        du_dx = torch.autograd.grad(
            u,
            x,
            grad_outputs=torch.ones_like(u),
            create_graph=True,
            retain_graph=True,
        )[0]
        d2u_dx2 = torch.autograd.grad(
            du_dx,
            x,
            grad_outputs=torch.ones_like(du_dx),
            create_graph=True,
            retain_graph=True,
        )[0]
        return d2u_dx2 + self.forcing(x)

    def make_eval_grid(self, n_points: int) -> torch.Tensor:
        x = torch.linspace(self.x_min, self.x_max, n_points, device=self.device)
        return x.unsqueeze(-1)
