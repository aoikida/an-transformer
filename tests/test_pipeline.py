"""
Unit tests for TransformerPipeline
"""

import sys
sys.path.insert(0, 'pycparser')

from pathlib import Path
import tempfile
from an_transformer.pipeline import TransformerPipeline, TransformConfig
from an_transformer.preprocessor import PreprocessorConfig


class TestTransformerPipeline:
    """Test cases for TransformerPipeline"""

    def test_init_default_config(self):
        """Test pipeline initialization with default config"""
        pipeline = TransformerPipeline()
        assert pipeline is not None
        assert pipeline.config is not None
        assert pipeline.config.encoding_constant == 58659
        assert pipeline.config.enable_checks is True
        assert pipeline.symbol_table is not None

    def test_init_custom_config(self):
        """Test pipeline initialization with custom config"""
        config = TransformConfig(
            encoding_constant=12345,
            enable_checks=False
        )
        pipeline = TransformerPipeline(config)
        assert pipeline.config.encoding_constant == 12345
        assert pipeline.config.enable_checks is False

    def test_pipeline_components_initialized(self):
        """Test that all pipeline components are initialized"""
        pipeline = TransformerPipeline()
        assert pipeline.preprocessor is not None
        assert pipeline.parser is not None
        assert pipeline.type_converter is not None
        assert pipeline.value_encoder is not None
        assert pipeline.operation_encoder is not None
        assert pipeline.check_inserter is not None
        assert pipeline.code_generator is not None

    def test_transform_simple_file(self):
        """Test transforming a simple C file"""
        # Create input file
        code = """
int main() {
    int x = 5;
    int y = 3;
    int z = x + y;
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
            assert output_file.exists()

            # Read and verify output
            with open(output_file, 'r') as f:
                output = f.read()

            # Should contain helper functions
            assert 'an_assert' in output
            assert '#define A 58659' in output

            # Should contain transformed types
            assert 'long long' in output

            # Should contain encoded constants
            assert '58659' in output

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_transform_with_functions(self):
        """Test transforming file with user-defined functions"""
        code = """
int add(int a, int b) {
    return a + b;
}

int main() {
    int x = add(5, 3);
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
            assert output_file.exists()

            # Read and verify output
            with open(output_file, 'r') as f:
                output = f.read()

            # Should contain transformed function
            assert 'long long add' in output
            assert 'long long a' in output
            assert 'long long b' in output

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_transform_with_arithmetic(self):
        """Test transforming file with arithmetic operations"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    int mul = a * b;
    int div = a / b;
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
            assert output_file.exists()

            # Read and verify output
            with open(output_file, 'r') as f:
                output = f.read()

            # Should contain encoded constants using A
            assert '10 * A' in output or '(10 * A)' in output
            assert '5 * A' in output or '(5 * A)' in output

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_transform_string(self):
        """Test transforming code string directly"""
        code = """
int main() {
    int x = 5;
    return 0;
}
"""
        pipeline = TransformerPipeline()
        output = pipeline.transform_string(code)

        # Should contain helper functions
        assert 'an_assert' in output

        # Should contain transformed code
        assert 'long long' in output
        assert '58659' in output

    def test_transform_with_checks_disabled(self):
        """Test transformation with checks disabled"""
        code = """
int main() {
    int x = 5;
    return 0;
}
"""
        config = TransformConfig(enable_checks=False)
        pipeline = TransformerPipeline(config)
        output = pipeline.transform_string(code)

        # Should still contain helper functions
        assert 'an_assert' in output

        # Should contain transformed code
        assert 'long long' in output

    def test_transform_comparison_operations(self):
        """Test transforming file with comparison operations"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    if (a > b) {
        return 1;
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
            assert output_file.exists()

            # Read and verify output
            with open(output_file, 'r') as f:
                output = f.read()

            # Should contain comparison
            assert '>' in output
            assert 'if' in output

        finally:
            # Clean up
            if input_file.exists():
                input_file.unlink()
            if output_file.exists():
                output_file.unlink()

    def test_transform_invalid_file(self):
        """Test transformation with non-existent file"""
        pipeline = TransformerPipeline()
        input_file = Path('/nonexistent/file.c')
        output_file = Path('/tmp/output.c')

        result = pipeline.transform(input_file, output_file)
        assert result is False

    def test_symbol_table_shared(self):
        """Test that symbol table is shared across components"""
        pipeline = TransformerPipeline()

        # All components should share the same symbol table
        assert pipeline.type_converter.symbol_table is pipeline.symbol_table
        assert pipeline.value_encoder.symbol_table is pipeline.symbol_table
        assert pipeline.operation_encoder.symbol_table is pipeline.symbol_table
        assert pipeline.check_inserter.symbol_table is pipeline.symbol_table

    def test_custom_preprocessor_config(self):
        """Test pipeline with custom preprocessor config"""
        prep_config = PreprocessorConfig(cpp_path="gcc")
        config = TransformConfig(preprocessor_config=prep_config)
        pipeline = TransformerPipeline(config)

        assert pipeline.preprocessor.config.cpp_path == "gcc"
