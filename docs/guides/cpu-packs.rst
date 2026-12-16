CPU packs
=========

PASTEL itself doesn't depend on any one CPU. What it needs to know about the
CPU a device uses comes from two kinds of **CPU pack**, which are found the same
way device packs are, through entry points:

**Architecture pack** (e.g. ``riscv``)
   What every core of an instruction set shares: the firmware toolchain and its
   flags, the architecture's parts of the linker script, what a fault's cause,
   PC and value mean, other names for registers, and what the conformance suite
   needs to exercise the CPU.

**Core pack** (e.g. ``riscv/veer_el2``)
   One core of that architecture: its start-up code (the *firmware port*),
   defines derived from the device descriptor, padding for instruction fetch
   that reads ahead, and its OpenOCD settings.

A device names one of each in its :py:class:`~soc_pastel.core.device.CpuSpec`,
and adds what is particular to the chip, such as the RISC-V extensions its core
was built with:

.. code-block:: python

   CpuSpec(arch="riscv", core="veer_el2", reset_vector=0x8000_0000,
           params={"isa": "rv32imc_zicsr_zifencei", "abi": "ilp32"})

PASTEL ships the ``riscv`` architecture and the ``riscv/veer_el2`` core,
registered like anyone else's. So:

- **Another configuration of a supported core** (VeeR EL2 with other
  extensions, say) needs no pack: change ``params``.
- **Another core of a supported architecture** (a different RISC-V core) needs
  a core pack: usually start-up code and an OpenOCD fragment, in a few files.
  It can live in its own package or in the device pack itself.
- **Another architecture** needs an architecture pack, and a core pack for at
  least one of its cores.

PASTEL supports 32-bit little-endian CPUs only, for now. An architecture pack
that says otherwise is rejected when it loads.

Writing a core pack
-------------------

A core pack is an instance of a :py:class:`~soc_pastel.core.cpu.Core`
subclass. Here is one for a hypothetical RISC-V core, in a device pack:

.. code-block:: python

   from pathlib import Path
   from soc_pastel.core.cpu import Core

   _HERE = Path(__file__).parent


   class MyCore(Core):
       arch = "riscv"
       name = "mycore"
       source_dir = _HERE / "port"  # crt0.S and port.c
       openocd_fragments = _HERE / "openocd"  # mycore.cfg
       # text_tail = 64  # if instruction fetch reads ahead past the code

       def defines(self, cpu, device, variant):
           # Extra lines for memory_map.h, from the descriptor; often none.
           return {}


   MYCORE = MyCore()

and its entry point, in ``pyproject.toml``:

.. code-block:: toml

   [project.entry-points."soc_pastel.cores"]
   "riscv/mycore" = "my_pack.cpu:MYCORE"

The device then uses ``CpuSpec(arch="riscv", core="mycore", ...)``. Make sure
the directories ship in the package (as package data).

The firmware port
~~~~~~~~~~~~~~~~~

``source_dir`` holds the port's sources (``*.c`` and ``*.S``), compiled into
every firmware build. ``pastel/port.h`` is the contract. PASTEL's loader writes
the loaded sections and starts the CPU at ``_start``, bypassing any boot ROM, so
the start-up code must:

1. put ``_start`` in section ``.text.init``;
2. do any core set-up needed before memory is used (VeeR EL2 programs MRAC);
3. send traps to a handler that calls ``pastel_fault(cause, pc, value)``;
4. clear ``__bss_start``–``__bss_end``, ``__stack_bottom``–``__stack_top``
   and ``__rtt_start``–``__rtt_end`` with whole-word stores (memory with ECC
   must be written a word at a time first);
5. set the stack pointer to ``__stack_top``, and anything else the ABI needs
   (RISC-V's ``gp`` from ``__global_pointer$``);
6. call ``pastel_port_early_init()``, then ``pastel_main()``.

``port.c`` provides ``pastel_port_early_init()`` and ``pastel_port_init()``,
which may be empty. VeeR EL2's port, in ``soc_pastel/cores/veer_el2/port/``, is
a starting point for a RISC-V core.

The OpenOCD fragment
~~~~~~~~~~~~~~~~~~~~

The ``cpu`` key of an ``openocd`` binding names a fragment, which PASTEL looks
for in the device's core pack's ``openocd_fragments`` directory: ``"cpu":
"mycore"`` reads ``mycore.cfg``. It configures ``$_TARGETNAME``, which the
binding's ``chain`` creates, for the core's debug module. It may be empty.

Writing an architecture pack
----------------------------

An architecture pack is an instance of an
:py:class:`~soc_pastel.core.cpu.Architecture` subclass, registered in
``soc_pastel.architectures``. It gives:

- ``toolchain_env`` and ``default_prefix``: the GNU toolchain, e.g.
  ``PASTEL_RISCV_PREFIX`` and ``riscv64-unknown-elf-``;
- ``compile_flags(cpu)``: the compiler flags that select the CPU, from
  ``cpu.params``, and ``validate(cpu)`` to check the params are there;
- ``linker``: a :py:class:`~soc_pastel.core.cpu.LinkerParts` with the
  ``OUTPUT_ARCH``, extra input sections, symbols and sections to discard;
- ``include_dir`` with ``pastel_arch.h``, which defines
  ``PASTEL_ARCH_ILLEGAL_INSTRUCTION()`` for the conformance suite;
- ``describe_fault(cause, pc, value)``: the fault message, in the
  architecture's own terms;
- ``register_aliases``: other names for registers, for debug probes that know
  only some (J-Link knows RISC-V's ``x10``, not ``a0``);
- for the conformance suite: ``conformance_register``, a general-purpose
  register it may write; ``illegal_instruction_cause``; and ``reset_pc(cpu)``,
  where a reset leaves the PC.

``soc_pastel/architectures/riscv/`` is the example to follow.
