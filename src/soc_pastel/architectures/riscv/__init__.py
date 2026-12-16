"""The RISC-V architecture pack (RV32, little-endian).

A device's ``CpuSpec`` gives ``params={"isa": ..., "abi": ...}``: the
``-march`` and ``-mabi`` strings for GCC, e.g. ``"rv32imc_zicsr_zifencei"``
and ``"ilp32"``.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from soc_pastel.core.cpu import Architecture, LinkerParts
from soc_pastel.core.errors import ConfigurationError

if TYPE_CHECKING:
    from soc_pastel.core.device import CpuSpec

#: ABI names of ``x0``-``x31``, in order, from the RISC-V psABI, "Integer
#: Register Convention" (https://github.com/riscv-non-isa/riscv-elf-psabi-doc).
ABI_NAMES: tuple[str, ...] = (
    "zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2",
    "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5",
    "a6", "a7", "s2", "s3", "s4", "s5", "s6", "s7",
    "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6",
)  # fmt: skip

#: Standard ``mcause`` exception codes (the privileged specification).
EXCEPTIONS = {
    0: "instruction address misaligned",
    1: "instruction access fault",
    2: "illegal instruction",
    3: "breakpoint",
    4: "load address misaligned",
    5: "load access fault",
    6: "store/AMO address misaligned",
    7: "store/AMO access fault",
    8: "environment call from U-mode",
    11: "environment call from M-mode",
    12: "instruction page fault",
    13: "load page fault",
    15: "store/AMO page fault",
}


class RiscV(Architecture):
    """RV32 with the GNU RISC-V toolchain."""

    name = "riscv"
    toolchain_env = "PASTEL_RISCV_PREFIX"
    default_prefix = "riscv64-unknown-elf-"
    linker = LinkerParts(
        output_arch="riscv",
        rodata=(".srodata", ".srodata.*"),
        data=(".sdata", ".sdata.*"),
        bss=(".sbss", ".sbss.*"),
        # The global pointer, for gp-relative access to small data.
        symbols=("__global_pointer$ = ADDR(.data) + 0x800;",),
        discard=(".riscv.attributes",),
        stack_align=16,  # the psABI's stack alignment
    )
    include_dir = Path(__file__).parent / "include"
    register_aliases = {
        **{name: f"x{i}" for i, name in enumerate(ABI_NAMES)},
        "fp": "x8",  # s0
    }
    conformance_register = "a0"
    illegal_instruction_cause = 2

    def validate(self, cpu: CpuSpec) -> None:  # noqa: D102
        missing = [key for key in ("isa", "abi") if not cpu.params.get(key)]
        if missing:
            raise ConfigurationError(
                f"a riscv CPU needs {' and '.join(missing)} in its params "
                '(e.g. params={"isa": "rv32imc_zicsr_zifencei", "abi": "ilp32"})'
            )

    def compile_flags(self, cpu: CpuSpec) -> list[str]:  # noqa: D102
        return [f"-march={cpu.params['isa']}", f"-mabi={cpu.params['abi']}"]

    def describe_fault(self, cause: int, pc: int, tval: int) -> str:  # noqa: D102
        what = EXCEPTIONS.get(cause)
        name = f" ({what})" if what and not cause & 0x8000_0000 else ""
        return f"mcause={cause:#x}{name} mepc={pc:#010x} mtval={tval:#x}"


#: The registered instance.
RISCV = RiscV()
