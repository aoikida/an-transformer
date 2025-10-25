"""
Unit tests for ArrayHandler

Tests array declaration detection and symbol table registration.
"""

import pytest
import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / 'pycparser'))

from pycparser import c_parser
from an_transformer.symbol_table import SymbolTable, TypeKind
from an_transformer.array_handler import ArrayHandler


class TestArrayHandler:
    """Test cases for ArrayHandler"""

    def test_simple_1d_array_declaration(self):
        """Test detecting a simple 1D array declaration"""
        code = """
        int arr[10];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        # Check that array was registered
        assert "arr" in symbol_table
        arr_symbol = symbol_table.get_symbol("arr")
        assert arr_symbol is not None
        assert arr_symbol.is_array is True
        assert arr_symbol.array_dimensions == [10]
        assert arr_symbol.element_type == "int"
        assert arr_symbol.element_encoded_type == "long long"

    def test_2d_array_declaration(self):
        """Test detecting a 2D array declaration"""
        code = """
        int matrix[3][4];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "matrix" in symbol_table
        matrix_symbol = symbol_table.get_symbol("matrix")
        assert matrix_symbol.is_array is True
        assert matrix_symbol.array_dimensions == [3, 4]
        assert matrix_symbol.element_type == "int"
        assert matrix_symbol.element_encoded_type == "long long"

    def test_3d_array_declaration(self):
        """Test detecting a 3D array declaration"""
        code = """
        int tensor[2][3][4];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "tensor" in symbol_table
        tensor_symbol = symbol_table.get_symbol("tensor")
        assert tensor_symbol.is_array is True
        assert tensor_symbol.array_dimensions == [2, 3, 4]
        assert tensor_symbol.element_type == "int"

    def test_char_array(self):
        """Test char array declaration"""
        code = """
        char str[20];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "str" in symbol_table
        str_symbol = symbol_table.get_symbol("str")
        assert str_symbol.is_array is True
        assert str_symbol.element_type == "char"
        assert str_symbol.element_encoded_type == "int"

    def test_long_long_array(self):
        """Test long long array declaration"""
        code = """
        long long numbers[5];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "numbers" in symbol_table
        numbers_symbol = symbol_table.get_symbol("numbers")
        assert numbers_symbol.is_array is True
        assert numbers_symbol.element_type == "long long"
        assert numbers_symbol.element_encoded_type == "long long"

    def test_unsigned_int_array(self):
        """Test unsigned int array"""
        code = """
        unsigned int values[8];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "values" in symbol_table
        values_symbol = symbol_table.get_symbol("values")
        assert values_symbol.is_array is True
        assert values_symbol.element_type == "unsigned int"
        assert values_symbol.element_encoded_type == "unsigned long long"

    def test_multiple_arrays(self):
        """Test multiple array declarations"""
        code = """
        int arr1[10];
        int arr2[20];
        char arr3[30];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "arr1" in symbol_table
        assert "arr2" in symbol_table
        assert "arr3" in symbol_table
        assert symbol_table.get_symbol("arr1").is_array is True
        assert symbol_table.get_symbol("arr2").is_array is True
        assert symbol_table.get_symbol("arr3").is_array is True

    def test_mixed_2d_array_sizes(self):
        """Test 2D array with different dimension sizes"""
        code = """
        int grid[100][50];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "grid" in symbol_table
        grid_symbol = symbol_table.get_symbol("grid")
        assert grid_symbol.array_dimensions == [100, 50]

    def test_4d_array_raises_error(self):
        """Test that 4D arrays raise NotImplementedError"""
        code = """
        int hyper[2][3][4][5];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)

        with pytest.raises(NotImplementedError, match="more than 3 dimensions"):
            handler.visit(ast)

    def test_non_array_variable_not_marked(self):
        """Test that regular variables are not marked as arrays"""
        code = """
        int x = 10;
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        # Regular variable should not be in symbol table
        # (ArrayHandler only handles arrays)
        assert "x" not in symbol_table

    def test_array_as_function_parameter(self):
        """Test array as function parameter"""
        code = """
        void process(int data[10]) {
            data[0] = 1;
        }
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        # Function parameter arrays should be detected
        assert "data" in symbol_table
        data_symbol = symbol_table.get_symbol("data")
        assert data_symbol.is_array is True
        assert data_symbol.array_dimensions == [10]

    def test_array_type_info_stored_correctly(self):
        """Test that array type information is stored correctly"""
        code = """
        int arr[5];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        arr_symbol = symbol_table.get_symbol("arr")
        assert arr_symbol.original_type == TypeKind.INT
        assert arr_symbol.encoded_type == TypeKind.LONG_LONG
        assert arr_symbol.is_encoded is True

    def test_large_array_size(self):
        """Test array with large size"""
        code = """
        int big[1000];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "big" in symbol_table
        big_symbol = symbol_table.get_symbol("big")
        assert big_symbol.array_dimensions == [1000]

    def test_short_array(self):
        """Test short array declaration"""
        code = """
        short values[15];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "values" in symbol_table
        values_symbol = symbol_table.get_symbol("values")
        assert values_symbol.is_array is True
        assert values_symbol.element_type == "short"
        assert values_symbol.element_encoded_type == "int"

    def test_unsigned_char_array(self):
        """Test unsigned char array"""
        code = """
        unsigned char buffer[256];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "buffer" in symbol_table
        buffer_symbol = symbol_table.get_symbol("buffer")
        assert buffer_symbol.is_array is True
        assert buffer_symbol.element_type == "unsigned char"
        assert buffer_symbol.element_encoded_type == "unsigned int"

    def test_multiple_2d_arrays(self):
        """Test multiple 2D array declarations"""
        code = """
        int matrix1[3][3];
        int matrix2[4][5];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "matrix1" in symbol_table
        assert "matrix2" in symbol_table
        assert symbol_table.get_symbol("matrix1").array_dimensions == [3, 3]
        assert symbol_table.get_symbol("matrix2").array_dimensions == [4, 5]

    def test_3d_array_with_different_sizes(self):
        """Test 3D array with different dimension sizes"""
        code = """
        int cube[5][10][15];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "cube" in symbol_table
        cube_symbol = symbol_table.get_symbol("cube")
        assert cube_symbol.array_dimensions == [5, 10, 15]

    def test_long_array(self):
        """Test long array declaration"""
        code = """
        long data[20];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "data" in symbol_table
        data_symbol = symbol_table.get_symbol("data")
        assert data_symbol.is_array is True
        assert data_symbol.element_type == "long"
        assert data_symbol.element_encoded_type == "long long"

    def test_unsigned_long_array(self):
        """Test unsigned long array"""
        code = """
        unsigned long items[12];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "items" in symbol_table
        items_symbol = symbol_table.get_symbol("items")
        assert items_symbol.is_array is True
        assert items_symbol.element_type == "unsigned long"
        assert items_symbol.element_encoded_type == "unsigned long long"

    def test_unsigned_long_long_array(self):
        """Test unsigned long long array"""
        code = """
        unsigned long long bigints[8];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "bigints" in symbol_table
        bigints_symbol = symbol_table.get_symbol("bigints")
        assert bigints_symbol.is_array is True
        assert bigints_symbol.element_type == "unsigned long long"
        assert bigints_symbol.element_encoded_type == "unsigned long long"

    def test_signed_int_array(self):
        """Test signed int array (explicit signed)"""
        code = """
        signed int numbers[6];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "numbers" in symbol_table
        numbers_symbol = symbol_table.get_symbol("numbers")
        assert numbers_symbol.is_array is True
        assert numbers_symbol.element_type == "signed int"
        assert numbers_symbol.element_encoded_type == "long long"

    def test_array_dimension_order(self):
        """Test that array dimensions are stored in correct order"""
        code = """
        int test[2][3][4];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        test_symbol = symbol_table.get_symbol("test")
        # Dimensions should be [2, 3, 4] not [4, 3, 2]
        assert test_symbol.array_dimensions == [2, 3, 4]

    def test_single_element_array(self):
        """Test array with single element"""
        code = """
        int single[1];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        assert "single" in symbol_table
        single_symbol = symbol_table.get_symbol("single")
        assert single_symbol.array_dimensions == [1]

    def test_array_with_typedef(self):
        """Test array with typedef'd type"""
        # Note: This might not work as typedefs aren't expanded by pycparser
        # without preprocessing, but we test the handler's behavior
        code = """
        typedef int myint;
        myint arr[10];
        """
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        handler = ArrayHandler(symbol_table)
        handler.visit(ast)

        # typedef'd arrays might not be detected if type isn't in TYPE_CONVERSION
        # This is expected Phase 2 limitation
        # We just verify no crash occurs
        pass
