"""
Unit tests for Preprocessor
"""

import pytest
import tempfile
from pathlib import Path
from an_transformer.preprocessor import Preprocessor, PreprocessorConfig, PreprocessorError


class TestPreprocessor:
    """Test cases for Preprocessor"""

    def test_init_default_config(self):
        """Test initialization with default config"""
        preprocessor = Preprocessor()
        assert preprocessor.config.cpp_path == "gcc"
        assert preprocessor.config.cpp_args == []

    def test_init_custom_config(self):
        """Test initialization with custom config"""
        config = PreprocessorConfig(
            cpp_path="/usr/bin/cpp",
            cpp_args=["-DTEST"]
        )
        preprocessor = Preprocessor(config)
        assert preprocessor.config.cpp_path == "/usr/bin/cpp"
        assert "-DTEST" in preprocessor.config.cpp_args

    def test_preprocess_simple_file(self):
        """Test preprocessing a simple C file"""
        # Create temporary input file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=".c",
            delete=False
        ) as f:
            f.write("int main() { return 0; }\n")
            input_path = Path(f.name)

        output_path = None
        try:
            preprocessor = Preprocessor()
            output_path = preprocessor.preprocess(input_path)

            # Verify output file exists
            assert output_path.exists()

            # Read and verify content
            with open(output_path, 'r') as f:
                content = f.read()
                assert "int main" in content
                assert "return 0" in content

        finally:
            # Clean up
            if input_path.exists():
                input_path.unlink()
            if output_path is not None and output_path.exists():
                output_path.unlink()

    def test_preprocess_with_define(self):
        """Test preprocessing with macro definition"""
        # Create temporary input file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=".c",
            delete=False
        ) as f:
            f.write("#define VALUE 42\nint x = VALUE;\n")
            input_path = Path(f.name)

        output_path = None
        try:
            preprocessor = Preprocessor()
            output_path = preprocessor.preprocess(input_path)

            # Read and verify content
            with open(output_path, 'r') as f:
                content = f.read()
                # After preprocessing, VALUE should be replaced with 42
                assert "42" in content

        finally:
            # Clean up
            if input_path.exists():
                input_path.unlink()
            if output_path is not None and output_path.exists():
                output_path.unlink()

    def test_preprocess_nonexistent_file(self):
        """Test preprocessing nonexistent file raises error"""
        preprocessor = Preprocessor()
        with pytest.raises(PreprocessorError, match="not found"):
            preprocessor.preprocess(Path("/nonexistent/file.c"))

    def test_preprocess_string(self):
        """Test preprocessing from string"""
        code = "#define VALUE 100\nint x = VALUE;"
        preprocessor = Preprocessor()

        result = preprocessor.preprocess_string(code)

        # VALUE should be expanded to 100
        assert "100" in result
        assert "int x" in result

    def test_preprocess_with_output_file(self):
        """Test preprocessing with specified output file"""
        # Create temporary input file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=".c",
            delete=False
        ) as f:
            f.write("int main() { return 0; }\n")
            input_path = Path(f.name)

        # Create temporary output file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=".i",
            delete=False
        ) as f:
            output_path = Path(f.name)

        try:
            preprocessor = Preprocessor()
            result_path = preprocessor.preprocess(input_path, output_path)

            # Should return the same output path
            assert result_path == output_path
            assert output_path.exists()

            # Verify content
            with open(output_path, 'r') as f:
                content = f.read()
                assert "int main" in content

        finally:
            # Clean up
            if input_path.exists():
                input_path.unlink()
            if output_path is not None and output_path.exists():
                output_path.unlink()

    def test_preprocess_with_custom_args(self):
        """Test preprocessing with custom arguments"""
        code = "#ifdef TEST\nint x = 1;\n#else\nint x = 0;\n#endif"

        config = PreprocessorConfig(cpp_args=["-DTEST"])
        preprocessor = Preprocessor(config)

        result = preprocessor.preprocess_string(code)

        # TEST is defined, so x should be 1
        assert "int x = 1" in result
        assert "int x = 0" not in result
