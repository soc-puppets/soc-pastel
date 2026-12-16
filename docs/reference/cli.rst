Command line and configuration
==============================

pytest options
--------------

.. list-table::
   :header-rows: 1

   * - Option
     - Meaning
   * - ``--device=<name>``
     - Device to test. Optional when exactly one device pack is installed.
   * - ``--platform=<name>``
     - Platform to run on.
   * - ``--variant=<name>``
     - Device variant; normally chosen from the platform.
   * - ``--code-location=<name>``
     - Where firmware runs; defaults to the variant's first code location.
   * - ``--waves``
     - Dump waveforms from the start of each test, on platforms that can
       (see :ref:`waves`).
   * - ``--pastel-quiet``
     - Don't turn on pytest's live logging, which shows PASTEL's progress
       as tests run. PASTEL never overrides live-logging settings you've
       made yourself.
   * - ``--pastel-no-timeout``
     - Don't time tests out (see :ref:`timeouts`), for debugging interactively.
   * - ``--sim-plusargs=<args>``
     - Extra plusargs for every simulation run, as one shell-quoted string,
       e.g. ``"+my_debug=1"``.
   * - ``--sim-launcher=<template>``
     - Run the simulator through a command: a prefix (``srun -p sim``) or a
       template with ``{cmd}`` (``ssh simbox {cmd}``). See
       :doc:`../guides/remote-simulation`.
   * - ``--sim-launcher-class=<name>``
     - Run the simulator with a :class:`~soc_pastel.sim.launch.SimLauncher`
       plugin: a ``soc_pastel.launchers`` entry-point name or ``module:Class``.
   * - ``--sim-host-address=<addr>``
     - Address a remote simulator dials to reach the test machine (default:
       its fully qualified host name). Only used with a launcher.
   * - ``--sim-connect-timeout=<seconds>``
     - How long to wait for the simulator to connect (default 120, or 3600
       with a launcher).

The ``--sim-*`` options apply to every simulation platform. Each platform
also adds options of its own.

Verilator platform (``--platform=verilator``):

.. list-table::
   :header-rows: 1

   * - Option
     - Meaning
   * - ``--verilator-workdir=<dir>``
     - Where Verilator models are built (default ``.pastel/verilator``).
   * - ``--verilator=<exe>``
     - The Verilator executable.
   * - ``--verilator-args=<args>``
     - Extra Verilator arguments, as one shell-quoted string, e.g.
       ``"-CFLAGS -fcoroutines -LDFLAGS -Wl,-rpath,/opt/gcc/lib64"``. They
       are part of the model's identity, so changing them builds a new
       model.
   * - ``--verilator-init=random|zero``
     - What everything the design doesn't initialise or reset starts as:
       ``random`` (the default) or ``zero`` (see :doc:`../guides/simulators`).
   * - ``--verilator-seed=<n>``
     - Seed for random initial values; each run picks and logs one if not given.

Xcelium (``--platform=xcelium``), VCS (``--platform=vcs``, experimental) and
Questa (``--platform=questa``, experimental) have the same options, with their
own names; see :doc:`../guides/simulators`.

.. list-table::
   :header-rows: 1

   * - Option
     - Meaning
   * - ``--xcelium-workdir``, ``--vcs-workdir``, ``--questa-workdir``
     - Where models are built (default ``.pastel/<platform>``).
   * - ``--xrun``, ``--vcs``, ``--vsim``
     - The simulator's executable. Questa's ``vlib``, ``vlog`` and ``vopt``
       come from beside ``vsim``.
   * - ``--xcelium-args``, ``--vcs-args``, ``--questa-args``
     - Extra build arguments (elaboration, ``vcs``, ``vlog``), as one
       shell-quoted string. Part of the model's identity.
   * - ``--xcelium-build-prefix=<cmd>``
     - Run Xcelium's elaboration under a command, e.g. ``srun -c 8``.

FPGA platform (``--platform=fpga``) and debug probes:

.. list-table::
   :header-rows: 1

   * - Option
     - Meaning
   * - ``--fpga-program=<cmd>``
     - A shell command that programs the FPGA, run once before the first test.
   * - ``--jlink-serial=<sn>``
     - The USB J-Link to use, by serial number (``jlink`` driver).
   * - ``--jlink-ip=<addr>``
     - A J-Link over IP, or a SEGGER tunnel
       (``tunnel:<name or serial>[:<password>[:<server>[:<port>]]]``).
   * - ``--jlink-backend=<name>``
     - How the ``jlink`` driver talks to the probe: ``commander`` (J-Link
       Commander) or ``pylink`` (SEGGER's library). Overrides the binding's
       ``backend``.

Markers
-------

``@pytest.mark.requires(*capabilities)``
   Skip the test unless the harness offers every capability: interface
   instance names, or ``backdoor``, ``sim_time``, ``waves``.
``@pytest.mark.pastel_timeout(chip_ms=, grace_s=, stall_s=)``
   This test's time limit (see :ref:`timeouts`); ``chip_ms=None`` for none.

Settings
--------

In ``[tool.pytest.ini_options]``, or for one run with ``-o name=value``:

.. list-table::
   :header-rows: 1

   * - Setting
     - Meaning
   * - ``pastel_timeout_chip_ms``
     - Each test's time limit, in ms of chip time (default 100; ``none`` for no limit)
   * - ``pastel_timeout_grace_s``
     - Wall-clock seconds allowed after the chip time runs out (default 10)
   * - ``pastel_timeout_stall_s``
     - Wall-clock seconds simulation time may stand still before the simulator
       counts as stuck (default 600; ``none`` never to check)

Fixtures
--------

``harness``
   A :py:class:`~soc_pastel.core.harness.PlatformHarness`, per test. The
   platform starts when the test first uses the target, not before, so a test
   that fails or skips first (a firmware compile error, say) starts no
   simulator.
``firmware``
   Builds and runs firmware on that harness; sources are relative to the test
   file.
``pastel_device``
   The :py:class:`~soc_pastel.core.device.Device` under test (session scope).

The ``pastel`` command
----------------------

.. list-table::
   :header-rows: 1

   * - Command
     - Does
   * - ``pastel list``
     - List installed devices and platforms
   * - ``pastel describe <device> [--variant V]``
     - Print a device's memory map, code locations and bindings
   * - ``pastel hdl-files [--json]``
     - PASTEL's own HDL, DPI C++ and include directories, which it adds to every
       model: for compiling a testbench with PASTEL's agents outside PASTEL.
       One ``+incdir+<dir>`` or file per line, or JSON (``hdl``, ``cpp``,
       ``incdirs``)
   * - ``pastel fw-path``
     - The firmware runtime directory

Environment variables
---------------------

.. list-table::
   :header-rows: 1

   * - Variable
     - Meaning
   * - ``PASTEL_RISCV_PREFIX``
     - RISC-V toolchain prefix (default ``riscv64-unknown-elf-``)
   * - ``PASTEL_OPENOCD``
     - OpenOCD executable (default ``openocd``)
   * - ``PASTEL_JLINKEXE``
     - J-Link Commander, for the ``jlink`` driver (default ``JLinkExe``)
   * - ``PASTEL_JLINK_LIBRARY``
     - SEGGER's J-Link library, for the ``jlink`` driver's ``pylink`` backend
       (default: wherever pylink finds it)
   * - ``PASTEL_VEERWOLF_WORKSPACE``
     - Existing FuseSoC workspace for the VeeRwolf pack

Simulator plusargs
------------------

Set by PASTEL; listed for running a model by hand. They are read with
``$value$plusargs``, so they work the same on any simulator.

.. list-table::
   :header-rows: 1

   * - Plusarg
     - Meaning
   * - ``+pastel_host=<host>:<port>:<token>``
     - Where to connect: a host name, IPv4 address or bracketed IPv6 address
       (``[fd00::1]``). Without it the model runs standalone.
   * - ``+pastel_sidecars=<file>``
     - Helper processes for the simulator to start, such as OpenOCD (see
       :ref:`pastel-pipe`). Written by PASTEL to the run directory.
   * - ``+pastel_jtag_port=<n>``
     - Serve JTAG on TCP port ``n`` on loopback (``0``: any free port,
       reported in HELLO as ``jtag_port``), for driving a model by hand with
       your own OpenOCD. By default JTAG is served on a Unix socket, whose
       path is exported to sidecars as ``PASTEL_JTAG_SOCKET``.
   * - ``+pastel_clk_period_ps=<n>``
     - Clock period of ``pastel_clock`` (default 20000, i.e. 50 MHz)
   * - ``+pastel_waves=<file>``
     - Dump a waveform of the whole testbench to ``<file>``, in the
       simulator's own format. Needs a model compiled with
       ``+define+PASTEL_WAVES`` and the simulator's tracing option. With
       Verilator, that is the image whose name ends in ``-waves``, which
       writes FST.

Entry-point groups
------------------

.. list-table::
   :header-rows: 1

   * - Group
     - Name
     - Value
   * - ``soc_pastel.devices``
     - device name
     - a ``Device`` instance
   * - ``soc_pastel.architectures``
     - architecture name
     - an :class:`~soc_pastel.core.cpu.Architecture` instance
   * - ``soc_pastel.cores``
     - ``<arch>/<core>``
     - a :class:`~soc_pastel.core.cpu.Core` instance
   * - ``soc_pastel.platforms``
     - platform name
     - a ``Platform`` subclass
   * - ``soc_pastel.interfaces``
     - ``<type>/<impl>``
     - an ``Interface`` subclass
   * - ``soc_pastel.launchers``
     - launcher name
     - a :class:`~soc_pastel.sim.launch.SimLauncher` subclass

Variant parameters
------------------

The core never interprets ``Variant.params``; platforms document the keys they
read.

``sim_sources``
   ``"module:function"`` returning
   :py:class:`~soc_pastel.sim.sources.SimSources`. Read by simulation platforms.
``fw_build``
   ``"module:function"`` taking the variant and returning
   :py:class:`~soc_pastel.fw.build.FirmwareOptions`: include directories and
   defines added to every firmware build. Read by the firmware builder.
