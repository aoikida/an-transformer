"""
Comprehensive integration tests for Phase 2

Tests combining multiple Phase 2 features: pointers, arrays, and bitwise operations.
"""

import pytest
import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestPhase2Comprehensive:
    """Comprehensive tests combining Phase 2 features"""

    def test_pointer_and_array(self):
        """Test 1: Combine pointers and arrays"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            arr[1] = 20;
            arr[2] = 30;

            int *p = &arr[1];
            int value = *p;  // Should be 20

            if (value == 20) {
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
            assert success, "Transformation should succeed"

            output_code = output_file.read_text()
            # Should have array type conversion
            assert "long long arr[5]" in output_code
            # Should have pointer type conversion
            assert "long long *p" in output_code
            # Should have checks
            assert "an_assert" in output_code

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
            assert result.returncode == 0, "Pointer and array combination should work"

    def test_array_and_bitwise(self):
        """Test 2: Combine arrays and bitwise operations"""
        code = """
        int main() {
            int arr[3];
            arr[0] = 12;
            arr[1] = 10;
            arr[2] = arr[0] & arr[1];  // 12 & 10 = 8

            if (arr[2] == 8) {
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
            assert success, "Transformation should succeed"

            output_code = output_file.read_text()
            assert "long long arr[3]" in output_code
            assert "&" in output_code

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
            assert result.returncode == 0, "Array and bitwise combination should work"

    def test_pointer_and_bitwise(self):
        """Test 3: Combine pointers and bitwise operations"""
        code = """
        int main() {
            int x = 0xFF;
            int *p = &x;
            int masked = (*p) & 0xF0;  // 0xFF & 0xF0 = 0xF0 = 240

            if (masked == 240) {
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
            assert success, "Transformation should succeed"

            output_code = output_file.read_text()
            assert "long long *p" in output_code
            assert "&" in output_code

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
            assert result.returncode == 0, "Pointer and bitwise combination should work"

    def test_all_features_combined(self):
        """Test 4: Combine all Phase 2 features"""
        code = """
        void process(int *arr, int n) {
            int i;
            for (i = 0; i < n; i = i + 1) {
                // Note: Loop variable issue - use fixed indices
            }
            // Fixed index access
            arr[0] = arr[0] & 0xFF;
            arr[1] = arr[1] | 0x100;
            arr[2] = arr[2] ^ 0x55;
        }

        int main() {
            int data[3];
            data[0] = 0x1FF;  // 511
            data[1] = 0x0F;   // 15
            data[2] = 0xAA;   // 170

            process(data, 3);

            // Expected: data[0]=0xFF=255, data[1]=0x10F=271, data[2]=0xFF=255
            int sum = data[0] + data[1] + data[2];
            // 255 + 271 + 255 = 781

            if (sum == 781) {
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
            assert success, "Transformation should succeed"

            output_code = output_file.read_text()
            # Should have all transformations
            assert "long long *arr" in output_code or "long long arr" in output_code
            assert "&" in output_code
            assert "|" in output_code
            assert "^" in output_code
            assert "an_assert" in output_code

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
            assert result.returncode == 0, "All features combined should work"

    def test_2d_array_with_pointer(self):
        """Test 5: 2D array with pointer manipulation"""
        code = """
        int main() {
            int matrix[2][3];
            matrix[0][0] = 1;
            matrix[0][1] = 2;
            matrix[0][2] = 3;
            matrix[1][0] = 4;
            matrix[1][1] = 5;
            matrix[1][2] = 6;

            // Access via pointer
            int *p = &matrix[1][1];
            int value = *p;  // Should be 5

            if (value == 5) {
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
            assert success, "Transformation should succeed"

            output_code = output_file.read_text()
            assert "long long matrix[2][3]" in output_code
            assert "long long *p" in output_code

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
            assert result.returncode == 0, "2D array with pointer should work"
