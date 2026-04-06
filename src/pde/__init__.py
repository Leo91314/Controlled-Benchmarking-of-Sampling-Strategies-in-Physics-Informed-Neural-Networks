"""PDE definitions for PINN experiments."""

from .burgers import Burgers1DSteady
from .heat2d import Heat2DPlate
from .helmholtz import Helmholtz1D
from .poisson import Poisson1D

__all__ = ["Poisson1D", "Burgers1DSteady", "Helmholtz1D", "Heat2DPlate"]
