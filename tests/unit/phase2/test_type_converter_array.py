"""
Unit tests for TypeConverter array type conversion

Tests array element type conversion.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / 'pycparser'))

from pycparser import c_parser
from an_transformer.symbol_table import SymbolTable, TypeKind
from an_transformer.type_converter import TypeConverter
from an_transformer.code_generator import CodeGenerator


class TestTypeConverterArray:
    """Test cases for TypeConverter array support"""

    def test_simple_1d_array_type_conversion(self):
        """Test converting simple 1D array element type"""
        code = """
        int arr[10];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Generate code to check conversion
        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long arr[10]" in output

    def test_2d_array_type_conversion(self):
        """Test converting 2D array element type"""
        code = """
        int matrix[3][4];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long matrix[3][4]" in output

    def test_3d_array_type_conversion(self):
        """Test converting 3D array element type"""
        code = """
        int tensor[2][3][4];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long tensor[2][3][4]" in output

    def test_char_array_conversion(self):
        """Test converting char array to int array"""
        code = """
        char str[20];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "int str[20]" in output

    def test_long_long_array_no_conversion(self):
        """Test that long long arrays stay as long long"""
        code = """
        long long numbers[5];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long numbers[5]" in output

    def test_unsigned_int_array_conversion(self):
        """Test converting unsigned int array"""
        code = """
        unsigned int values[8];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "unsigned long long values[8]" in output

    def test_array_symbol_table_entry(self):
        """Test that array is correctly registered in symbol table"""
        code = """
        int arr[10];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        assert "arr" in symbol_table
        arr_symbol = symbol_table.get_symbol("arr")
        assert arr_symbol.is_array is True
        assert arr_symbol.array_dimensions == [10]
        assert arr_symbol.element_type == "int"
        assert arr_symbol.element_encoded_type == "long long"
        assert arr_symbol.original_type == TypeKind.INT
        assert arr_symbol.encoded_type == TypeKind.LONG_LONG

    def test_function_with_array_parameter(self):
        """Test converting function with array parameter"""
        code = """
        void process(int data[10]) {
            data[0] = 1;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "void process(long long data[10])" in output

    def test_function_with_2d_array_parameter(self):
        """Test converting function with 2D array parameter"""
        code = """
        void multiply(int matrix[3][3]) {
            matrix[0][0] = 0;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "void multiply(long long matrix[3][3])" in output

    def test_multiple_arrays_different_types(self):
        """Test converting multiple arrays of different types"""
        code = """
        int arr1[5];
        char arr2[10];
        long long arr3[15];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long arr1[5]" in output
        assert "int arr2[10]" in output
        assert "long long arr3[15]" in output

    def test_short_array_conversion(self):
        """Test converting short array to int array"""
        code = """
        short values[15];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "int values[15]" in output

    def test_unsigned_char_array_conversion(self):
        """Test converting unsigned char array"""
        code = """
        unsigned char buffer[256];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "unsigned int buffer[256]" in output

    def test_long_array_conversion(self):
        """Test converting long array to long long"""
        code = """
        long data[20];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long data[20]" in output

    def test_array_and_regular_variable_together(self):
        """Test converting both array and regular variable in same code"""
        code = """
        int x;
        int arr[10];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "long long x" in output
        assert "long long arr[10]" in output

    def test_array_parameter_symbol_table(self):
        """Test that array parameters are marked as function params in symbol table"""
        code = """
        void foo(int arr[5]) {
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        assert "arr" in symbol_table
        arr_symbol = symbol_table.get_symbol("arr")
        assert arr_symbol.is_function_param is True
        assert arr_symbol.is_array is True
        assert arr_symbol.array_dimensions == [5]
