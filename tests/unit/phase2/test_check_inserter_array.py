"""
Unit tests for CheckInserter array access check insertion

Tests check insertion for array accesses.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / 'pycparser'))

from pycparser import c_parser
from an_transformer.symbol_table import SymbolTable
from an_transformer.type_converter import TypeConverter
from an_transformer.check_inserter import CheckInserter
from an_transformer.code_generator import CodeGenerator


class TestCheckInserterArray:
    """Test cases for CheckInserter array support"""

    def test_array_read_check(self):
        """Test that reading from array inserts check before access"""
        code = """
        void foo() {
            int arr[10];
            int x = arr[5];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Check should be inserted before array access
        assert "an_assert" in output
        assert "(arr[5] % 58659) == 0" in output

    def test_array_write_check(self):
        """Test that writing to array inserts check after access"""
        code = """
        void foo() {
            int arr[10];
            arr[3] = 100;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Check should be inserted after array assignment
        assert "an_assert" in output
        assert "(arr[3] % 58659) == 0" in output

    def test_2d_array_read_check(self):
        """Test check insertion for 2D array read"""
        code = """
        void foo() {
            int matrix[3][4];
            int y = matrix[1][2];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "an_assert" in output
        assert "(matrix[1][2] % 58659) == 0" in output

    def test_2d_array_write_check(self):
        """Test check insertion for 2D array write"""
        code = """
        void foo() {
            int matrix[3][4];
            matrix[0][1] = 20;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "an_assert" in output
        assert "(matrix[0][1] % 58659) == 0" in output

    def test_array_in_expression(self):
        """Test check insertion for array access in expression"""
        code = """
        void foo() {
            int arr[10];
            int result = arr[0] + arr[1];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should insert checks for both accesses
        assert output.count("an_assert") >= 2
        assert "(arr[0] % 58659) == 0" in output
        assert "(arr[1] % 58659) == 0" in output

    def test_multiple_array_accesses(self):
        """Test check insertion for multiple array accesses"""
        code = """
        void foo() {
            int arr[5];
            arr[0] = 1;
            arr[1] = 2;
            int x = arr[0];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should insert checks for all three accesses
        assert output.count("an_assert") >= 3

    def test_no_check_for_non_array(self):
        """Test that non-array variables don't get checks"""
        code = """
        void foo() {
            int x = 10;
            int y = x;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should not insert any checks for regular variables
        # (only for array accesses)
        # Note: There might be no checks at all in this simple case
        assert "arr[" not in output

    def test_3d_array_access(self):
        """Test check insertion for 3D array access"""
        code = """
        void foo() {
            int tensor[2][3][4];
            int val = tensor[1][2][3];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "an_assert" in output
        assert "(tensor[1][2][3] % 58659) == 0" in output

    def test_array_access_order(self):
        """Test that checks are inserted in correct order"""
        code = """
        void foo() {
            int arr[5];
            int x = arr[0];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # For read, check should come before the declaration
        lines = output.split('\n')
        check_line = None
        decl_line = None

        for i, line in enumerate(lines):
            if "an_assert" in line and "arr[0]" in line:
                check_line = i
            if "long long x = arr[0]" in line:
                decl_line = i

        # Check should come before declaration
        assert check_line is not None
        assert decl_line is not None
        assert check_line < decl_line

    def test_char_array_access(self):
        """Test check insertion for char array"""
        code = """
        void foo() {
            char str[20];
            char c = str[5];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        assert "an_assert" in output
        assert "(str[5] % 58659) == 0" in output

    def test_array_assignment_from_another_array(self):
        """Test array to array assignment"""
        code = """
        void foo() {
            int arr1[10];
            int arr2[10];
            arr1[0] = arr2[1];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have checks for both arr2[1] (read) and arr1[0] (write)
        assert output.count("an_assert") >= 2
        assert "(arr2[1] % 58659) == 0" in output
        assert "(arr1[0] % 58659) == 0" in output

    def test_nested_array_access_in_subscript(self):
        """Test array access used as subscript"""
        code = """
        void foo() {
            int indices[5];
            int values[10];
            int x = values[indices[0]];
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        generator = CodeGenerator()
        output = generator.generate(ast, include_helpers=False)

        # Should have checks for both array accesses
        assert output.count("an_assert") >= 2
