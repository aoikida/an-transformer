"""
Test Helper Functions

Utility functions for testing AN-encoding transformations.
"""

import subprocess
import tempfile
from pathlib import Path
from typing import Tuple

from an_transformer.pipeline import TransformerPipeline


def compile_and_run_test(
    input_code: str,
    expected_exit_code: int = 0,
    compile_only: bool = False,
    gcc_args: list[str] = None
) -> Tuple[bool, str, str]:
    """
    Compile and run transformed C code

    Args:
        input_code: C source code to transform and test
        expected_exit_code: Expected exit code (0 for success, 142 for AN-error)
        compile_only: If True, only compile without running
        gcc_args: Additional GCC arguments

    Returns:
        Tuple of (success, stdout, stderr)
    """
    gcc_args = gcc_args or []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)

        # Create input file
        input_file = tmpdir_path / "test.c"
        input_file.write_text(input_code)

        # Transform
        output_file = tmpdir_path / "test_encoded.c"
        pipeline = TransformerPipeline()

        try:
            success = pipeline.transform(input_file, output_file)
            if not success:
                return False, "", "Transformation failed"
        except Exception as e:
            return False, "", f"Transformation error: {e}"

        # Compile
        binary_file = tmpdir_path / "test_binary"
        compile_cmd = ["gcc", str(output_file), "-o", str(binary_file)] + gcc_args

        try:
            result = subprocess.run(
                compile_cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return False, result.stdout, f"Compilation failed:\n{result.stderr}"

            if compile_only:
                return True, "Compilation successful", ""

        except subprocess.TimeoutExpired:
            return False, "", "Compilation timeout"
        except Exception as e:
            return False, "", f"Compilation error: {e}"

        # Run
        try:
            result = subprocess.run(
                [str(binary_file)],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == expected_exit_code:
                return True, result.stdout, result.stderr
            else:
                return False, result.stdout, f"Exit code mismatch: expected {expected_exit_code}, got {result.returncode}"

        except subprocess.TimeoutExpired:
            return False, "", "Execution timeout"
        except Exception as e:
            return False, "", f"Execution error: {e}"


def assert_transformation(
    input_code: str,
    expected_patterns: list[str],
    not_expected_patterns: list[str] = None
) -> str:
    """
    Assert that transformation produces expected code patterns

    Args:
        input_code: C source code to transform
        expected_patterns: List of strings that should appear in output
        not_expected_patterns: List of strings that should NOT appear in output

    Returns:
        Transformed code

    Raises:
        AssertionError: If expected patterns are not found or unexpected patterns are found
    """
    not_expected_patterns = not_expected_patterns or []

    pipeline = TransformerPipeline()

    try:
        transformed = pipeline.transform_string(input_code)
    except Exception as e:
        raise AssertionError(f"Transformation failed: {e}")

    # Check expected patterns
    for pattern in expected_patterns:
        if pattern not in transformed:
            raise AssertionError(
                f"Expected pattern not found in transformed code: '{pattern}'\n"
                f"Transformed code:\n{transformed}"
            )

    # Check unexpected patterns
    for pattern in not_expected_patterns:
        if pattern in transformed:
            raise AssertionError(
                f"Unexpected pattern found in transformed code: '{pattern}'\n"
                f"Transformed code:\n{transformed}"
            )

    return transformed


def inject_bit_flip(value: int, bit_position: int) -> int:
    """
    Inject a bit flip at specified position

    Args:
        value: Original value
        bit_position: Bit position to flip (0-based from right)

    Returns:
        Value with flipped bit
    """
    return value ^ (1 << bit_position)


def create_test_file(code: str, filename: str = "test.c") -> Path:
    """
    Create a temporary test file

    Args:
        code: C source code
        filename: Name of the file

    Returns:
        Path to created file
    """
    tmpdir = Path(tempfile.mkdtemp())
    test_file = tmpdir / filename
    test_file.write_text(code)
    return test_file


def cleanup_test_file(file_path: Path) -> None:
    """
    Clean up test file and its parent directory

    Args:
        file_path: Path to test file
    """
    if file_path.exists():
        tmpdir = file_path.parent
        file_path.unlink()
        if tmpdir.exists() and tmpdir.is_dir():
            tmpdir.rmdir()
