// Takes an illegal-instruction exception, which must be reported as a fault.
#include "pastel/pastel.h"
#include "pastel_arch.h"  // from the architecture pack

int test_main(void) {
  PASTEL_ARCH_ILLEGAL_INSTRUCTION();
  return 0;
}
