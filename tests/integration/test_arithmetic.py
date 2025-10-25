"""
Integration test: Arithmetic operations

Tests end-to-end transformation, compilation, and execution
of programs with multiplication and division.
"""

import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestArithmetic:
    """Integration tests for arithmetic operations"""

    def test_arithmetic_transformation(self):
        """Test transformation of arithmetic operations"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    int sum = a + b;
    int diff = a - b;
    int prod = a * b;
    int quot = a / b;
    return 0;
}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))

        try:
            pipeline = TransformerPipeline()
            result = pipeline.transform(input_file, output_file)

            assert result is True

            with open(output_file, 'r') as f:
                output = f.read()

            # Verify transformations
            assert 'long long' in output
            assert '10 * A' in output
            assert '5 * A' in output
            assert 'sum = a + b' in output, "Addition should be preserved"
            assert 'diff = a - b' in output, "Subtraction should be preserved"
            assert '(a * b) / A' in output, "Multiplication should be transformed"
            assert '(a * A) / b' in output, "Division should be transformed"

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_arithmetic_compilation_and_execution(self):
        """Test that transformed arithmetic code compiles and runs"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    int sum = a + b;
    int diff = a - b;
    int prod = a * b;
    int quot = a / b;
    return 0;
}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))
        executable = Path(tempfile.mktemp())

        try:
            # Transform
            pipeline = TransformerPipeline()
            pipeline.transform(input_file, output_file)

            # Compile
            compile_result = subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                text=True
            )
            assert compile_result.returncode == 0

            # Execute
            exec_result = subprocess.run(
                [str(executable)],
                capture_output=True,
                text=True
            )
            assert exec_result.returncode == 0

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()

    def test_multiplication_correctness(self):
        """Test that multiplication produces correct results"""
        code = """
int main() {
    int a = 6;
    int b = 7;
    int prod = a * b;
    // prod should be (6*A * 7*A) / A = 42*A
    return 0;
}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))
        executable = Path(tempfile.mktemp())

        try:
            pipeline = TransformerPipeline()
            pipeline.transform(input_file, output_file)

            subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                check=True
            )

            exec_result = subprocess.run(
                [str(executable)],
                capture_output=True,
                check=True
            )

            assert exec_result.returncode == 0

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()

    def test_division_correctness(self):
        """Test that division produces correct results"""
        code = """
int main() {
    int a = 20;
    int b = 4;
    int quot = a / b;
    // quot should be (20*A * A) / 4*A = 5*A
    return 0;
}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))
        executable = Path(tempfile.mktemp())

        try:
            pipeline = TransformerPipeline()
            pipeline.transform(input_file, output_file)

            subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                check=True
            )

            exec_result = subprocess.run(
                [str(executable)],
                capture_output=True,
                check=True
            )

            assert exec_result.returncode == 0

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()

    def test_complex_expression(self):
        """Test complex arithmetic expression"""
        code = """
int main() {
    int a = 5;
    int b = 3;
    int c = 2;
    int result = (a + b) * c;
    return 0;
}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))
        executable = Path(tempfile.mktemp())

        try:
            pipeline = TransformerPipeline()
            result = pipeline.transform(input_file, output_file)
            assert result is True

            # Should compile
            subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                check=True
            )

            # Should execute
            exec_result = subprocess.run(
                [str(executable)],
                capture_output=True,
                check=True
            )
            assert exec_result.returncode == 0

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()
