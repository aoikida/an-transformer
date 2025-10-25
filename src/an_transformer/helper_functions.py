"""
Helper Function Writer

Generates C code for AN-encoding helper functions that are inserted
into the transformed output code.
"""


class HelperFunctionWriter:
    """Generates helper functions for AN-encoding"""

    A = 58659  # Encoding constant

    @staticmethod
    def get_helper_functions(
        include_pointer_helpers: bool = False,
        use_fast_pointer_helpers: bool = False
    ) -> str:
        """
        Generate C code for AN-encoding helper functions

        Args:
            include_pointer_helpers: Include Phase 3 pointer encoding helpers
            use_fast_pointer_helpers: Use fast version (no range check) if True,
                                      use safe version (with range check) if False

        Returns:
            str: C code containing helper function definitions
        """
        # Base helpers (Phase 1-2)
        base_helpers = f"""#include <stdio.h>
#include <stdlib.h>

#define A {HelperFunctionWriter.A}

/* AN-encoding error check assertion */
static inline void an_assert(int condition) {{
    if (!condition) {{
        fprintf(stderr, "AN-encoding error detected!\\n");
        abort();
    }}
}}

/* Decode an encoded value (v_enc / A) */
static inline long long an_decode(unsigned long long v_enc) {{
    an_assert(v_enc % A == 0);
    return v_enc / A;
}}

/* Encode a value (v * A) */
static inline unsigned long long an_encode(long long v) {{
    return v * A;
}}
"""

        # Return base helpers only if Phase 3 is not enabled
        if not include_pointer_helpers:
            return base_helpers

        # Add Phase 3 pointer helpers
        if use_fast_pointer_helpers:
            return base_helpers + HelperFunctionWriter._get_fast_pointer_helpers()
        else:
            return base_helpers + HelperFunctionWriter._get_safe_pointer_helpers()

    @staticmethod
    def _get_safe_pointer_helpers() -> str:
        """
        Generate Phase 3 pointer helpers with 48-bit address range check (Approach 1)

        This is the recommended safe version that checks if the pointer address
        fits within the 48-bit address space before encoding.

        Returns:
            str: C code for safe pointer encoding/decoding helpers
        """
        return f"""
#include <stdint.h>

/* 48-bit address mask (x86-64/ARM64 typical virtual address space) */
#define AN_ADDRESS_MASK 0x0000FFFFFFFFFFFFLL

/* Encode pointer value with 48-bit address range check (Phase 3) */
static inline long long an_encode_ptr(void *ptr) {{
    intptr_t addr = (intptr_t)ptr;

    /* Check if address fits in 48-bit range */
    if (addr < 0 || addr > AN_ADDRESS_MASK) {{
        fprintf(stderr, "AN-Encoding Error: Address out of 48-bit range\\n");
        fprintf(stderr, "  Address: 0x%lx (exceeds 48-bit limit)\\n", (unsigned long)addr);
        exit(143);
    }}

    return (long long)addr * A;
}}

/* Decode pointer value (Phase 3) */
static inline void* an_decode_ptr(long long ptr_enc) {{
    an_assert(ptr_enc % A == 0);
    return (void*)(ptr_enc / A);
}}
"""

    @staticmethod
    def _get_fast_pointer_helpers() -> str:
        """
        Generate Phase 3 pointer helpers without range check (Approach 3)

        This is the fast version that skips the 48-bit address range check.
        Use only when you are certain that all addresses fit within 48 bits.

        Returns:
            str: C code for fast pointer encoding/decoding helpers
        """
        return f"""
#include <stdint.h>

/* Fast pointer encoding without range check (Phase 3) */
static inline long long an_encode_ptr_fast(void *ptr) {{
    return (long long)(intptr_t)ptr * A;
}}

/* Fast pointer decoding without check (Phase 3) */
static inline void* an_decode_ptr_fast(long long ptr_enc) {{
    return (void*)(ptr_enc / A);
}}
"""

    @staticmethod
    def get_encoding_constant() -> int:
        """
        Get the encoding constant A

        Returns:
            int: The encoding constant
        """
        return HelperFunctionWriter.A
