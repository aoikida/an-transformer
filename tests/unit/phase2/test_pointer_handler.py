"""
Unit tests for PointerHandler

Tests pointer declaration detection and symbol table registration.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / 'pycparser'))

from pycparser import c_parser
from an_transformer.symbol_table import SymbolTable, TypeKind
from an_transformer.pointer_handler import PointerHandler


class TestPointerHandler:
    """Test cases for PointerHandler"""

    def test_simple_pointer_declaration(self):
        """Test detecting a simple pointer declaration"""
        code = """
        int x = 10;
        int *p = &x;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        # Check that pointer was registered
        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol is not None
        assert p_symbol.is_pointer is True
        assert p_symbol.pointer_level == 1
        assert p_symbol.pointed_type == "int"
        assert p_symbol.pointed_encoded_type == "long long"

    def test_pointer_to_long_long(self):
        """Test pointer to long long type"""
        code = """
        long long x;
        long long *p = &x;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True
        assert p_symbol.pointed_type == "long long"
        assert p_symbol.pointed_encoded_type == "long long"

    def test_pointer_to_char(self):
        """Test pointer to char type"""
        code = """
        char c = 'a';
        char *p = &c;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True
        assert p_symbol.pointed_type == "char"
        assert p_symbol.pointed_encoded_type == "int"

    def test_pointer_to_unsigned_int(self):
        """Test pointer to unsigned int"""
        code = """
        unsigned int x = 10;
        unsigned int *p = &x;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True
        assert p_symbol.pointed_type == "unsigned int"
        assert p_symbol.pointed_encoded_type == "unsigned long long"

    def test_null_pointer_initialization(self):
        """Test pointer initialized to NULL"""
        code = """
        int *p = 0;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True
        assert p_symbol.pointer_level == 1

    def test_pointer_without_initialization(self):
        """Test pointer declaration without initialization"""
        code = """
        int *p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True

    def test_multiple_pointers(self):
        """Test multiple pointer declarations"""
        code = """
        int x = 1, y = 2;
        int *p = &x;
        int *q = &y;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        assert "q" in symbol_table
        assert symbol_table.get_symbol("p").is_pointer is True
        assert symbol_table.get_symbol("q").is_pointer is True

    def test_double_pointer_raises_error(self):
        """Test that double pointers raise NotImplementedError"""
        code = """
        int **pp;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)

        with pytest.raises(NotImplementedError, match="Multi-level pointers"):
            handler.visit(ast)

    def test_non_pointer_variable_not_marked(self):
        """Test that regular variables are not marked as pointers"""
        code = """
        int x = 10;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        # Regular variable should not be in symbol table
        # (PointerHandler only handles pointers)
        assert "x" not in symbol_table

    def test_pointer_in_function_parameter(self):
        """Test pointer as function parameter"""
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
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        # Function parameters should be detected
        assert "a" in symbol_table
        assert "b" in symbol_table
        assert symbol_table.get_symbol("a").is_pointer is True
        assert symbol_table.get_symbol("b").is_pointer is True

    def test_address_of_operator(self):
        """Test pointer with address-of operator"""
        code = """
        int x = 10;
        int *p = &x;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.is_pointer is True

    def test_pointer_assignment(self):
        """Test pointer assignment to another pointer"""
        code = """
        int x = 10;
        int *p = &x;
        int *q = p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        assert "p" in symbol_table
        assert "q" in symbol_table
        assert symbol_table.get_symbol("p").is_pointer is True
        assert symbol_table.get_symbol("q").is_pointer is True

    def test_pointer_type_info_stored_correctly(self):
        """Test that pointer type information is stored correctly"""
        code = """
        int *p;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = PointerHandler(symbol_table)
        handler.visit(ast)

        p_symbol = symbol_table.get_symbol("p")
        assert p_symbol.original_type == TypeKind.INT
        assert p_symbol.encoded_type == TypeKind.LONG_LONG
        assert p_symbol.is_encoded is True
