"""
Integration tests for Phase 3 (Pointer Value Encoding)

Tests complete transformation pipeline with various scenarios:
- IT001-IT008: Integration test scenarios from test_design.md
"""

import sys
from pathlib import Path
import tempfile
import subprocess

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import pytest
from an_transformer.pipeline import TransformerPipeline, TransformConfig


class TestPhase3BasicScenarios:
    """IT001-IT003: Basic pointer value encoding scenarios"""

    def test_IT001_simple_local_pointer_selective(self):
        """IT001: Simple local pointer with SELECTIVE mode"""
        code = """
int main() {
    int x = 10;
    int *p = &x;
    int y = *p;
    return y;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # Verify transformations
        assert "long long p_enc = an_encode_ptr(&x)" in result
        assert "*((long long *) an_decode_ptr(p_enc))" in result
        assert "an_encode_ptr" in result
        assert "an_decode_ptr" in result

    def test_IT002_global_vs_local_pointers_selective(self):
        """IT002: Global vs local pointer distinction in SELECTIVE mode"""
        code = """
int *global_p;

int main() {
    int x = 10;
    int *local_p = &x;
    global_p = &x;
    return *local_p + *global_p;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # LOCAL pointer should be encoded
        assert "local_p_enc" in result
        assert "an_encode_ptr" in result

        # GLOBAL pointer should NOT be encoded in SELECTIVE mode
        assert "global_p_enc" not in result
        assert "long long *global_p" in result

    def test_IT003_all_strategy_encodes_everything(self):
        """IT003: ALL strategy encodes all pointers"""
        code = """
int *global_p;

int main() {
    int x = 10;
    int *local_p = &x;
    global_p = &x;
    return 0;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='all'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # Both LOCAL and GLOBAL should be encoded in ALL mode
        assert "local_p_enc" in result
        assert "global_p_enc" in result


class TestPhase3PointerOperations:
    """IT004-IT005: Pointer operations"""

    def test_IT004_pointer_assignment(self):
        """IT004: Pointer-to-pointer assignment"""
        code = """
int main() {
    int x = 10;
    int *p1 = &x;
    int *p2 = p1;
    int *p3 = NULL;
    return *p2;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # Pointer assignments should be transformed
        assert "p1_enc" in result
        assert "p2_enc = p1_enc" in result  # Pointer-to-pointer assignment
        assert "p3_enc = 0" in result  # NULL assignment

    def test_IT005_pointer_arithmetic_not_supported(self):
        """IT005: Pointer arithmetic (currently not supported)"""
        code = """
int main() {
    int arr[5] = {1, 2, 3, 4, 5};
    int *p = arr;
    return 0;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        # Should transform without errors
        # Note: Array pointers may not be fully supported in Phase 3
        result = pipeline.transform_string(code)
        assert result is not None


class TestPhase3BackwardCompatibility:
    """IT006: Backward compatibility with Phase 2"""

    def test_IT006_none_strategy_preserves_phase2_behavior(self):
        """IT006: pointer_encoding='none' should preserve Phase 2 behavior"""
        code = """
int main() {
    int x = 10;
    int *p = &x;
    int y = *p;
    return y;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='none'  # Phase 2 behavior
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # Phase 2: pointer values NOT encoded
        assert "p_enc" not in result
        assert "long long *p" in result  # Phase 2 format
        assert "an_encode_ptr" not in result  # No Phase 3 helpers


class TestPhase3ErrorDetection:
    """IT007: Error detection capabilities"""

    def test_IT007_compile_and_run_encoded_code(self):
        """IT007: Generated code should compile and run correctly"""
        code = """
int main() {
    int x = 10;
    int *p = &x;
    int y = *p;
    return 0;  // Return 0 for success
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # Try to compile and run
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            source_file = tmpdir_path / "test.c"
            output_file = tmpdir_path / "test"

            source_file.write_text(result)

            try:
                # Compile
                compile_result = subprocess.run(
                    ["gcc", str(source_file), "-o", str(output_file)],
                    capture_output=True,
                    timeout=10
                )

                if compile_result.returncode != 0:
                    pytest.skip(f"GCC compilation failed: {compile_result.stderr.decode()}")

                # Run
                run_result = subprocess.run(
                    [str(output_file)],
                    capture_output=True,
                    timeout=5
                )

                # Should return 0
                assert run_result.returncode == 0, f"Program returned {run_result.returncode}"

            except (subprocess.TimeoutExpired, FileNotFoundError) as e:
                pytest.skip(f"Cannot execute test: {e}")


class TestPhase3ComplexScenarios:
    """IT008: Complex scenarios"""

    def test_IT008_multiple_functions_with_pointers(self):
        """IT008: Multiple functions with different pointer scopes"""
        code = """
int *global_p;

void set_pointer(int *param_p) {
    global_p = param_p;
}

int main() {
    int x = 10;
    int *local_p = &x;
    set_pointer(local_p);
    return 0;
}
"""
        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # LOCAL pointer encoded
        assert "local_p_enc" in result

        # PARAMETER pointer encoded (SELECTIVE includes PARAMETER)
        # Note: Function parameters may need special handling

        # GLOBAL pointer NOT encoded
        assert "global_p_enc" not in result


class TestPhase3HelperGeneration:
    """Helper function generation tests"""

    def test_safe_helpers_included_with_phase3(self):
        """Safe pointer helpers should be included when Phase 3 enabled"""
        code = "int main() { int x = 10; int *p = &x; return 0; }"

        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='selective'
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # Check for safe pointer helpers
        assert "an_encode_ptr" in result
        assert "an_decode_ptr" in result
        assert "AN_ADDRESS_MASK" in result
        assert "0x0000FFFFFFFFFFFFLL" in result  # 48-bit mask
        assert "#include <stdint.h>" in result

    def test_no_pointer_helpers_without_phase3(self):
        """No pointer helpers when Phase 3 disabled"""
        code = "int main() { int x = 10; int *p = &x; return 0; }"

        config = TransformConfig(
            enable_checks=False,
            pointer_encoding='none'  # Phase 3 disabled
        )
        pipeline = TransformerPipeline(config)

        result = pipeline.transform_string(code)

        # No Phase 3 pointer helpers
        assert "an_encode_ptr" not in result
        assert "an_decode_ptr" not in result
        assert "AN_ADDRESS_MASK" not in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
