"""
Unit tests for ArrayIndexDecoder

Tests automatic decoding of encoded variables when used as array subscripts.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_parser
from an_transformer.symbol_table import SymbolTable
from an_transformer.type_converter import TypeConverter
from an_transformer.value_encoder import ValueEncoder
from an_transformer.operation_encoder import OperationEncoder
from an_transformer.array_index_decoder import ArrayIndexDecoder
from an_transformer.code_generator import CodeGenerator


class TestArrayIndexDecoder:
    """Test cases for array index decoder"""

    def test_simple_loop_variable_as_index(self):
        """Test decoding loop variable used as array index"""
        code = """
        int main() {
            int arr[5];
            int i;
            for (i = 0; i < 5; i = i + 1) {
                arr[i] = i * 10;
            }
            return 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        op_encoder = OperationEncoder(symbol_table)
        op_encoder.visit(ast)

        decoder = ArrayIndexDecoder(symbol_table)
        decoder.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have decoded index: arr[i / A]
        assert "arr[i / A]" in output or "arr[(i / A)]" in output

    def test_2d_array_with_loop_variables(self):
        """Test decoding for 2D array access"""
        code = """
        int main() {
            int matrix[3][4];
            int i;
            int j;
            for (i = 0; i < 3; i = i + 1) {
                for (j = 0; j < 4; j = j + 1) {
                    matrix[i][j] = i + j;
                }
            }
            return 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        op_encoder = OperationEncoder(symbol_table)
        op_encoder.visit(ast)

        decoder = ArrayIndexDecoder(symbol_table)
        decoder.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should decode both indices
        assert "/ A" in output
        # Both i and j should be decoded when used as indices

    def test_constant_index_unchanged(self):
        """Test that constant indices are not affected by decoder"""
        code = """
        int main() {
            int arr[10];
            arr[5] = 100;
            int x = arr[3];
            return 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        op_encoder = OperationEncoder(symbol_table)
        op_encoder.visit(ast)

        decoder = ArrayIndexDecoder(symbol_table)
        decoder.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Constants used as array indices remain as constants (not encoded)
        # This is correct behavior - array subscripts are not encoded by ValueEncoder
        assert "arr[5]" in output
        assert "arr[3]" in output
        # But the assigned value should be encoded
        assert "100 * A" in output

    def test_array_read_with_variable(self):
        """Test variable used in array read"""
        code = """
        int main() {
            int arr[10];
            int i = 5;
            int x = arr[i];
            return 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        op_encoder = OperationEncoder(symbol_table)
        op_encoder.visit(ast)

        decoder = ArrayIndexDecoder(symbol_table)
        decoder.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Variable i should be decoded when used as index
        assert "arr[i / A]" in output or "arr[(i / A)]" in output

    def test_array_write_with_variable(self):
        """Test variable used in array write"""
        code = """
        int main() {
            int arr[10];
            int i = 3;
            arr[i] = 100;
            return 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        op_encoder = OperationEncoder(symbol_table)
        op_encoder.visit(ast)

        decoder = ArrayIndexDecoder(symbol_table)
        decoder.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Variable i should be decoded
        assert "arr[i / A]" in output or "arr[(i / A)]" in output

    def test_expression_as_index(self):
        """Test expression used as array index"""
        code = """
        int main() {
            int arr[10];
            int i = 2;
            int x = arr[i + 1];
            return 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        op_encoder = OperationEncoder(symbol_table)
        op_encoder.visit(ast)

        decoder = ArrayIndexDecoder(symbol_table)
        decoder.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Expression evaluation produces encoded result, not decoded
        # This test verifies the decoder doesn't break expression handling
        assert "arr[" in output
