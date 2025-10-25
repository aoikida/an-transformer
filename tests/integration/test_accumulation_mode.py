"""
Integration tests for Accumulation Mode

Verifies that Accumulation Mode produces correct, executable code
and can detect errors while reducing overhead.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import subprocess
import tempfile
from an_transformer.pipeline import TransformerPipeline, TransformConfig


def compile_and_run_test(input_code: str, check_strategy: str = 'A', check_mode: str = 'immediate') -> tuple[int, str, str]:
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

        # Transform with specified strategy and mode
        config = TransformConfig(check_strategy=check_strategy, check_mode=check_mode)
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


class TestAccumulationMode:
    """Integration tests for Accumulation Mode"""

    def test_accumulation_basic_arithmetic(self):
        """Accumulation mode should handle basic arithmetic correctly"""
        code = """
        int main() {
            int a = 10;
            int b = 20;
            int c = a + b;
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='A', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_accumulation_array_operations(self):
        """Accumulation mode should handle array operations correctly"""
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

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='A', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_accumulation_pointer_operations(self):
        """Accumulation mode should handle pointer operations correctly"""
        code = """
        int main() {
            int x = 100;
            int *p = &x;
            int y = *p;
            *p = 200;
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='A', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_accumulation_vs_immediate_same_result(self):
        """Accumulation mode should produce the same functional result as Immediate"""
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

        exit_immediate, _, _ = compile_and_run_test(code, check_strategy='A', check_mode='immediate')
        exit_accumulation, _, _ = compile_and_run_test(code, check_strategy='A', check_mode='accumulation')

        assert exit_immediate == exit_accumulation == 0, "Both modes should produce same result"

    def test_accumulation_bitwise_operations(self):
        """Accumulation mode should handle bitwise operations correctly"""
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

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_accumulation_multidimensional_arrays(self):
        """Accumulation mode should handle multidimensional arrays correctly"""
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

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_accumulation_reduced_checks(self):
        """Accumulation mode should have fewer an_assert calls than Immediate"""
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
            output_immediate = tmpdir_path / "test_immediate.c"
            output_accumulation = tmpdir_path / "test_accumulation.c"

            input_file.write_text(code)

            # Transform with Immediate
            config_immediate = TransformConfig(check_strategy='A', check_mode='immediate')
            pipeline_immediate = TransformerPipeline(config=config_immediate)
            pipeline_immediate.transform(input_file, output_immediate)

            # Transform with Accumulation
            config_accumulation = TransformConfig(check_strategy='A', check_mode='accumulation')
            pipeline_accumulation = TransformerPipeline(config=config_accumulation)
            pipeline_accumulation.transform(input_file, output_accumulation)

            # Count an_assert calls
            code_immediate = output_immediate.read_text()
            code_accumulation = output_accumulation.read_text()

            count_immediate = code_immediate.count('an_assert')
            count_accumulation = code_accumulation.count('an_assert')

            assert count_accumulation < count_immediate, (
                f"Accumulation mode should have fewer an_assert calls than Immediate "
                f"(Immediate: {count_immediate}, Accumulation: {count_accumulation})"
            )

    def test_accumulation_complex_expression(self):
        """Accumulation mode should handle complex expressions correctly"""
        code = """
        int main() {
            int a = 5;
            int b = 10;
            int c = 15;
            int result = (a + b) * c - (b / a);
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='B', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_accumulation_multiple_returns(self):
        """Accumulation mode should handle multiple return statements"""
        code = """
        int max(int a, int b) {
            if (a > b) {
                return a;
            }
            return b;
        }

        int main() {
            int result = max(10, 20);
            return 0;
        }
        """

        exit_code, stdout, stderr = compile_and_run_test(code, check_strategy='A', check_mode='accumulation')
        assert exit_code == 0, f"Program failed with stderr: {stderr}"

    def test_all_four_combinations(self):
        """Test all four combinations of strategy and mode"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            arr[1] = 20;
            int sum = arr[0] + arr[1];
            return 0;
        }
        """

        # Config A + Immediate
        exit_a_imm, _, _ = compile_and_run_test(code, 'A', 'immediate')
        assert exit_a_imm == 0

        # Config A + Accumulation
        exit_a_acc, _, _ = compile_and_run_test(code, 'A', 'accumulation')
        assert exit_a_acc == 0

        # Config B + Immediate
        exit_b_imm, _, _ = compile_and_run_test(code, 'B', 'immediate')
        assert exit_b_imm == 0

        # Config B + Accumulation
        exit_b_acc, _, _ = compile_and_run_test(code, 'B', 'accumulation')
        assert exit_b_acc == 0

        # All should produce the same result
        assert exit_a_imm == exit_a_acc == exit_b_imm == exit_b_acc == 0
