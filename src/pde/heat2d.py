"""2D steady heat-conduction plate with a localized hotspot and mixed boundaries.

Engineering interpretation:
    A square plate contains a localized heat source and is subject to
    mixed boundary conditions. Left/right edges use Dirichlet temperature
    constraints, while top/bottom edges use Neumann heat-flux constraints.

PDE form:
    -Delta u(x, y) = q(x, y), (x, y) in [0, 1]^2
"""
from __future__ import annotations

import torch


class Heat2DPlate:
    spatial_dim = 2

    def __init__(
        self,
        domain: tuple[tuple[float, float], tuple[float, float]] = ((0.0, 1.0), (0.0, 1.0)),
        hotspot_center: tuple[float, float] = (0.25, 0.75),
        hotspot_beta: float = 24.0,
        hotspot_amplitude: float = 1.0,
        linear_x: float = 0.15,
        linear_y: float = 0.05,
        boundary_eval_points_per_side: int = 64,
        device: str = "cpu",
    ) -> None:
        self.x_min = float(domain[0][0])
        self.x_max = float(domain[0][1])
        self.y_min = float(domain[1][0])
        self.y_max = float(domain[1][1])
        self.cx = float(hotspot_center[0])
        self.cy = float(hotspot_center[1])
        self.beta = float(hotspot_beta)
        self.amp = float(hotspot_amplitude)
        self.linear_x = float(linear_x)
        self.linear_y = float(linear_y)
        self.boundary_eval_points_per_side = int(boundary_eval_points_per_side)
        self.device = device

    def _split_xy(self, xy: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        return xy[:, 0:1], xy[:, 1:2]

    def _gaussian(self, xy: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x, y = self._split_xy(xy)
        r2 = (x - self.cx) ** 2 + (y - self.cy) ** 2
        g = self.amp * torch.exp(-self.beta * r2)
        return g, r2

    def exact_solution(self, xy: torch.Tensor) -> torch.Tensor:
        g, _ = self._gaussian(xy)
        x, y = self._split_xy(xy)
        return g + self.linear_x * x + self.linear_y * y

    def exact_dudy(self, xy: torch.Tensor) -> torch.Tensor:
        g, _ = self._gaussian(xy)
        _, y = self._split_xy(xy)
        return (-2.0 * self.beta * (y - self.cy)) * g + self.linear_y

    def source(self, xy: torch.Tensor) -> torch.Tensor:
        g, r2 = self._gaussian(xy)
        return (4.0 * self.beta - 4.0 * (self.beta ** 2) * r2) * g

    def boundary_values(self, xy: torch.Tensor) -> torch.Tensor:
        return self.exact_solution(xy)

    def residual(self, model: torch.nn.Module, xy: torch.Tensor) -> torch.Tensor:
        if not xy.requires_grad:
            xy = xy.clone().detach().requires_grad_(True)

        u = model(xy)
        grads = torch.autograd.grad(
            u,
            xy,
            grad_outputs=torch.ones_like(u),
            create_graph=True,
            retain_graph=True,
        )[0]
        u_x = grads[:, 0:1]
        u_y = grads[:, 1:2]
        u_xx = torch.autograd.grad(
            u_x,
            xy,
            grad_outputs=torch.ones_like(u_x),
            create_graph=True,
            retain_graph=True,
        )[0][:, 0:1]
        u_yy = torch.autograd.grad(
            u_y,
            xy,
            grad_outputs=torch.ones_like(u_y),
            create_graph=True,
            retain_graph=True,
        )[0][:, 1:2]
        return -(u_xx + u_yy) - self.source(xy)

    def make_eval_grid(self, n_points: int) -> torch.Tensor:
        xs = torch.linspace(self.x_min, self.x_max, n_points, device=self.device)
        ys = torch.linspace(self.y_min, self.y_max, n_points, device=self.device)
        yy, xx = torch.meshgrid(ys, xs, indexing="ij")
        return torch.stack([xx.reshape(-1), yy.reshape(-1)], dim=1)

    def make_boundary_grid(self, n_points_per_side: int | None = None) -> torch.Tensor:
        n_side = int(n_points_per_side or self.boundary_eval_points_per_side)
        xs = torch.linspace(self.x_min, self.x_max, n_side, device=self.device)
        ys = torch.linspace(self.y_min, self.y_max, n_side, device=self.device)

        left = torch.stack([torch.full_like(ys, self.x_min), ys], dim=1)
        right = torch.stack([torch.full_like(ys, self.x_max), ys], dim=1)
        bottom = torch.stack([xs, torch.full_like(xs, self.y_min)], dim=1)
        top = torch.stack([xs, torch.full_like(xs, self.y_max)], dim=1)
        return torch.cat([left, right, bottom, top], dim=0)

    def _boundary_masks(self, xy: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x, y = self._split_xy(xy)
        tol = 1e-6
        dirichlet_mask = (
            torch.isclose(x, torch.full_like(x, self.x_min), atol=tol)
            | torch.isclose(x, torch.full_like(x, self.x_max), atol=tol)
        ).squeeze(-1)
        neumann_mask = (
            torch.isclose(y, torch.full_like(y, self.y_min), atol=tol)
            | torch.isclose(y, torch.full_like(y, self.y_max), atol=tol)
        ).squeeze(-1)
        return dirichlet_mask, neumann_mask

    def _boundary_point_errors(self, model: torch.nn.Module, xy: torch.Tensor, use_abs: bool) -> torch.Tensor:
        if not xy.requires_grad:
            xy = xy.clone().detach().requires_grad_(True)

        pred = model(xy)
        grads = torch.autograd.grad(
            pred,
            xy,
            grad_outputs=torch.ones_like(pred),
            create_graph=not use_abs,
            retain_graph=True,
        )[0]
        dudy = grads[:, 1:2]

        dirichlet_mask, neumann_mask = self._boundary_masks(xy)
        errors: list[torch.Tensor] = []

        if dirichlet_mask.any():
            diff = pred[dirichlet_mask] - self.exact_solution(xy[dirichlet_mask])
            errors.append(torch.abs(diff) if use_abs else diff ** 2)

        if neumann_mask.any():
            diff = dudy[neumann_mask] - self.exact_dudy(xy[neumann_mask])
            errors.append(torch.abs(diff) if use_abs else diff ** 2)

        if not errors:
            return torch.zeros((1, 1), device=xy.device)
        return torch.cat(errors, dim=0)

    def boundary_loss(self, model: torch.nn.Module, xy: torch.Tensor) -> torch.Tensor:
        return torch.mean(self._boundary_point_errors(model, xy, use_abs=False))

    def evaluate_boundary_error(self, model: torch.nn.Module, n_points_per_side: int | None = None) -> float:
        xy = self.make_boundary_grid(n_points_per_side)
        errors = self._boundary_point_errors(model, xy, use_abs=True)
        return float(torch.mean(errors).item())
