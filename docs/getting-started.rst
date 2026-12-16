Getting started
===============

Prerequisites
-------------

PASTEL itself is pure Python. Running tests in simulation needs:

.. list-table::
   :header-rows: 1

   * - Tool
     - Notes
   * - Python 3.10 or later
     - The VeeRwolf pack needs 3.10 to 3.13: the FuseSoC it uses doesn't
       start on 3.15 yet
   * - Verilator 5
     - Or Xcelium; see :doc:`guides/simulators`. CI tests Verilator 5.054;
       Ubuntu 24.04's 5.020 package also works. 5.044 or later is needed for
       ``--x-initial-edge`` (see the simulators guide)
   * - RISC-V GCC
     - ``riscv64-unknown-elf-`` prefix by default; set ``PASTEL_RISCV_PREFIX`` otherwise
   * - OpenOCD 0.12+
     - With the ``remote_bitbang`` driver (stock builds have it); set ``PASTEL_OPENOCD`` to choose a binary
   * - Git
     - For the VeeRwolf pack, which fetches VeeRwolf (and installs FuseSoC to do it)

The VeeRwolf device pack also needs Perl's ``Bit::Vector`` module, which the
VeeR EL2 configuration generator uses (``libbit-vector-perl`` on Debian/Ubuntu).

On Ubuntu 24.04:

.. code-block:: shell

   sudo apt-get install verilator gcc-riscv64-unknown-elf openocd libbit-vector-perl

Install and run the conformance suite
-------------------------------------

**Step 1: create and activate a virtual environment.** In the directory you'll
work in, e.g. your chip's test directory:

.. code-block:: shell

   python3 -m venv --upgrade-deps .venv
   source .venv/bin/activate

The virtual environment keeps PASTEL and its dependencies out of your system
Python. The first command creates it once, in ``.venv``; ``--upgrade-deps``
also upgrades the environment's ``pip`` to the latest release, because the one
bundled with an older Python can be too old. The second selects it for the
current shell, so run it again in every new terminal before using ``pytest``
or ``pastel``. (In csh or tcsh, source ``.venv/bin/activate.csh`` instead.)

.. note::

   The environment uses whichever Python created it. PASTEL needs 3.10 or
   later; to try it with the VeeRwolf pack (step 3), use 3.10 to 3.13. If
   ``python3 --version`` reports anything else, name a suitable interpreter
   explicitly, e.g. ``python3.12 -m venv --upgrade-deps .venv``. With too old a
   Python, step 2 finds no matching version of PASTEL; with 3.15, the VeeRwolf
   pack installs but step 4 fails when FuseSoC starts (see
   :doc:`guides/troubleshooting`).

**Step 2: install PASTEL** from `PyPI <https://pypi.org/project/soc-pastel/>`_:

.. code-block:: shell

   pip install soc-pastel

Add extras for what you'll use, e.g. ``pip install "soc-pastel[jlink]"`` for
SEGGER J-Link probes. ``pastel list`` should now show the platforms.

**Step 3: install a device pack.** Your chip's pack, from its repository
(see :doc:`guides/device-pack`):

.. code-block:: shell

   pip install -e path/to/my-chip-pastel

Or, to try PASTEL out first, the pack for the VeeRwolf reference SoC. It isn't
on PyPI; install it from PASTEL's repository, at the release you installed
(``pip show soc-pastel`` gives the version):

.. code-block:: shell

   pip install "soc-pastel-veerwolf @ git+https://github.com/soc-puppets/soc-pastel.git@v0.1.0#subdirectory=packages/veerwolf"

``pastel list`` should now show the device as well.

To work on PASTEL itself, clone the repository and install it in editable
mode instead; see ``CONTRIBUTING.md``.

**Step 4: run the conformance suite.**

.. code-block:: shell

   pytest --pyargs soc_pastel.conformance --device=veerwolf --platform=verilator

.. note::

   pytest normally takes file or directory paths. ``--pyargs`` tells it to
   treat the argument as the name of an installed Python package instead, and
   to find that package's directory itself. ``soc_pastel.conformance`` is the
   conformance suite shipped inside PASTEL: tests every device should pass on
   every platform it supports. So this command runs PASTEL's own tests against
   the device you name, from any directory, without you needing to know where
   PASTEL is installed. To run your own tests, pass their path as usual:
   ``pytest tests/ --device=... --platform=...``.

The first run fetches VeeRwolf (pinned to a tested commit) and its
dependencies, and builds the simulation model: allow a few minutes. Later runs
reuse both. Models and sources are kept under ``.pastel/`` in the current directory;
add it to ``.gitignore``.

Useful options:

.. list-table::
   :header-rows: 1

   * - Option
     - Meaning
   * - ``--device``
     - Device pack to use (``pastel list`` shows installed ones)
   * - ``--platform``
     - Platform to run on (``pastel list`` shows installed ones)
   * - ``--variant``
     - Device build; normally chosen from the platform
   * - ``--code-location``
     - Where firmware runs, e.g. ``ram`` or ``ccm`` for VeeRwolf
   * - ``-n N``
     - Run tests in parallel (with ``pytest-xdist``)

Each test's simulator and OpenOCD logs are in its pytest ``tmp_path``
(``/tmp/pytest-of-$USER/...``); see :doc:`guides/troubleshooting`.

Writing a test
--------------

A host-side test receives a harness:

.. code-block:: python

   def test_scratch_register(harness):
       harness.ocd.reset(halt=True)
       harness.ocd.memory.write32(0x1000, 0x1234)
       assert harness.memory().read32(0x1000) == 0x1234  # backdoor in simulation

A firmware test pairs a C file with a few lines of Python:

.. code-block:: c

   // fw/blink.c
   #include "pastel/pastel.h"

   int test_main(void) {
     pastel_printf("running from 0x%08x\n", (unsigned)(uintptr_t)&test_main);
     return 0;   // non-zero fails the test
   }

.. code-block:: python

   def test_blink(firmware):
       result = firmware.run("fw/blink.c")
       assert result.passed, result.output

Declare what a test needs and it is skipped where that isn't available:

.. code-block:: python

   @pytest.mark.requires("backdoor")
   def test_fast_fill(harness): ...

Inspecting a device
-------------------

.. code-block:: shell

   pastel list
   pastel describe veerwolf

Next steps
----------

-  :doc:`concepts` explains how the pieces fit together.
-  :doc:`guides/writing-tests` covers host and firmware tests in depth.
-  :doc:`guides/device-pack` brings up a new chip.
