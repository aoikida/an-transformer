"""
Unit tests for OperationEncoder
"""

import sys
sys.path.insert(0, 'pycparser')

from pycparser import c_parser, c_generator, c_ast
from an_transformer.operation_encoder import OperationEncoder
from an_transformer.symbol_table import SymbolTable


class TestOperationEncoder:
    """Test cases for OperationEncoder"""

    def test_addition_unchanged(self):
        """Test that addition operation is preserved"""
        code = "int x = a + b;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Should still be addition
        assert decl.init.op == '+'

    def test_subtraction_unchanged(self):
        """Test that subtraction operation is preserved"""
        code = "int x = a - b;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Should still be subtraction
        assert decl.init.op == '-'

    def test_multiplication_transformed(self):
        """Test that multiplication is transformed to (a * b) / A"""
        code = "int x = a * b;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Should be division
        assert decl.init.op == '/'

        # Left side should be multiplication
        assert decl.init.left.op == '*'

        # Right side should be A (ID node)
        assert isinstance(decl.init.right, c_ast.ID)
        assert decl.init.right.name == 'A'

    def test_division_transformed(self):
        """Test that division is transformed to (a * A) / b"""
        code = "int x = a / b;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Should be division
        assert decl.init.op == '/'

        # Left side should be multiplication by A
        assert decl.init.left.op == '*'
        assert isinstance(decl.init.left.right, c_ast.ID)
        assert decl.init.left.right.name == 'A'

    def test_comparison_unchanged(self):
        """Test that comparison operations are preserved"""
        comparisons = ['==', '!=', '<', '>', '<=', '>=']

        for comp in comparisons:
            code = f"int x = a {comp} b;"
            parser = c_parser.CParser()
            ast = parser.parse(code)

            symbol_table = SymbolTable()
            encoder = OperationEncoder(symbol_table)
            encoder.visit(ast)

            decl = ast.ext[0]
            assert decl.init.op == comp

    def test_nested_operations(self):
        """Test nested operations"""
        code = "int x = (a + b) * c;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        decl = ast.ext[0]
        # Outer operation should be division (from multiplication transformation)
        assert decl.init.op == '/'

        # Inner left should have multiplication with (a + b)
        assert decl.init.left.op == '*'

    def test_multiple_operations_in_function(self):
        """Test multiple operations in a function"""
        code = """
int func() {
    int a = x + y;
    int b = x * y;
    int c = x / y;
    return a;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        stmts = func_def.body.block_items

        # First: addition (unchanged)
        assert stmts[0].init.op == '+'

        # Second: multiplication (transformed to division)
        assert stmts[1].init.op == '/'
        assert stmts[1].init.left.op == '*'

        # Third: division (transformed to mult*A / div)
        assert stmts[2].init.op == '/'
        assert stmts[2].init.left.op == '*'

    def test_assignment_transformation(self):
        """Test operation transformation in assignment"""
        code = """
int main() {
    int x;
    x = a * b;
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        assignment = func_def.body.block_items[1]

        # Assignment rvalue should be transformed
        assert assignment.rvalue.op == '/'
        assert assignment.rvalue.left.op == '*'

    def test_return_transformation(self):
        """Test operation transformation in return statement"""
        code = "int func() { return a * b; }"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        return_stmt = func_def.body.block_items[0]

        # Return expression should be transformed
        assert return_stmt.expr.op == '/'
        assert return_stmt.expr.left.op == '*'

    def test_if_condition_transformation(self):
        """Test operation transformation in if condition"""
        code = """
int main() {
    if (a > b) {
        return 1;
    }
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        func_def = ast.ext[0]
        if_stmt = func_def.body.block_items[0]

        # Comparison should be unchanged
        assert if_stmt.cond.op == '>'

    def test_generated_code_multiplication(self):
        """Test that generated code for multiplication is correct"""
        code = "int x = a * b;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        generator = c_generator.CGenerator()
        generated = generator.visit(ast)

        # Should contain division by A
        assert 'A' in generated
        assert '/' in generated

    def test_generated_code_division(self):
        """Test that generated code for division is correct"""
        code = "int x = a / b;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        generator = c_generator.CGenerator()
        generated = generator.visit(ast)

        # Should contain multiplication by A
        assert 'A' in generated
        assert '*' in generated

    def test_complex_expression(self):
        """Test complex expression with multiple operations"""
        code = "int x = (a + b) * (c - d) / e;"
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        encoder = OperationEncoder(symbol_table)
        encoder.visit(ast)

        # Just verify it doesn't crash and transforms something
        generator = c_generator.CGenerator()
        generated = generator.visit(ast)
        assert 'A' in generated
