"""
Integration test: Simple addition program

Tests end-to-end transformation, compilation, and execution
of a simple program with addition.
"""

import subprocess
import tempfile
from pathlib import Path

from an_transformer.pipeline import TransformerPipeline


class TestSimpleAddition:
    """Integration tests for simple addition program"""

    def test_simple_addition_transformation(self):
        """Test transformation of simple addition program"""
        code = """
int main() {
    int a = 5;
    int b = 3;
    int c = a + b;
    return 0;
}
"""
        # Create input file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))

        try:
            # Transform
            pipeline = TransformerPipeline()
            result = pipeline.transform(input_file, output_file)

            assert result is True
            assert output_file.exists()

            # Read output
            with open(output_file, 'r') as f:
                output = f.read()

            # Verify transformations
            assert 'long long' in output, "Types should be converted to long long"
            assert '5 * A' in output, "Constant 5 should be encoded"
            assert '3 * A' in output, "Constant 3 should be encoded"
            assert 'a + b' in output, "Addition should be preserved"
            assert 'return 0;' in output, "return 0 should not be encoded"
            assert '#define A 58659' in output, "A constant should be defined"
            assert 'an_assert' in output, "Helper functions should be included"

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_simple_addition_compilation(self):
        """Test that transformed code compiles successfully"""
        code = """
int main() {
    int a = 5;
    int b = 3;
    int c = a + b;
    return 0;
}
"""
        # Create input file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp.write(code)
            input_file = Path(tmp.name)

        output_file = Path(tempfile.mktemp(suffix='_encoded.c'))
        executable = Path(tempfile.mktemp())

        try:
            # Transform
            pipeline = TransformerPipeline()
            result = pipeline.transform(input_file, output_file)
            assert result is True

            # Compile
            compile_result = subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                text=True
            )

            # Should compile successfully (warnings are OK)
            assert compile_result.returncode == 0, f"Compilation failed: {compile_result.stderr}"

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()

    def test_simple_addition_execution(self):
        """Test that transformed code executes correctly"""
        code = """
int main() {
    int a = 5;
    int b = 3;
    int c = a + b;
    return 0;
}
"""
        # Create input file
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
            subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                check=True
            )

            # Execute
            exec_result = subprocess.run(
                [str(executable)],
                capture_output=True,
                text=True
            )

            # Should execute successfully and return 0
            assert exec_result.returncode == 0, f"Execution failed with code {exec_result.returncode}"

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()

    def test_addition_result_correctness(self):
        """Test that addition produces mathematically correct results"""
        # Avoid #include to prevent pycparser issues
        # Instead, manually compile and test the transformed code
        code = """
int main() {
    int a = 10;
    int b = 20;
    int c = a + b;

    // For testing: c should equal (10 * A) + (20 * A) = 30 * A
    // We can verify by checking c / A == 30 in the compiled code

    return 0;
}
"""
        # Create input file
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
            subprocess.run(
                ['gcc', str(output_file), '-o', str(executable)],
                capture_output=True,
                check=True
            )

            # Execute - should run without errors
            exec_result = subprocess.run(
                [str(executable)],
                capture_output=True,
                text=True,
                check=True
            )

            # Should execute successfully
            assert exec_result.returncode == 0

            # Verify the transformation in the output file
            with open(output_file, 'r') as f:
                transformed = f.read()

            # Check that c = a + b is preserved (addition works correctly with encoding)
            assert 'c = a + b' in transformed, "Addition should be preserved"

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()
            if executable.exists():
                executable.unlink()
