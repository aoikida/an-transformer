"""
Integration tests for pointer support (Phase 2)

End-to-end tests with real C programs using pointers.
"""

import pytest
import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestPointerIntegration:
    """Integration tests for pointer functionality"""

    def test_swap_function(self):
        """Test 1: Classic swap function with pointers"""
        code = """
        void swap(int *a, int *b) {
            int temp = *a;
            *a = *b;
            *b = temp;
        }

        int main() {
            int x = 5;
            int y = 10;
            swap(&x, &y);
            // After swap: x=10, y=5
            if (x == 10 && y == 5) {
                return 0;
            }
            return 1;
        }
        """

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Write input file
            input_file = tmpdir / "test.c"
            input_file.write_text(code)

            # Transform
            output_file = tmpdir / "test_encoded.c"
            pipeline = TransformerPipeline()
            success = pipeline.transform(input_file, output_file)
            assert success, "Transformation should succeed"

            # Verify output exists and has content
            assert output_file.exists()
            output_code = output_file.read_text()

            # Verify transformations
            assert "long long *a" in output_code
            assert "long long *b" in output_code
            assert "an_assert" in output_code

            # Compile
            binary = tmpdir / "test_binary"
            result = subprocess.run(
                ["gcc", str(output_file), "-o", str(binary)],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0, f"Compilation failed: {result.stderr}"

            # Execute
            result = subprocess.run(
                [str(binary)],
                capture_output=True,
                text=True,
                timeout=5
            )
            assert result.returncode == 0, "Swap function should work correctly"

    def test_pointer_arithmetic_simple(self):
        """Test 2: Simple pointer arithmetic and dereference"""
        code = """
        int main() {
            int x = 100;
            int *p = &x;
            int y = *p;
            *p = 200;
            int z = *p;

            // y should be 100, z should be 200
            if (y == 100 && z == 200) {
                return 0;
            }
            return 1;
        }
        """

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            input_file = tmpdir / "test.c"
            input_file.write_text(code)

            output_file = tmpdir / "test_encoded.c"
            pipeline = TransformerPipeline()
            success = pipeline.transform(input_file, output_file)
            assert success

            # Compile and run
            binary = tmpdir / "test_binary"
            result = subprocess.run(
                ["gcc", str(output_file), "-o", str(binary)],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0, f"Compilation failed: {result.stderr}"

            result = subprocess.run(
                [str(binary)],
                capture_output=True,
                text=True,
                timeout=5
            )
            assert result.returncode == 0, "Pointer arithmetic should work"

    def test_pointer_through_calculation(self):
        """Test 3: Pointer with calculations"""
        code = """
        int main() {
            int a = 10;
            int b = 20;
            int *pa = &a;
            int *pb = &b;

            int result = (*pa) + (*pb);

            if (result == 30) {
                return 0;
            }
            return 1;
        }
        """

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            input_file = tmpdir / "test.c"
            input_file.write_text(code)

            output_file = tmpdir / "test_encoded.c"
            pipeline = TransformerPipeline()
            success = pipeline.transform(input_file, output_file)
            assert success

            output_code = output_file.read_text()
            # Should have checks for both dereferences
            assert output_code.count("an_assert") >= 2

            # Compile and run
            binary = tmpdir / "test_binary"
            result = subprocess.run(
                ["gcc", str(output_file), "-o", str(binary)],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0, f"Compilation failed: {result.stderr}"

            result = subprocess.run(
                [str(binary)],
                capture_output=True,
                text=True,
                timeout=5
            )
            assert result.returncode == 0, "Calculation with pointers should work"

    def test_multiple_pointers(self):
        """Test 4: Multiple pointers to different variables"""
        code = """
        int main() {
            int x = 1;
            int y = 2;
            int z = 3;

            int *px = &x;
            int *py = &y;
            int *pz = &z;

            int sum = (*px) + (*py) + (*pz);

            if (sum == 6) {
                return 0;
            }
            return 1;
        }
        """

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            input_file = tmpdir / "test.c"
            input_file.write_text(code)

            output_file = tmpdir / "test_encoded.c"
            pipeline = TransformerPipeline()
            success = pipeline.transform(input_file, output_file)
            assert success

            # Compile and run
            binary = tmpdir / "test_binary"
            result = subprocess.run(
                ["gcc", str(output_file), "-o", str(binary)],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0, f"Compilation failed: {result.stderr}"

            result = subprocess.run(
                [str(binary)],
                capture_output=True,
                text=True,
                timeout=5
            )
            assert result.returncode == 0, "Multiple pointers should work"

    def test_pointer_null_initialization(self):
        """Test 5: Pointer with NULL initialization"""
        code = """
        int main() {
            int x = 42;
            int *p = 0;  // NULL
            p = &x;

            if (*p == 42) {
                return 0;
            }
            return 1;
        }
        """

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            input_file = tmpdir / "test.c"
            input_file.write_text(code)

            output_file = tmpdir / "test_encoded.c"
            pipeline = TransformerPipeline()
            success = pipeline.transform(input_file, output_file)
            assert success

            # Compile and run
            binary = tmpdir / "test_binary"
            result = subprocess.run(
                ["gcc", str(output_file), "-o", str(binary)],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0, f"Compilation failed: {result.stderr}"

            result = subprocess.run(
                [str(binary)],
                capture_output=True,
                text=True,
                timeout=5
            )
            assert result.returncode == 0, "NULL initialized pointer should work"

    @pytest.mark.skip(reason="Error injection test - requires manual bit flip")
    def test_error_detection_bit_flip(self):
        """Test 6: Error detection with bit flip (manual test)"""
        # This would require injecting a bit flip into the encoded value
        # and verifying that an_assert catches it
        # Skipping for automated tests
        pass
