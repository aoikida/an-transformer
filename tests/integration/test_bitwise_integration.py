"""
Integration tests for bitwise operations (Phase 2 - Stage 3)

End-to-end tests with real C programs using bitwise operations.
"""

import pytest
import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestBitwiseIntegration:
    """Integration tests for bitwise operations"""

    def test_bitwise_and_or_xor(self):
        """Test 1: Basic bitwise AND, OR, XOR operations"""
        code = """
        int main() {
            int a = 12;
            int b = 10;
            int c = a & b;   // 12 & 10 = 8
            int d = a | b;   // 12 | 10 = 14
            int e = a ^ b;   // 12 ^ 10 = 6

            // Expected: c=8, d=14, e=6, sum=28
            int sum = c + d + e;
            if (sum == 28) {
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
            # Verify decode-operate-encode patterns
            assert "/ A" in output_code
            assert "&" in output_code
            assert "|" in output_code
            assert "^" in output_code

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
            assert result.returncode == 0, "Bitwise operations should work correctly"

    def test_bitwise_not(self):
        """Test 2: Bitwise NOT operation"""
        code = """
        int main() {
            int a = 5;
            int b = ~a;
            int c = ~b;

            // ~(~a) should equal a
            if (c == a) {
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
            assert "~" in output_code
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
            assert result.returncode == 0, "Bitwise NOT should work correctly"

    def test_shift_operations(self):
        """Test 3: Left and right shift operations"""
        code = """
        int main() {
            int a = 5;
            int b = a << 2;  // 5 << 2 = 20
            int c = b >> 1;  // 20 >> 1 = 10

            // Expected: c = 10
            if (c == 10) {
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
            assert "<<" in output_code
            assert ">>" in output_code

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
            assert result.returncode == 0, "Shift operations should work correctly"

    def test_combined_bitwise(self):
        """Test 4: Combined bitwise operations"""
        code = """
        int main() {
            int x = 0x0F;  // 15
            int y = 0xF0;  // 240

            int result = (x & y) | ((x | y) ^ (x & y));
            // (15 & 240) | ((15 | 240) ^ (15 & 240))
            // 0 | (255 ^ 0) = 255

            if (result == 255) {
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
            assert result.returncode == 0, "Combined bitwise operations should work correctly"

    def test_mask_operations(self):
        """Test 5: Bit masking operations"""
        code = """
        int main() {
            int value = 0x1234;
            int low_byte = value & 0xFF;    // 0x34 = 52
            int high_byte = (value >> 8) & 0xFF;  // 0x12 = 18

            // Expected: low_byte=52, high_byte=18, sum=70
            int sum = low_byte + high_byte;
            if (sum == 70) {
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
            assert result.returncode == 0, "Bit masking operations should work correctly"
