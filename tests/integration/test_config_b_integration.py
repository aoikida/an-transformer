"""
Integration tests for Configuration B

Verifies that Configuration B produces correct, executable code
and can detect errors at store points.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import subprocess
import tempfile
from an_transformer.pipeline import TransformerPipeline, TransformConfig


def compile_and_run_test(input_code: str, check_strategy: str = 'A') -> tuple[int, str, str]:
    """
    Transform, compile, and run C code

    Returns:
        Tuple of (exit_code, stdout, stderr)
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        input_file = tmpdir_path / "test.c"
        output_file = tmpdir_path / "test_encoded.c"
        binary_file = tmpdir_path / "test"

        # Write input
        input_file.write_text(input_code)

        # Transform with specified strategy
        config = TransformConfig(check_strategy=check_strategy)
        pipeline = TransformerPipeline(config=config)
        success = pipeline.transform(input_file, output_file)

        if not success:
            return (-1, "", "Transformation failed")

        # Compile
        result = subprocess.run(
            ["gcc", str(output_file), "-o", str(binary_file)],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            return (result.returncode, result.stdout, result.stderr)

        # Run
        result = subprocess.run(
            [str(binary_file)],
            capture_output=True,
            text=True
        )

        return (result.returncode, result.stdout, result.stderr)


class TestConfigBIntegration:
    """Integration tests for Configuration B"""

    def test_config_b_basic_arithmetic(self):
        """Configuration B should handle basic arithmetic correctly"""
        code = """
        int main() {
            int a = 10;
            int b = 20;
            int c = a + b;
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_config_b_array_operations(self):
        """Configuration B should handle array operations correctly"""
        code = """
        int main() {
            int arr[5];
            int i;
            for (i = 0; i < 5; i = i + 1) {
                arr[i] = i * 10;
            }
            int sum = 0;
            for (i = 0; i < 5; i = i + 1) {
                sum = sum + arr[i];
            }
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_config_b_pointer_operations(self):
        """Configuration B should handle pointer operations correctly"""
        code = """
        int main() {
            int x = 100;
            int *p = &x;
            int y = *p;
            *p = 200;
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_config_b_vs_config_a_same_result(self):
        """Configuration B should produce the same functional result as Config A"""
        code = """
        int main() {
            int arr[3];
            arr[0] = 5;
            arr[1] = 10;
            arr[2] = 15;
            int sum = arr[0] + arr[1] + arr[2];
            return 0;
        }
        """

        exit_a, _, _ = compile_and_run_test(code, check_strategy='A')
        exit_b, _, _ = compile_and_run_test(code, check_strategy='B')

        assert exit_a == exit_b == 0, "Both configs should produce same result"

    def test_config_b_bitwise_operations(self):
        """Configuration B should handle bitwise operations correctly"""
        code = """
        int main() {
            int a = 12;
            int b = 25;
            int c = a & b;
            int d = a | b;
            int e = a ^ b;
            int f = ~a;
            int g = a << 2;
            int h = b >> 1;
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_config_b_multidimensional_arrays(self):
        """Configuration B should handle multidimensional arrays correctly"""
        code = """
        int main() {
            int matrix[2][3];
            int i, j;
            for (i = 0; i < 2; i = i + 1) {
                for (j = 0; j < 3; j = j + 1) {
                    matrix[i][j] = i * 3 + j;
                }
            }
            int sum = 0;
            for (i = 0; i < 2; i = i + 1) {
                for (j = 0; j < 3; j = j + 1) {
                    sum = sum + matrix[i][j];
                }
            }
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_config_b_reduced_overhead(self):
        """Configuration B should have fewer checks than Configuration A"""
        code = """
        int main() {
            int arr[10];
            int i;
            for (i = 0; i < 10; i = i + 1) {
                arr[i] = i;
            }
            return 0;
        }
        """

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            input_file = tmpdir_path / "test.c"
            output_a = tmpdir_path / "test_a.c"
            output_b = tmpdir_path / "test_b.c"

            input_file.write_text(code)

            # Transform with Config A
            config_a = TransformConfig(check_strategy='A')
            pipeline_a = TransformerPipeline(config=config_a)
            pipeline_a.transform(input_file, output_a)

            # Transform with Config B
            config_b = TransformConfig(check_strategy='B')
            pipeline_b = TransformerPipeline(config=config_b)
            pipeline_b.transform(input_file, output_b)

            # Count an_assert calls
            code_a = output_a.read_text()
            code_b = output_b.read_text()

            count_a = code_a.count('an_assert')
            count_b = code_b.count('an_assert')

            assert count_b < count_a, (
                f"Config B should have fewer checks than Config A "
                f"(A: {count_a}, B: {count_b})"
            )

    def test_config_b_complex_expression(self):
        """Configuration B should handle complex expressions correctly"""
        code = """
        int main() {
            int a = 5;
            int b = 10;
            int c = 15;
            int result = (a + b) * c - (b / a);
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"
