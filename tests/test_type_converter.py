"""
Unit tests for TypeConverter
"""

import sys
sys.path.insert(0, 'pycparser')

from pycparser import c_parser, c_ast
from an_transformer.type_converter import TypeConverter
from an_transformer.symbol_table import SymbolTable, TypeKind


class TestTypeConverter:
    """Test cases for TypeConverter"""

    def test_convert_char_to_int(self):
        """Test converting char to int"""
        code = "char x;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)

        # Visit the AST
        converter.visit(ast)

        # Check that type was converted
        decl = ast.ext[0]
        type_node = decl.type.type
        assert isinstance(type_node, c_ast.IdentifierType)
        assert type_node.names == ['int']

        # Check symbol table
        assert 'x' in symbol_table
        assert symbol_table.get_original_type('x') == TypeKind.CHAR
        assert symbol_table.get_encoded_type('x') == TypeKind.INT

    def test_convert_short_to_int(self):
        """Test converting short to int"""
        code = "short y;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        decl = ast.ext[0]
        type_node = decl.type.type
        assert type_node.names == ['int']

        assert symbol_table.get_original_type('y') == TypeKind.SHORT
        assert symbol_table.get_encoded_type('y') == TypeKind.INT

    def test_convert_int_to_long_long(self):
        """Test converting int to long long"""
        code = "int z;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        decl = ast.ext[0]
        type_node = decl.type.type
        assert type_node.names == ['long', 'long']

        assert symbol_table.get_original_type('z') == TypeKind.INT
        assert symbol_table.get_encoded_type('z') == TypeKind.LONG_LONG

    def test_convert_unsigned_char(self):
        """Test converting unsigned char to unsigned int"""
        code = "unsigned char c;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        decl = ast.ext[0]
        type_node = decl.type.type
        assert type_node.names == ['unsigned', 'int']

        assert symbol_table.get_original_type('c') == TypeKind.UNSIGNED_CHAR
        assert symbol_table.get_encoded_type('c') == TypeKind.UNSIGNED_INT

    def test_convert_unsigned_int(self):
        """Test converting unsigned int to unsigned long long"""
        code = "unsigned int u;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        decl = ast.ext[0]
        type_node = decl.type.type
        assert type_node.names == ['unsigned', 'long', 'long']

    def test_convert_multiple_variables(self):
        """Test converting multiple variables"""
        code = """
char a;
short b;
int c;
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check all conversions
        assert ast.ext[0].type.type.names == ['int']  # char -> int
        assert ast.ext[1].type.type.names == ['int']  # short -> int
        assert ast.ext[2].type.type.names == ['long', 'long']  # int -> long long

        # Check symbol table
        assert len(symbol_table) == 3
        assert 'a' in symbol_table
        assert 'b' in symbol_table
        assert 'c' in symbol_table

    def test_convert_with_initialization(self):
        """Test converting variable with initialization"""
        code = "int x = 5;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        decl = ast.ext[0]
        # Type should be converted
        assert decl.type.type.names == ['long', 'long']
        # Initialization should be preserved
        assert decl.init is not None
        assert isinstance(decl.init, c_ast.Constant)

    def test_convert_long_to_long_long(self):
        """Test converting long to long long"""
        code = "long x;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        decl = ast.ext[0]
        type_node = decl.type.type
        assert type_node.names == ['long', 'long']

    def test_preserve_non_integer_types(self):
        """Test that non-integer types are not converted"""
        # Note: This test would need float/double, but for Phase 1
        # we only support integer types
        pass

    def test_symbol_table_integration(self):
        """Test integration with symbol table"""
        code = """
char c;
int i;
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check symbol table has both variables
        assert len(symbol_table) == 2

        # Check 'c'
        c_info = symbol_table.get_symbol('c')
        assert c_info.name == 'c'
        assert c_info.original_type == TypeKind.CHAR
        assert c_info.encoded_type == TypeKind.INT
        assert c_info.is_encoded is True

        # Check 'i'
        i_info = symbol_table.get_symbol('i')
        assert i_info.name == 'i'
        assert i_info.original_type == TypeKind.INT
        assert i_info.encoded_type == TypeKind.LONG_LONG
        assert i_info.is_encoded is True
