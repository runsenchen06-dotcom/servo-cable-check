"""servo-cable-check: deterministic Mitsubishi HG servo selection and cable checks."""

from .core import MOTORS, Result, check_cable_model, check_selection, select_motor

__version__ = "0.2.0"
__all__ = ["MOTORS", "Result", "check_cable_model", "check_selection",
           "select_motor", "__version__"]
