"""PASTEL device pack for the VeeRwolf reference SoC."""

from pathlib import Path

from .device import VEERWOLF

#: This pack's HDL: the PASTEL testbench for VeeRwolf.
HDL_ROOT: Path = Path(__file__).parent / "hw"

__all__ = ["HDL_ROOT", "VEERWOLF"]
