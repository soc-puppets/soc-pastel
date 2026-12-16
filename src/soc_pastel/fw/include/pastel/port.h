// SPDX-License-Identifier: MIT
//
// What a core pack's firmware port provides, and what it may rely on.
//
// A port is the start-up code and port.c in a core pack's source_dir (see
// soc_pastel.core.cpu.Core). PASTEL's loader writes the loaded sections
// (.text, .rodata, .data) and starts the CPU at the ELF entry point, _start,
// bypassing any boot ROM. The start-up code must then:
//
//   1. Put _start in section .text.init (the linker script places it first).
//   2. Do any core set-up needed before memory is used (VeeR EL2: MRAC, from
//      the defines its core pack adds to memory_map.h).
//   3. Route traps to a handler that calls pastel_fault() with the cause, the
//      faulting PC and a value that goes with the cause, as early as possible.
//   4. Clear [__bss_start, __bss_end), [__stack_bottom, __stack_top) and
//      [__rtt_start, __rtt_end) with whole-word stores: memory with ECC must
//      be written a word at a time before anything stores less than a word.
//   5. Set the stack pointer to __stack_top (and anything else the ABI needs
//      first, e.g. RISC-V's gp from __global_pointer$).
//   6. Call pastel_port_early_init(), then pastel_main(), which never returns.
//
// pastel_main() starts RTT, calls pastel_port_init(), then test_main().

#ifndef PASTEL_PORT_H
#define PASTEL_PORT_H

#include <stdint.h>

// Core set-up in C, once memory is ready but before RTT is started.
void pastel_port_early_init(void);

// Remaining core set-up, once RTT is up (so output works): caches, say.
void pastel_port_init(void);

// Called from the port's trap handler for any unexpected exception. Reports
// PASTEL_MBOX_FAULT, which ends the test instead of leaving it to time out.
__attribute__((noreturn)) void pastel_fault(uint32_t cause, uint32_t pc, uint32_t tval);

// The test entry point, provided by each test. Returning 0 passes the test;
// any other value fails it.
int test_main(void);

#endif  // PASTEL_PORT_H
