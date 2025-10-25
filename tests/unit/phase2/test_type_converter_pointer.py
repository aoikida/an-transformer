"""
Unit tests for TypeConverter with pointer support (Phase 2)

Tests pointer type conversion functionality.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / 'pycparser'))

from pycparser import c_parser, c_generator
from an_transformer.symbol_table import SymbolTable, TypeKind
from an_transformer.type_converter import TypeConverter


class TestTypeConverterPointer:
    """Test cases for TypeConverter with pointers"""

    def test_simple_pointer_type_conversion(self):
        """Test converting int *p to long long *p"""
        code = """
        int x = 10;
        int *p = &x;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Generate code to verify transformation
        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should convert int *p to long long *p
        assert "long long *p" in output
        assert "long long x" in output

    def test_pointer_symbol_table_entry(self):
        """Test that pointer is correctly registered in symbol table"""
        code = """
        int *p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True
        assert p_symbol.pointer_level == 1
        assert p_symbol.pointed_type == "int"
        assert p_symbol.pointed_encoded_type == "long long"

    def test_pointer_to_char_conversion(self):
        """Test char *p to int *p conversion"""
        code = """
        char *p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        assert "int *p" in output

    def test_pointer_to_long_long_no_conversion(self):
        """Test long long *p stays as long long *p"""
        code = """
        long long *p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        assert "long long *p" in output

    def test_function_with_pointer_parameters(self):
        """Test function with pointer parameters"""
        code = """
        void swap(int *a, int *b) {
            int temp = *a;
            *a = *b;
            *b = temp;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Parameters should be converted
        assert "long long *a" in output
        assert "long long *b" in output

        # Check symbol table
        assert "a" in symbol_table
        assert "b" in symbol_table
        assert symbol_table.get_symbol("a").is_pointer is True
        assert symbol_table.get_symbol("a").is_function_param is True
        assert symbol_table.get_symbol("b").is_pointer is True
        assert symbol_table.get_symbol("b").is_function_param is True

    def test_multiple_pointers_different_types(self):
        """Test multiple pointers with different types"""
        code = """
        int *p;
        char *q;
        long long *r;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        assert "long long *p" in output
        assert "int *q" in output
        assert "long long *r" in output

    def test_pointer_with_initialization(self):
        """Test pointer with initialization expression"""
        code = """
        int x = 5;
        int *p = &x;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        assert "long long *p" in output
        assert "&x" in output

    def test_unsigned_int_pointer(self):
        """Test unsigned int pointer conversion"""
        code = """
        unsigned int *p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        assert "unsigned long long *p" in output

    def test_pointer_and_regular_variable_together(self):
        """Test pointer and regular variable in same code"""
        code = """
        int x = 10;
        int *p = &x;
        int y = 20;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check both are in symbol table
        assert "x" in symbol_table
        assert "p" in symbol_table
        assert "y" in symbol_table

        # Check types
        assert symbol_table.get_symbol("x").is_pointer is False
        assert symbol_table.get_symbol("p").is_pointer is True
        assert symbol_table.get_symbol("y").is_pointer is False
