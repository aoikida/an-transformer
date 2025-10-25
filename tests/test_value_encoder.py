"""
Unit tests for ValueEncoder
"""

import sys
sys.path.insert(0, 'pycparser')

from pycparser import c_parser, c_ast, c_generator
from an_transformer.value_encoder import ValueEncoder
from an_transformer.symbol_table import SymbolTable


class TestValueEncoder:
    """Test cases for ValueEncoder"""

    def test_encode_constant(self):
        """Test encoding a single constant"""
        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)

        result = encoder.encode_constant("5")

        assert isinstance(result, c_ast.BinaryOp)
        assert result.op == '*'
        assert isinstance(result.left, c_ast.Constant)
        assert result.left.value == "5"
        # Should use ID node for A (macro)
        assert isinstance(result.right, c_ast.ID)
        assert result.right.name == "A"

    def test_encode_variable_initialization(self):
        """Test encoding variable initialization"""
        code = "int x = 5;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Initialization should now be a multiplication with A
        assert isinstance(decl.init, c_ast.BinaryOp)
        assert decl.init.op == '*'
        assert decl.init.left.value == "5"
        assert isinstance(decl.init.right, c_ast.ID)
        assert decl.init.right.name == "A"

    def test_encode_multiple_variables(self):
        """Test encoding multiple variable initializations"""
        code = """
int a = 10;
int b = 20;
int c = 30;
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        # Check all initializations are encoded
        assert ast.ext[0].init.op == '*'
        assert ast.ext[0].init.left.value == "10"

        assert ast.ext[1].init.op == '*'
        assert ast.ext[1].init.left.value == "20"

        assert ast.ext[2].init.op == '*'
        assert ast.ext[2].init.left.value == "30"

    def test_encode_zero(self):
        """Test encoding zero value (but return 0 should not be encoded)"""
        code = "int x = 0;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        assert isinstance(decl.init, c_ast.BinaryOp)
        assert decl.init.left.value == "0"
        assert isinstance(decl.init.right, c_ast.ID)
        assert decl.init.right.name == "A"

    def test_encode_negative_constant(self):
        """Test encoding negative constant"""
        code = "int x = -5;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        # Negative value is represented as UnaryOp
        decl = ast.ext[0]
        # The unary op's expression should be encoded
        if isinstance(decl.init, c_ast.UnaryOp):
            assert decl.init.op == '-'
            # The constant inside should be encoded
            assert isinstance(decl.init.expr, c_ast.BinaryOp)

    def test_encode_hex_constant(self):
        """Test encoding hexadecimal constant"""
        code = "int x = 0x10;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        assert isinstance(decl.init, c_ast.BinaryOp)
        # Hex value should be preserved
        assert '0x10' in decl.init.left.value or '16' in decl.init.left.value

    def test_encode_return_constant(self):
        """Test encoding constant in return statement"""
        code = "int func() { return 42; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        return_stmt = func_def.body.block_items[0]

        # Return value should be encoded
        assert isinstance(return_stmt.expr, c_ast.BinaryOp)
        assert return_stmt.expr.op == '*'
        assert return_stmt.expr.left.value == "42"

    def test_encode_assignment(self):
        """Test encoding constant in assignment"""
        code = """
int main() {
    int x;
    x = 10;
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        assignment = func_def.body.block_items[1]

        # Assignment value should be encoded
        assert isinstance(assignment.rvalue, c_ast.BinaryOp)
        assert assignment.rvalue.op == '*'
        assert assignment.rvalue.left.value == "10"

    def test_encode_in_expression(self):
        """Test encoding constants in expressions"""
        code = "int x = 5 + 3;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Init is a binary op (addition)
        assert isinstance(decl.init, c_ast.BinaryOp)
        assert decl.init.op == '+'

        # Both operands should be encoded
        assert isinstance(decl.init.left, c_ast.BinaryOp)
        assert decl.init.left.op == '*'
        assert decl.init.left.left.value == "5"

        assert isinstance(decl.init.right, c_ast.BinaryOp)
        assert decl.init.right.op == '*'
        assert decl.init.right.left.value == "3"

    def test_generated_code(self):
        """Test that generated code uses A macro"""
        code = "int x = 5;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        # Generate C code from transformed AST
        generator = c_generator.CGenerator()
        generated = generator.visit(ast)

        # Should contain the multiplication with A
        assert "5 * A" in generated or "5*A" in generated

    def test_preserve_variable_references(self):
        """Test that variable references are not encoded"""
        code = """
int main() {
    int a = 5;
    int b = a;
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = ValueEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        # First variable: int a = 5; - should be encoded
        decl_a = func_def.body.block_items[0]
        assert isinstance(decl_a.init, c_ast.BinaryOp)

        # Second variable: int b = a; - 'a' should NOT be encoded (it's a variable reference)
        decl_b = func_def.body.block_items[1]
        assert isinstance(decl_b.init, c_ast.ID)  # Should still be an ID node
        assert decl_b.init.name == 'a'
