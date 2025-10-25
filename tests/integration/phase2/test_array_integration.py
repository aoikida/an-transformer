"""
Integration tests for array support (Phase 2)

End-to-end tests with real C programs using arrays.
"""

import pytest
import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestArrayIntegration:
    """Integration tests for array transformation"""

    def test_simple_1d_array(self):
        """Test 1: Simple 1D array transformation and execution"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            arr[1] = 20;
            arr[2] = 30;

            int sum = arr[0] + arr[1] + arr[2];
            // Expected: 60
            if (sum == 60) {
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
            assert "long long arr[5]" in output_code
            assert "an_assert" in output_code
            # Either direct constant or A macro
            assert ("arr[0] = 10 * 58659" in output_code or "arr[0] = 10 * A" in output_code)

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
            assert result.returncode == 0, "Array sum should work correctly"

    def test_2d_array_matrix(self):
        """Test 2: 2D array (matrix) transformation"""
        code = """
        int main() {
            int matrix[2][2];
            matrix[0][0] = 1;
            matrix[0][1] = 2;
            matrix[1][0] = 3;
            matrix[1][1] = 4;

            int sum = matrix[0][0] + matrix[0][1] + matrix[1][0] + matrix[1][1];
            // Expected: 10
            if (sum == 10) {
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
            assert "long long matrix[2][2]" in output_code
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
            assert result.returncode == 0, "2D array should work correctly"

    def test_array_iteration(self):
        """Test 3: Array with loop iteration (NOW FIXED with ArrayIndexDecoder)"""
        code = """
        int main() {
            int arr[5];
            int i;

            // Initialize array
            for (i = 0; i < 5; i = i + 1) {
                arr[i] = i * 10;
            }

            // Sum array
            int sum = 0;
            for (i = 0; i < 5; i = i + 1) {
                sum = sum + arr[i];
            }

            // Expected: 0 + 10 + 20 + 30 + 40 = 100
            if (sum == 100) {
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
            # Should have decoded indices
            assert "/ A" in output_code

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
            assert result.returncode == 0, "Array iteration should work correctly now!"

    def test_char_array(self):
        """Test 4: Char array handling"""
        code = """
        int main() {
            char str[5];
            str[0] = 72;  // 'H'
            str[1] = 105; // 'i'
            str[2] = 33;  // '!'

            int first = str[0];
            // Expected: 72
            if (first == 72) {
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
            assert "int str[5]" in output_code  # char -> int conversion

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
            assert result.returncode == 0, "Char array should work correctly"

    def test_array_bounds_access(self):
        """Test 5: Array boundary accesses"""
        code = """
        int main() {
            int arr[10];

            // Access first and last elements
            arr[0] = 100;
            arr[9] = 200;

            int sum = arr[0] + arr[9];
            // Expected: 300
            if (sum == 300) {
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
            assert result.returncode == 0, "Array bounds access should work correctly"

    @pytest.mark.skip(reason="Manual error detection test - requires bit flip injection")
    def test_array_error_detection(self):
        """Test 6: Error detection in array elements (manual test)"""
        # This test would require manual bit flip injection
        # See design.md for error injection methodology
        pass
