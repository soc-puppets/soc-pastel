"""The VeeR EL2 core pack (``riscv/veer_el2``).

- **Firmware port** (``port/``): the start-up code programs MRAC (VeeR's
  memory attributes, from the regions' ``side_effects`` flags), since PASTEL
  bypasses any boot ROM; clears ``.bss``, the stack and the RTT buffers with
  word stores, as VeeR's ECC memories need; and routes traps to
  ``pastel_fault``.
- **Fetch-ahead padding:** EL2's instruction fetch reads up to 32 bytes past
  the PC, so the linker script ends ``.text`` with 64 bytes of zeros: near
  the end of the code it would otherwise read ICCM never written, whose ECC
  check bits are X in a 4-state simulator.
- **OpenOCD** (``openocd/veer.cfg``, the binding's ``"cpu": "veer"``):
  memory access through the system bus, then abstract commands; a fence
  through VeeR's ``dmst`` CSR before running freshly loaded code.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from soc_pastel.core.cpu import Core

if TYPE_CHECKING:
    from soc_pastel.core.device import CpuSpec, Device, Variant

_HERE = Path(__file__).parent


class VeerEl2(Core):
    """VeeR EL2 (and VeeR cores with the same MRAC and debug module)."""

    arch = "riscv"
    name = "veer_el2"
    source_dir = _HERE / "port"
    text_tail = 64
    openocd_fragments = _HERE / "openocd"

    def defines(self, cpu: CpuSpec, device: Device, variant: Variant) -> dict[str, str]:
        """``PASTEL_VEER_MRAC``: two bits per 256 MiB region; bit 1 marks side effects."""
        mrac = 0
        for r in variant.regions:
            if r.side_effects:
                for region in range(r.base >> 28, ((r.end - 1) >> 28) + 1):
                    mrac |= 0b10 << (2 * region)
        return {"PASTEL_VEER_MRAC": f"0x{mrac:08x}"}


#: The registered instance.
VEER_EL2 = VeerEl2()
