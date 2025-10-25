"""
Integration test: Comparison operations

Tests end-to-end transformation, compilation, and execution
of programs with comparison operations.
"""

import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestComparison:
    """Integration tests for comparison operations"""

    def test_comparison_transformation(self):
        """Test transformation of comparison operations"""
        code = """
int main() {
    int a = 10;
    int b = 5;

    if (a > b) {
        int x = 1;
    }

    if (a == b) {
        int y = 2;
    }

    if (a != b) {
        int z = 3;
    }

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

            # Verify comparisons are preserved
            assert 'if (a > b)' in output
            assert 'if (a == b)' in output
            assert 'if (a != b)' in output

        finally:
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_comparison_compilation_and_execution(self):
        """Test that transformed comparison code compiles and runs"""
        code = """
int main() {
    int a = 10;
    int b = 5;

    if (a > b) {
        int x = 1;
    }

    if (a < b) {
        int y = 2;
    }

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

    def test_all_comparison_operators(self):
        """Test all comparison operators"""
        code = """
int main() {
    int a = 10;
    int b = 5;

    if (a == b) { int x1 = 1; }
    if (a != b) { int x2 = 1; }
    if (a < b) { int x3 = 1; }
    if (a > b) { int x4 = 1; }
    if (a <= b) { int x5 = 1; }
    if (a >= b) { int x6 = 1; }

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

    def test_comparison_in_while_loop(self):
        """Test comparison in while loop"""
        code = """
int main() {
    int i = 0;
    int sum = 0;

    while (i < 5) {
        sum = sum + i;
        i = i + 1;
    }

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
                timeout=5,  # Prevent infinite loops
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

    def test_nested_if_statements(self):
        """Test nested if statements with comparisons"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    int c = 3;

    if (a > b) {
        if (b > c) {
            int result = 1;
        }
    }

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
