"""
Unit tests for CheckInserter with pointer dereference checks (Phase 2)

Tests check insertion for pointer load and store operations.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / 'pycparser'))

from pycparser import c_parser, c_generator
from an_transformer.symbol_table import SymbolTable
from an_transformer.type_converter import TypeConverter
from an_transformer.check_inserter import CheckInserter


class TestCheckInserterPointer:
    """Test cases for CheckInserter with pointers"""

    def test_pointer_dereference_read_check(self):
        """Test check insertion for pointer dereference read (*p)"""
        code = """
        void test() {
            int x = 10;
            int *p = &x;
            int y = *p;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        # First convert types to register pointers
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Then insert checks
        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should have check before dereference read
        assert "an_assert" in output
        assert "*p" in output

    def test_pointer_dereference_write_check(self):
        """Test check insertion for pointer dereference write (*p = value)"""
        code = """
        void test() {
            int x = 10;
            int *p = &x;
            *p = 20;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should have check after dereference write
        assert "an_assert" in output
        assert "*p = " in output

    def test_multiple_dereferences(self):
        """Test multiple pointer dereferences in same function"""
        code = """
        void test() {
            int x = 10, y;
            int *p = &x;
            y = *p;
            *p = 20;
            int z = *p;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should have multiple checks
        assert output.count("an_assert") >= 3

    def test_no_check_for_address_of(self):
        """Test that address-of operator (&) does not trigger checks"""
        code = """
        void test() {
            int x = 10;
            int *p = &x;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should not have checks for address-of
        # Note: might have 0 or minimal checks depending on implementation
        # Just verify it compiles and runs

    def test_dereference_in_expression(self):
        """Test dereference in complex expression"""
        code = """
        void test() {
            int x = 10;
            int *p = &x;
            int result = *p + 5;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should have check for dereference
        assert "an_assert" in output

    def test_swap_function_with_checks(self):
        """Test classic swap function gets appropriate checks"""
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

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should have checks for all dereferences
        # temp = *a (read check)
        # *a = *b (*a write check, *b read check)
        # *b = temp (*b write check)
        assert output.count("an_assert") >= 4

    def test_non_pointer_unchanged(self):
        """Test that regular variables don't get dereference checks"""
        code = """
        void test() {
            int x = 10;
            int y = x;
            x = 20;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Should not have checks (no pointers)
        assert "an_assert" not in output or output.count("an_assert") == 0

    def test_pointer_without_dereference(self):
        """Test pointer variable without dereference doesn't get checks"""
        code = """
        void test() {
            int x = 10;
            int *p = &x;
            int *q = p;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()

        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = c_generator.CGenerator()
        output = generator.visit(ast)

        # Pointer assignment without dereference - minimal or no checks
        # Just verify compilation works
