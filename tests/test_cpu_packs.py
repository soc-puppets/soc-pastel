"""Architecture and core packs: discovery, checks, the shipped RISC-V packs, and packs from
outside PASTEL."""

import shutil
import sys
import textwrap

import pytest

from soc_pastel.architectures.riscv import RISCV
from soc_pastel.core import (
    Access,
    CodeLocation,
    ConfigurationError,
    CpuSpec,
    Device,
    InterfaceBinding,
    MemoryRegion,
    Variant,
    registry,
)
from soc_pastel.cores.veer_el2 import VEER_EL2
from soc_pastel.fw.build import Toolchain, build_firmware, memory_map_header
from soc_pastel.interfaces.on_chip_debug.openocd import fragment_path

ISA = {"isa": "rv32imc_zicsr_zifencei", "abi": "ilp32"}
RAM = MemoryRegion(name="ram", base=0, size=0x1_0000, access=Access.RWX)
VARIANT = Variant(
    name="v", regions=(RAM,), code_locations=(CodeLocation(name="ram", text="ram", data="ram"),)
)


def device(arch="riscv", core="veer_el2", params=ISA):
    cpu = CpuSpec(arch=arch, core=core, reset_vector=0, params=params)
    return Device(
        name="d",
        cpu=cpu,
        variants={"v": VARIANT},
        default_variant="v",
        interfaces={
            "on_chip_debug": InterfaceBinding(type="on_chip_debug", impls={"sim": {"impl": "x"}})
        },
    )


@pytest.fixture
def clear_cache():
    registry.architecture.cache_clear()
    registry.core.cache_clear()
    yield
    registry.architecture.cache_clear()
    registry.core.cache_clear()


def test_shipped_packs_are_found(clear_cache):
    assert registry.architecture("riscv") is RISCV
    assert registry.core("riscv", "veer_el2") is VEER_EL2
    assert registry.cpu_for(device()) == (RISCV, VEER_EL2)


@pytest.mark.parametrize(
    "dev, message",
    [
        (device(arch="nope"), "no architecture 'nope' .*riscv"),
        (device(core="nope"), "no core 'riscv/nope' .*riscv/veer_el2"),
        (device(params={"abi": "ilp32"}), "riscv CPU needs isa in its params"),
        (device(params={}), "needs isa and abi"),
    ],
)
def test_a_cpu_spec_is_checked(clear_cache, dev, message):
    with pytest.raises(ConfigurationError, match=message):
        registry.cpu_for(dev)


def test_riscv_pack():
    assert RISCV.compile_flags(device().cpu) == [
        "-march=rv32imc_zicsr_zifencei",
        "-mabi=ilp32",
    ]
    assert RISCV.describe_fault(2, 0x8000_0010, 0) == (
        "mcause=0x2 (illegal instruction) mepc=0x80000010 mtval=0x0"
    )
    assert RISCV.describe_fault(0x8000_0007, 0x10, 0).startswith("mcause=0x80000007 mepc")
    aliases = RISCV.register_aliases
    assert aliases["zero"] == "x0" and aliases["a0"] == "x10" and aliases["t6"] == "x31"
    assert aliases["fp"] == aliases["s0"] == "x8" and len(aliases) == 33
    assert (RISCV.include_dir / "pastel_arch.h").is_file()


def test_veer_el2_pack():
    assert (VEER_EL2.source_dir / "crt0.S").is_file()
    assert fragment_path("cpu", "veer", [VEER_EL2.openocd_fragments]).name == "veer.cfg"
    assert VEER_EL2.text_tail == 64


# -- Packs from outside PASTEL ------------------------------------------------------------

TOY = '''
from pathlib import Path
from soc_pastel.core.cpu import Architecture, Core, LinkerParts

HERE = Path(__file__).parent


class ToyCore(Core):
    """A RISC-V core PASTEL doesn't ship: its own start-up code and OpenOCD settings."""
    arch = "riscv"
    name = "toycore"
    source_dir = HERE / "toy_port"
    openocd_fragments = HERE / "toy_openocd"

    def defines(self, cpu, device, variant):
        return {"TOY_REGIONS": str(len(variant.regions))}


class ToyArch(Architecture):
    name = "toyarch"
    toolchain_env = "TOY_PREFIX"
    default_prefix = "toy-elf-"
    linker = LinkerParts(output_arch="toy")
    conformance_register = "r0"
    illegal_instruction_cause = 1


class WideArch(ToyArch):
    name = "widearch"
    word_bits = 64


class Misnamed(Core):
    arch = "toyarch"
    name = "other"
    source_dir = HERE


TOYCORE, TOYARCH, WIDEARCH, MISNAMED = ToyCore(), ToyArch(), WideArch(), Misnamed()
'''

CRT0 = """
  .section .text.init, "ax"
  .globl _start
_start:
  la    t0, trap
  csrw  mtvec, t0
  .option push
  .option norelax
  la    gp, __global_pointer$
  .option pop
  la    a0, __bss_start
  la    a1, __bss_end
1:bgeu  a0, a1, 2f
  sw    zero, 0(a0)
  addi  a0, a0, 4
  j     1b
2:la    sp, __stack_top
  call  pastel_port_early_init
  call  pastel_main
3:j     3b
  .align 4
trap:
  csrr  a0, mcause
  csrr  a1, mepc
  csrr  a2, mtval
  j     pastel_fault
"""

ENTRY_POINTS = """
[soc_pastel.architectures]
toyarch = toy_cpu:TOYARCH
widearch = toy_cpu:WIDEARCH
misnamed = toy_cpu:TOYARCH

[soc_pastel.cores]
riscv/toycore = toy_cpu:TOYCORE
toyarch/mismatch = toy_cpu:MISNAMED
"""


@pytest.fixture
def toy_packs(tmp_path, monkeypatch, clear_cache):
    """An installed package, outside PASTEL, registering a core pack and architecture packs."""
    site = tmp_path / "site"
    (site / "toy_port").mkdir(parents=True)
    (site / "toy_port" / "crt0.S").write_text(CRT0)
    (site / "toy_port" / "port.c").write_text(
        '#include "pastel/port.h"\n'
        "#if TOY_REGIONS != 1\n#error no defines from the core pack\n#endif\n"
        "void pastel_port_early_init(void) {}\nvoid pastel_port_init(void) {}\n"
    )
    (site / "toy_openocd").mkdir()
    (site / "toy_openocd" / "toy.cfg").write_text("# toy core\n")
    (site / "toy_cpu.py").write_text(TOY)
    info = site / "toy_cpu-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: toy-cpu\nVersion: 1.0\n")
    (info / "entry_points.txt").write_text(textwrap.dedent(ENTRY_POINTS))
    monkeypatch.syspath_prepend(str(site))
    monkeypatch.delitem(sys.modules, "toy_cpu", raising=False)  # another test's
    yield site
    sys.modules.pop("toy_cpu", None)


def test_a_core_pack_from_another_package(toy_packs):
    core = registry.core("riscv", "toycore")
    assert type(core).__name__ == "ToyCore"
    dev = device(core="toycore")
    assert registry.cpu_for(dev) == (RISCV, core)
    assert "#define TOY_REGIONS 1" in memory_map_header(dev, VARIANT)
    assert "PASTEL_VEER_MRAC" not in memory_map_header(dev, VARIANT)
    assert fragment_path("cpu", "toy", [core.openocd_fragments]).read_text() == "# toy core\n"
    with pytest.raises(ConfigurationError, match="no OpenOCD cpu fragment 'veer' .*toy"):
        fragment_path("cpu", "veer", [core.openocd_fragments])


def _have_riscv_gcc():
    try:
        return shutil.which(Toolchain(arch=RISCV).tool("gcc")) is not None
    except ConfigurationError:
        return False


@pytest.mark.skipif(not _have_riscv_gcc(), reason="RISC-V toolchain not installed")
def test_firmware_builds_for_a_core_pack_from_another_package(toy_packs, tmp_path):
    src = tmp_path / "t.c"
    src.write_text('#include "pastel/pastel.h"\nint test_main(void) { return 0; }\n')
    elf = build_firmware(
        device(core="toycore"), VARIANT, VARIANT.code_location("ram"), [src], tmp_path / "out"
    )
    log = (elf.parent / "build.log").read_text()
    assert str(toy_packs / "toy_port" / "crt0.S") in log
    assert "veer_el2" not in log


def test_an_architecture_pack_from_another_package(toy_packs):
    arch = registry.architecture("toyarch")
    assert arch.default_prefix == "toy-elf-" and arch.linker.output_arch == "toy"
    with pytest.raises(ConfigurationError, match="toy-elf-gcc not found; set TOY_PREFIX"):
        Toolchain(arch=arch).tool("gcc")
    with pytest.raises(ConfigurationError, match="64-bit little-endian; PASTEL supports 32-bit"):
        registry.architecture("widearch")
    with pytest.raises(ConfigurationError, match="'misnamed' is named 'toyarch'"):
        registry.architecture("misnamed")
    with pytest.raises(ConfigurationError, match="toyarch/mismatch is toyarch/other"):
        registry.core("toyarch", "mismatch")
