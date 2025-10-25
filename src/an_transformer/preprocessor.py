"""
Preprocessor

Wrapper for C preprocessor (cpp) to expand macros and includes.
pycparser requires preprocessed C code.
"""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import tempfile


@dataclass
class PreprocessorConfig:
    """Configuration for C preprocessor"""
    cpp_path: str = "gcc"  # Path to C compiler (gcc or clang)
    cpp_args: list[str] = field(default_factory=list)  # Additional arguments
    fake_libc_include: Optional[Path] = None  # Path to fake libc includes


class PreprocessorError(Exception):
    """Raised when preprocessing fails"""
    pass


class Preprocessor:
    """
    Wrapper for C preprocessor

    Uses cpp to expand macros and process includes before parsing with pycparser.
    """

    def __init__(self, config: Optional[PreprocessorConfig] = None):
        """
        Initialize preprocessor

        Args:
            config: Preprocessor configuration
        """
        self.config = config or PreprocessorConfig()

    def preprocess(self, input_file: Path, output_file: Optional[Path] = None) -> Path:
        """
        Preprocess a C source file

        Args:
            input_file: Path to input C file
            output_file: Path to output file (optional, creates temp file if None)

        Returns:
            Path to preprocessed file

        Raises:
            PreprocessorError: If preprocessing fails
        """
        if not input_file.exists():
            raise PreprocessorError(f"Input file not found: {input_file}")

        # Create output file if not provided
        if output_file is None:
            # Create temporary file
            fd, temp_path = tempfile.mkstemp(suffix=".i", prefix="preprocessed_")
            import os
            os.close(fd)
            output_file = Path(temp_path)

        # Build preprocessing command
        # Use clang/gcc -E for preprocessing
        cmd = [self.config.cpp_path]

        # Add additional arguments first (like -D defines)
        cmd.extend(self.config.cpp_args)

        # Add fake libc include path if provided
        if self.config.fake_libc_include:
            cmd.extend(["-I", str(self.config.fake_libc_include)])

        # Add -E flag for preprocessing only
        cmd.append("-E")

        # Add input file
        cmd.append(str(input_file))

        # Add output file
        cmd.extend(["-o", str(output_file)])

        # Run preprocessor
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                shell=False  # Security: avoid shell injection
            )
        except subprocess.CalledProcessError as e:
            raise PreprocessorError(
                f"Preprocessing failed for {input_file}:\n"
                f"Command: {' '.join(cmd)}\n"
                f"Error: {e.stderr}"
            ) from e
        except FileNotFoundError as e:
            raise PreprocessorError(
                f"Preprocessor not found: {self.config.cpp_path}\n"
                "Please ensure gcc or clang is installed."
            ) from e

        # Verify output file was created
        if not output_file.exists():
            raise PreprocessorError(
                f"Preprocessing succeeded but output file not created: {output_file}"
            )

        return output_file

    def preprocess_string(self, code: str) -> str:
        """
        Preprocess C code from string

        Args:
            code: C source code as string

        Returns:
            Preprocessed C code

        Raises:
            PreprocessorError: If preprocessing fails
        """
        # Create temporary input file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=".c",
            delete=False
        ) as f:
            f.write(code)
            input_path = Path(f.name)

        output_path = None
        try:
            # Preprocess
            output_path = self.preprocess(input_path)

            # Read preprocessed output
            with open(output_path, 'r') as f:
                preprocessed_code = f.read()

            return preprocessed_code
        finally:
            # Clean up temporary files
            if input_path.exists():
                input_path.unlink()
            if output_path is not None and output_path.exists():
                output_path.unlink()
