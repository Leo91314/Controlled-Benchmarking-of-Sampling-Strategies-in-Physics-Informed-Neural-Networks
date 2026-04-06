"""Minimal MLP for PINN smoke tests."""
from __future__ import annotations

import torch.nn as nn


def build_activation(name: str) -> nn.Module:
    name = name.lower()
    if name == "tanh":
        return nn.Tanh()
    if name == "relu":
        return nn.ReLU()
    if name == "gelu":
        return nn.GELU()
    raise ValueError(f"Unsupported activation: {name}")


class MLP(nn.Module):
    def __init__(
        self,
        input_dim: int,
        output_dim: int,
        width: int,
        depth: int,
        activation: str = "tanh",
    ) -> None:
        super().__init__()
        if depth < 1:
            raise ValueError("depth must be >= 1")

        layers: list[nn.Module] = []
        layers.append(nn.Linear(input_dim, width))
        layers.append(build_activation(activation))

        for _ in range(depth - 1):
            layers.append(nn.Linear(width, width))
            layers.append(build_activation(activation))

        layers.append(nn.Linear(width, output_dim))
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)
