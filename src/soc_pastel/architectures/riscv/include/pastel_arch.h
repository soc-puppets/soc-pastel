// SPDX-License-Identifier: MIT
//
// RISC-V specifics for PASTEL's firmware runtime and conformance firmware.

#ifndef PASTEL_ARCH_H
#define PASTEL_ARCH_H

// Execute an illegal instruction: an all-zero word is one (mcause 2).
#define PASTEL_ARCH_ILLEGAL_INSTRUCTION() __asm__ volatile(".word 0x00000000")

#endif  // PASTEL_ARCH_H
