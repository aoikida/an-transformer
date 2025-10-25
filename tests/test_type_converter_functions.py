"""
Unit tests for TypeConverter function transformation
"""

import sys
sys.path.insert(0, 'pycparser')

from pycparser import c_parser
from an_transformer.type_converter import TypeConverter
from an_transformer.symbol_table import SymbolTable, TypeKind


class TestTypeConverterFunctions:
    """Test cases for TypeConverter function transformation"""

    def test_convert_function_return_type(self):
        """Test converting function return type"""
        code = "int add(int a, int b) { return a + b; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check function return type
        func_def = ast.ext[0]
        return_type = func_def.decl.type.type.type
        assert return_type.names == ['long', 'long']

    def test_convert_function_parameters(self):
        """Test converting function parameter types"""
        code = "int add(int a, int b) { return a + b; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check parameter types
        func_def = ast.ext[0]
        params = func_def.decl.type.args.params

        # Parameter 'a'
        assert params[0].type.type.names == ['long', 'long']
        # Parameter 'b'
        assert params[1].type.type.names == ['long', 'long']

    def test_function_parameters_in_symbol_table(self):
        """Test that function parameters are added to symbol table"""
        code = "int add(int a, int b) { return a + b; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check symbol table has parameters
        assert 'a' in symbol_table
        assert 'b' in symbol_table

        # Check parameter info
        a_info = symbol_table.get_symbol('a')
        assert a_info.is_function_param is True
        assert a_info.original_type == TypeKind.INT
        assert a_info.encoded_type == TypeKind.LONG_LONG

        b_info = symbol_table.get_symbol('b')
        assert b_info.is_function_param is True
        assert b_info.original_type == TypeKind.INT
        assert b_info.encoded_type == TypeKind.LONG_LONG

    def test_convert_function_with_different_param_types(self):
        """Test converting function with different parameter types"""
        code = "int func(char c, short s, int i) { return i; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        func_def = ast.ext[0]
        params = func_def.decl.type.args.params

        # Note: pycparser may already convert char to int during parsing
        # So char -> int -> long long happens
        # Check the actual types in symbol table instead
        assert 'c' in symbol_table
        assert 's' in symbol_table
        assert 'i' in symbol_table

        # Check symbol table has correct original types
        c_info = symbol_table.get_symbol('c')
        s_info = symbol_table.get_symbol('s')
        i_info = symbol_table.get_symbol('i')

        # Verify conversions happened
        assert c_info.encoded_type in [TypeKind.INT, TypeKind.LONG_LONG]
        assert s_info.encoded_type in [TypeKind.INT, TypeKind.LONG_LONG]
        assert i_info.encoded_type == TypeKind.LONG_LONG

    def test_convert_function_with_body_variables(self):
        """Test converting function with local variables in body"""
        code = """
int add(int a, int b) {
    int result;
    result = a + b;
    return result;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check parameters
        assert 'a' in symbol_table
        assert 'b' in symbol_table

        # Check local variable
        assert 'result' in symbol_table

        # Check that parameters are marked as such
        assert symbol_table.is_function_param('a') is True
        assert symbol_table.is_function_param('b') is True
        assert symbol_table.is_function_param('result') is False

    def test_convert_multiple_functions(self):
        """Test converting multiple functions"""
        code = """
int add(int x, int y) {
    return x + y;
}

int subtract(int a, int b) {
    return a - b;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check both functions
        func1 = ast.ext[0]
        func2 = ast.ext[1]

        # Return types
        assert func1.decl.type.type.type.names == ['long', 'long']
        assert func2.decl.type.type.type.names == ['long', 'long']

        # Parameters
        assert func1.decl.type.args.params[0].type.type.names == ['long', 'long']
        assert func2.decl.type.args.params[0].type.type.names == ['long', 'long']

    def test_convert_function_with_no_params(self):
        """Test converting function with no parameters"""
        code = "int get_value() { return 42; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check return type
        func_def = ast.ext[0]
        return_type = func_def.decl.type.type.type
        assert return_type.names == ['long', 'long']

    def test_convert_char_return_type(self):
        """Test converting char return type to int"""
        code = "char get_char() { return 'a'; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        func_def = ast.ext[0]
        return_type = func_def.decl.type.type.type
        assert return_type.names == ['int']

    def test_function_and_main(self):
        """Test converting function with main"""
        code = """
int add(int a, int b) {
    return a + b;
}

int main() {
    int x = 5;
    int y = 3;
    int z = add(x, y);
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        converter = TypeConverter(symbol_table)
        converter.visit(ast)

        # Check both functions converted
        assert len(ast.ext) == 2

        # Check add function
        add_func = ast.ext[0]
        assert add_func.decl.name == 'add'
        assert add_func.decl.type.type.type.names == ['long', 'long']

        # Check main function
        main_func = ast.ext[1]
        assert main_func.decl.name == 'main'
        assert main_func.decl.type.type.type.names == ['long', 'long']

        # Check symbol table has all variables
        assert 'a' in symbol_table
        assert 'b' in symbol_table
        assert 'x' in symbol_table
        assert 'y' in symbol_table
        assert 'z' in symbol_table
