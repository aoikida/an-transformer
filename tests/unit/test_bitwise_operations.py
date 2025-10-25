"""
Unit tests for bitwise operations support (Phase 2 - Stage 3)

Tests the decode-operate-encode pattern for bitwise operations.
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
from an_transformer.code_generator import CodeGenerator


class TestBitwiseOperations:
    """Test cases for bitwise operation transformations"""

    def test_bitwise_and(self):
        """Test bitwise AND operation"""
        code = """
        int main() {
            int a = 12;
            int b = 10;
            int c = a & b;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have decode-operate-encode pattern
        assert "long long c = ((a / A) & (b / A)) * A" in output or \
               "long long c = (a / A & b / A) * A" in output

    def test_bitwise_or(self):
        """Test bitwise OR operation"""
        code = """
        int main() {
            int a = 12;
            int b = 10;
            int c = a | b;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have decode-operate-encode pattern
        assert "/ A" in output and "| " in output and "* A" in output

    def test_bitwise_xor(self):
        """Test bitwise XOR operation"""
        code = """
        int main() {
            int a = 12;
            int b = 10;
            int c = a ^ b;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have decode-operate-encode pattern
        assert "/ A" in output and "^ " in output and "* A" in output

    def test_bitwise_not(self):
        """Test bitwise NOT operation"""
        code = """
        int main() {
            int a = 12;
            int b = ~a;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have decode-operate-encode pattern
        assert "~" in output and "/ A" in output and "* A" in output

    def test_left_shift(self):
        """Test left shift operation"""
        code = """
        int main() {
            int a = 5;
            int c = a << 2;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should decode left operand, but NOT decode shift amount
        # Pattern: ((a / A) << 2) * A
        assert "<<" in output
        assert "/ A" in output
        assert "* A" in output
        # Shift amount should remain as constant
        assert "2" in output

    def test_right_shift(self):
        """Test right shift operation"""
        code = """
        int main() {
            int a = 20;
            int c = a >> 2;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should decode left operand, but NOT decode shift amount
        assert ">>" in output
        assert "/ A" in output
        assert "* A" in output

    def test_combined_bitwise_operations(self):
        """Test combined bitwise operations"""
        code = """
        int main() {
            int a = 15;
            int b = 7;
            int c = (a & b) | (a ^ b);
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have multiple decode-operate-encode patterns
        assert "&" in output
        assert "|" in output
        assert "^" in output
        assert "/ A" in output
        assert "* A" in output

    def test_bitwise_with_variables(self):
        """Test bitwise operations with variables (not constants)"""
        code = """
        int main() {
            int x = 10;
            int y = 5;
            int z = x & y;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should transform bitwise operation
        assert "/ A" in output
        assert "&" in output
        assert "* A" in output

    def test_bitwise_in_expression(self):
        """Test bitwise operation within larger expression"""
        code = """
        int main() {
            int a = 8;
            int b = 4;
            int c = 2;
            int result = (a & b) + c;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have bitwise decode-encode and addition
        assert "&" in output
        assert "+" in output
        assert "/ A" in output

    def test_shift_with_variable_amount(self):
        """Test shift with variable shift amount"""
        code = """
        int main() {
            int a = 8;
            int shift = 2;
            int result = a << shift;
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

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Shift amount should still not be decoded (even if variable)
        assert "<<" in output
        assert "/ A" in output
