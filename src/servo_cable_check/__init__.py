"""servo-cable-check: deterministic Mitsubishi HG servo selection and cable checks."""

from .core import (MOTORS, Result, check_cable_model, check_selection,
                   select_motor, select_sscnet_fiber)

__version__ = "0.4.0"
__all__ = ["MOTORS", "Result", "check_cable_model", "check_selection",
           "select_motor", "select_sscnet_fiber", "__version__"]
