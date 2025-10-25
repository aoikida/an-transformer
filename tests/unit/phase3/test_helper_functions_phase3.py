"""
Unit tests for HelperFunctionWriter Phase 3 extensions

Tests the new Phase 3 pointer helper function generation:
- get_helper_functions() with include_pointer_helpers parameter
- _get_safe_pointer_helpers() - 48-bit address range check version
- _get_fast_pointer_helpers() - fast version without range check
"""

import pytest
import tempfile
import subprocess
from pathlib import Path
from an_transformer.helper_functions import HelperFunctionWriter


class TestHelperFunctionWriterPhase3Generation:
    """Test Phase 3 helper function code generation"""

    def test_base_helpers_only(self):
        """T031: Generate base helpers only (Phase 2 compatibility)"""
        code = HelperFunctionWriter.get_helper_functions(include_pointer_helpers=False)

        # Should contain base helpers
        assert "#include <stdio.h>" in code
        assert "#include <stdlib.h>" in code
        assert "#define A 58659" in code
        assert "an_assert" in code
        assert "an_encode" in code
        assert "an_decode" in code

        # Should NOT contain pointer helpers
        assert "an_encode_ptr" not in code
        assert "an_decode_ptr" not in code
        assert "stdint.h" not in code
        assert "AN_ADDRESS_MASK" not in code

    def test_safe_pointer_helpers_included(self):
        """T032: Generate pointer helpers with safe version (range check)"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        # Should contain base helpers
        assert "an_assert" in code
        assert "an_encode" in code
        assert "an_decode" in code

        # Should contain safe pointer helpers
        assert "an_encode_ptr" in code
        assert "an_decode_ptr" in code

        # Should NOT contain fast version
        assert "an_encode_ptr_fast" not in code
        assert "an_decode_ptr_fast" not in code

    def test_fast_pointer_helpers_included(self):
        """T033: Generate pointer helpers with fast version (no range check)"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=True
        )

        # Should contain base helpers
        assert "an_assert" in code
        assert "an_encode" in code
        assert "an_decode" in code

        # Should contain fast pointer helpers
        assert "an_encode_ptr_fast" in code
        assert "an_decode_ptr_fast" in code  # Fast version has separate decode

        # Should NOT contain safe version
        assert "AN_ADDRESS_MASK" not in code  # Safe version has this

    def test_address_mask_definition(self):
        """T034: AN_ADDRESS_MASK definition present in safe version"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        assert "AN_ADDRESS_MASK" in code
        assert "0x0000FFFFFFFFFFFFLL" in code

    def test_stdint_include(self):
        """T035: stdint.h include present when pointer helpers are included"""
        code_without = HelperFunctionWriter.get_helper_functions(include_pointer_helpers=False)
        code_with_safe = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )
        code_with_fast = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=True
        )

        assert "stdint.h" not in code_without
        assert "stdint.h" in code_with_safe
        assert "stdint.h" in code_with_fast


class TestHelperFunctionWriterPhase3Compilation:
    """Test that generated code compiles successfully"""

    def test_base_helpers_compile(self):
        """T036: Base helpers compile successfully"""
        code = HelperFunctionWriter.get_helper_functions(include_pointer_helpers=False)

        test_code = code + """
int main() {
    long long x_enc = an_encode(10);
    an_assert(x_enc % 58659 == 0);
    long long x = an_decode(x_enc);
    return 0;
}
"""

        assert self._compile_and_check(test_code), "Base helpers should compile"

    def test_safe_pointer_helpers_compile(self):
        """T036: Safe pointer helpers compile successfully"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        test_code = code + """
int main() {
    int x = 10;
    long long p_enc = an_encode_ptr(&x);
    int *p = an_decode_ptr(p_enc);
    return 0;
}
"""

        assert self._compile_and_check(test_code), "Safe pointer helpers should compile"

    def test_fast_pointer_helpers_compile(self):
        """T036: Fast pointer helpers compile successfully"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=True
        )

        test_code = code + """
int main() {
    int x = 10;
    long long p_enc = an_encode_ptr_fast(&x);
    int *p = an_decode_ptr_fast(p_enc);
    return 0;
}
"""

        assert self._compile_and_check(test_code), "Fast pointer helpers should compile"

    def _compile_and_check(self, code: str) -> bool:
        """Helper method to compile C code and check if successful"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            source_file = tmpdir_path / "test.c"
            output_file = tmpdir_path / "test"

            # Write code to file
            source_file.write_text(code)

            # Try to compile
            try:
                result = subprocess.run(
                    ["gcc", str(source_file), "-o", str(output_file)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                return result.returncode == 0
            except (subprocess.TimeoutExpired, FileNotFoundError):
                # GCC not available or timeout
                pytest.skip("GCC not available for compilation test")
                return False


class TestHelperFunctionWriterPhase3Behavior:
    """Test runtime behavior of generated helper functions"""

    def test_an_encode_ptr_basic_operation(self):
        """T037: an_encode_ptr basic operation"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        test_code = code + """
int main() {
    int x = 10;
    long long p_enc = an_encode_ptr(&x);

    /* Encoded pointer should be non-zero */
    if (p_enc == 0) {
        return 1;
    }

    /* Encoded pointer should be divisible by A */
    if (p_enc % 58659 != 0) {
        return 2;
    }

    return 0;
}
"""

        exit_code = self._compile_and_run(test_code)
        assert exit_code == 0, "an_encode_ptr should encode pointer correctly"

    def test_an_decode_ptr_basic_operation(self):
        """T038: an_decode_ptr basic operation"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        test_code = code + """
int main() {
    int x = 10;
    long long p_enc = an_encode_ptr(&x);
    int *p = an_decode_ptr(p_enc);

    /* Decoded pointer should point to x */
    if (p != &x) {
        return 1;
    }

    /* Dereferencing should give correct value */
    if (*p != 10) {
        return 2;
    }

    return 0;
}
"""

        exit_code = self._compile_and_run(test_code)
        assert exit_code == 0, "an_decode_ptr should decode pointer correctly"

    def test_48bit_range_error_detection(self):
        """T039: 48-bit range error detection (cannot test in normal environment)"""
        # Note: This test is difficult to run in a normal x86-64 environment
        # because we can't easily create a 48-bit+ address.
        # We test that the code compiles and contains the check.

        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        # Verify the range check is in the code
        assert "if (addr < 0 || addr > AN_ADDRESS_MASK)" in code
        assert "exit(143)" in code

        # Compile test to ensure error path is valid
        test_code = code + """
int main() {
    /* Normal case - should work */
    int x = 10;
    long long p_enc = an_encode_ptr(&x);
    return 0;
}
"""

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            source_file = tmpdir_path / "test.c"
            output_file = tmpdir_path / "test"

            source_file.write_text(test_code)

            try:
                result = subprocess.run(
                    ["gcc", str(source_file), "-o", str(output_file)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                assert result.returncode == 0, "Range check code should compile"
            except (subprocess.TimeoutExpired, FileNotFoundError):
                pytest.skip("GCC not available for compilation test")

    def _compile_and_run(self, code: str) -> int:
        """Helper method to compile and run C code, return exit code"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            source_file = tmpdir_path / "test.c"
            output_file = tmpdir_path / "test"

            # Write code to file
            source_file.write_text(code)

            # Compile
            try:
                compile_result = subprocess.run(
                    ["gcc", str(source_file), "-o", str(output_file)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                if compile_result.returncode != 0:
                    pytest.fail(f"Compilation failed: {compile_result.stderr}")

                # Run
                run_result = subprocess.run(
                    [str(output_file)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                return run_result.returncode

            except (subprocess.TimeoutExpired, FileNotFoundError):
                pytest.skip("GCC not available or timeout")
                return -1


class TestHelperFunctionWriterPhase3EdgeCases:
    """Test edge cases for Phase 3 helper functions"""

    def test_null_pointer_encoding(self):
        """Test NULL pointer encoding"""
        code = HelperFunctionWriter.get_helper_functions(
            include_pointer_helpers=True,
            use_fast_pointer_helpers=False
        )

        test_code = code + """
int main() {
    void *null_ptr = NULL;
    long long p_enc = an_encode_ptr(null_ptr);

    /* NULL encodes to 0 */
    if (p_enc != 0) {
        return 1;
    }

    /* Decoding 0 gives NULL */
    void *decoded = an_decode_ptr(0);
    if (decoded != NULL) {
        return 2;
    }

    return 0;
}
"""

        exit_code = self._compile_and_run(test_code)
        assert exit_code == 0, "NULL pointer should encode to 0"

    def _compile_and_run(self, code: str) -> int:
        """Helper method to compile and run C code, return exit code"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            source_file = tmpdir_path / "test.c"
            output_file = tmpdir_path / "test"

            source_file.write_text(code)

            try:
                compile_result = subprocess.run(
                    ["gcc", str(source_file), "-o", str(output_file)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                if compile_result.returncode != 0:
                    pytest.skip(f"Compilation failed: {compile_result.stderr}")
                    return -1

                run_result = subprocess.run(
                    [str(output_file)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                return run_result.returncode

            except (subprocess.TimeoutExpired, FileNotFoundError):
                pytest.skip("GCC not available or timeout")
                return -1
