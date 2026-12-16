"""Architecture packs and core packs: everything PASTEL knows about a CPU.

PASTEL itself is CPU-neutral. What it needs to know about the CPU a device
uses comes from two kinds of pack, each found through an entry point:

- An **architecture pack** (group ``soc_pastel.architectures``, named e.g.
  ``riscv``) is what every core of an instruction set shares: the firmware
  toolchain and its flags, the architecture's parts of the linker script,
  what a fault's cause, PC and value mean, register names, and how the
  conformance suite exercises the CPU.
- A **core pack** (group ``soc_pastel.cores``, named ``"<arch>/<core>"``,
  e.g. ``riscv/veer_el2``) is one core of that architecture: its start-up
  code (the firmware port), extra defines, and its debugger quirks.

A device names both in its :class:`~soc_pastel.core.device.CpuSpec`.
Porting PASTEL to a new core of a supported architecture needs only a core
pack; a new instruction set needs an architecture pack as well. PASTEL ships
``riscv`` and ``riscv/veer_el2``, registered like anyone else's. See
:doc:`/guides/cpu-packs`.

Both are registered as **instances**: subclass :class:`Architecture` or
:class:`Core`, set the attributes, override the methods that need it, and
register an instance.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from .errors import ConfigurationError

if TYPE_CHECKING:
    from .device import CpuSpec, Device, Variant


@dataclass(frozen=True)
class LinkerParts:
    """An architecture's parts of the firmware linker script.

    PASTEL generates the rest: the memory regions from the device
    descriptor, the sections every port relies on and their symbols
    (``__bss_start``/``__bss_end``, ``__stack_bottom``/``__stack_top``,
    ``__rtt_start``/``__rtt_end``).

    Attributes:
        output_arch: The ``OUTPUT_ARCH`` name, e.g. ``"riscv"``.
        rodata: Extra input sections for ``.rodata`` (e.g. small read-only data).
        data: Extra input sections for ``.data``.
        bss: Extra input sections for ``.bss``.
        symbols: Lines added after ``.data``, e.g. a global-pointer definition.
        discard: Input sections to discard.
        stack_align: Alignment of the stack, in bytes.
    """

    output_arch: str
    rodata: tuple[str, ...] = ()
    data: tuple[str, ...] = ()
    bss: tuple[str, ...] = ()
    symbols: tuple[str, ...] = ()
    discard: tuple[str, ...] = ()
    stack_align: int = 16


class Architecture:
    """An architecture pack: what PASTEL needs to know about an instruction set.

    Subclass it, set the class attributes and override the methods, then
    register an instance under ``soc_pastel.architectures``.
    """

    #: The name devices use (``CpuSpec.arch``) and the entry-point name.
    name: ClassVar[str]
    #: Register and address width. PASTEL supports 32 only, for now.
    word_bits: ClassVar[int] = 32
    #: Byte order. PASTEL supports little-endian only, for now.
    little_endian: ClassVar[bool] = True
    #: Environment variable that overrides the toolchain prefix.
    toolchain_env: ClassVar[str]
    #: GNU toolchain prefix used when the environment variable isn't set.
    default_prefix: ClassVar[str]
    #: The linker script's architecture parts.
    linker: ClassVar[LinkerParts]
    #: Directory with ``pastel_arch.h`` (see :meth:`include_dir`), or None.
    include_dir: ClassVar[Path | None] = None
    #: Other names for registers, as the debugger knows them (e.g. ``a0`` -> ``x10``).
    register_aliases: ClassVar[Mapping[str, str]] = {}
    #: A general-purpose register the conformance suite writes and reads back.
    conformance_register: ClassVar[str]
    #: The fault cause the firmware reports for an illegal instruction.
    illegal_instruction_cause: ClassVar[int]

    def validate(self, cpu: CpuSpec) -> None:
        """Raise :class:`ConfigurationError` if ``cpu`` lacks what this architecture needs."""

    def compile_flags(self, cpu: CpuSpec) -> list[str]:
        """Compiler flags selecting the CPU, e.g. ``-march``/``-mabi``."""
        return []

    def describe_fault(self, cause: int, pc: int, tval: int) -> str:
        """The firmware's fault report, in the architecture's own terms."""
        return f"cause={cause:#x} pc={pc:#010x} value={tval:#x}"

    def reset_pc(self, cpu: CpuSpec) -> int:
        """Where the PC is once a reset has halted the CPU, before it runs anything."""
        return cpu.reset_vector

    def __repr__(self) -> str:
        return f"<architecture {self.name}>"


class Core:
    """A core pack: one core of an architecture, and PASTEL's firmware port to it.

    Subclass it, set the class attributes and override the methods, then
    register an instance under ``soc_pastel.cores`` as ``"<arch>/<name>"``.
    """

    #: The architecture it belongs to (``Architecture.name``).
    arch: ClassVar[str]
    #: The name devices use (``CpuSpec.core``).
    name: ClassVar[str]
    #: The firmware port: start-up code and ``port.c`` (``*.c``, ``*.S``), see
    #: ``pastel/port.h``.
    source_dir: ClassVar[Path]
    #: Headers the port's sources include, or None.
    include_dir: ClassVar[Path | None] = None
    #: Bytes of zeros after the code, for instruction fetch that reads ahead
    #: of the PC past the end of ``.text``.
    text_tail: ClassVar[int] = 0
    #: Directory of OpenOCD CPU fragments (``<name>.cfg``) for this core, or None.
    openocd_fragments: ClassVar[Path | None] = None

    def defines(self, cpu: CpuSpec, device: Device, variant: Variant) -> dict[str, str]:
        """Extra ``#define`` lines for the firmware's ``memory_map.h``."""
        return {}

    def __repr__(self) -> str:
        return f"<core {self.arch}/{self.name}>"


def check_supported(arch: Architecture) -> None:
    """Raise :class:`ConfigurationError` for an architecture PASTEL can't handle yet."""
    if arch.word_bits != 32 or not arch.little_endian:
        raise ConfigurationError(
            f"architecture {arch.name!r} is {arch.word_bits}-bit "
            f"{'little' if arch.little_endian else 'big'}-endian; PASTEL supports "
            "32-bit little-endian CPUs only, for now"
        )
