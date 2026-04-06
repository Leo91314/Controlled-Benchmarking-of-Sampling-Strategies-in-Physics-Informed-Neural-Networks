"""PINN wrapper around the base MLP."""
from __future__ import annotations

import torch.nn as nn

from .mlp import MLP


class PINN(nn.Module):
    def __init__(self, input_dim: int, output_dim: int, width: int, depth: int, activation: str) -> None:
        super().__init__()
        self.backbone = MLP(
            input_dim=input_dim,
            output_dim=output_dim,
            width=width,
            depth=depth,
            activation=activation,
        )

    def forward(self, x):
        return self.backbone(x)
