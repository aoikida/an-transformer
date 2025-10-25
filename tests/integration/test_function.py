"""
Integration test: User-defined functions

Tests end-to-end transformation, compilation, and execution
of programs with user-defined functions.
"""

import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestFunction:
    """Integration tests for user-defined functions"""

    def test_function_transformation(self):
        """Test transformation of user-defined functions"""
        code = """
int add(int a, int b) {
    return a + b;
}

int multiply(int x, int y) {
    return x * y;
}

int main() {
    int result1 = add(5, 3);
    int result2 = multiply(4, 6);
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

            # Verify function parameter types are converted
            assert 'long long add(long long a, long long b)' in output
            assert 'long long multiply(long long x, long long y)' in output

            # Verify function bodies
            assert 'return a + b' in output, "Addition in function should be preserved"
            assert 'return (x * y) / A' in output, "Multiplication in function should be transformed"

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_function_compilation_and_execution(self):
        """Test that transformed function code compiles and runs"""
        code = """
int add(int a, int b) {
    return a + b;
}

int multiply(int x, int y) {
    return x * y;
}

int main() {
    int result1 = add(5, 3);
    int result2 = multiply(4, 6);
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
            assert compile_result.returncode == 0, f"Compilation failed: {compile_result.stderr}"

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

    def test_recursive_function(self):
        """Test recursive function transformation"""
        code = """
int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main() {
    int result = factorial(5);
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

            # Compile
            subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                check=True
            )

            # Execute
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

    def test_function_with_multiple_parameters(self):
        """Test function with multiple parameters"""
        code = """
int calculate(int a, int b, int c) {
    int temp = a + b;
    int result = temp * c;
    return result;
}

int main() {
    int x = calculate(2, 3, 4);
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

    def test_function_with_no_parameters(self):
        """Test function with no parameters"""
        code = """
int get_constant() {
    return 42;
}

int main() {
    int x = get_constant();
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

            with open(output_file, 'r') as f:
                output = f.read()

            # Function should return encoded constant
            assert '42 * A' in output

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
