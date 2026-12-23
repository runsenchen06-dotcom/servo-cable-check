"""servo-cable-check: deterministic Mitsubishi HG servo cable checks."""

from .core import Result, check_cable_model, check_selection

__version__ = "0.1.0"
__all__ = ["Result", "check_cable_model", "check_selection", "__version__"]
