"""
Unit tests for CheckInserter
"""

import sys
sys.path.insert(0, 'pycparser')

from pycparser import c_parser, c_ast, c_generator
from an_transformer.check_inserter import CheckInserter
from an_transformer.symbol_table import SymbolTable


class TestCheckInserter:
    """Test cases for CheckInserter"""

    def test_create_check_for_variable(self):
        """Test creating a check for a variable"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        check = inserter.create_check('x')

        # Should be a function call
        assert isinstance(check, c_ast.FuncCall)
        # Function name should be an_assert
        assert check.name.name == 'an_assert'
        # Should have one argument
        assert len(check.args.exprs) == 1
        # Argument should be a comparison
        condition = check.args.exprs[0]
        assert isinstance(condition, c_ast.BinaryOp)
        assert condition.op == '=='

    def test_check_condition_structure(self):
        """Test the structure of the check condition"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        check = inserter.create_check('value')

        # Get the condition
        condition = check.args.exprs[0]

        # Left side should be: value % A
        assert condition.left.op == '%'
        assert isinstance(condition.left.left, c_ast.ID)
        assert condition.left.left.name == 'value'
        assert condition.left.right.value == '58659'

        # Right side should be: 0
        assert condition.right.value == '0'

    def test_create_check_expr(self):
        """Test creating a check for an expression"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        # Create an expression: a + b
        expr = c_ast.BinaryOp(
            op='+',
            left=c_ast.ID(name='a'),
            right=c_ast.ID(name='b')
        )

        check = inserter.create_check_expr(expr)

        # Should be a function call
        assert isinstance(check, c_ast.FuncCall)
        assert check.name.name == 'an_assert'

        # Condition should check: (a + b) % A == 0
        condition = check.args.exprs[0]
        assert condition.op == '=='
        assert condition.left.op == '%'
        assert isinstance(condition.left.left, c_ast.BinaryOp)
        assert condition.left.left.op == '+'

    def test_generated_code_for_check(self):
        """Test that generated code for check is correct"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        check = inserter.create_check('x')

        generator = c_generator.CGenerator()
        generated = generator.visit(check)

        # Should contain an_assert call
        assert 'an_assert' in generated
        # Should contain modulo check
        assert '%' in generated
        assert '58659' in generated
        # Should contain equality check
        assert '==' in generated
        assert '0' in generated

    def test_visit_assignment(self):
        """Test visiting assignment (no modification in Phase 1)"""
        code = """
int main() {
    int x;
    x = 5;
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        # In Phase 1, assignment should be unchanged
        func_def = ast.ext[0]
        assignment = func_def.body.block_items[1]

        # Should still be an assignment
        assert isinstance(assignment, c_ast.Assignment)

    def test_visit_func_call(self):
        """Test visiting function call (no modification in Phase 1)"""
        code = """
int add(int a, int b) {
    return a + b;
}

int main() {
    int x = add(5, 3);
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)
        inserter.visit(ast)

        # In Phase 1, function call should be unchanged
        main_func = ast.ext[1]
        decl = main_func.body.block_items[0]

        # Should still have FuncCall as init
        assert isinstance(decl.init, c_ast.FuncCall)

    def test_check_constant_value(self):
        """Test that encoding constant A is correct"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        assert inserter.A == 58659

    def test_multiple_checks(self):
        """Test creating multiple checks"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        check1 = inserter.create_check('x')
        check2 = inserter.create_check('y')
        check3 = inserter.create_check('z')

        # All should be function calls
        assert isinstance(check1, c_ast.FuncCall)
        assert isinstance(check2, c_ast.FuncCall)
        assert isinstance(check3, c_ast.FuncCall)

        # Each should check different variables
        assert check1.args.exprs[0].left.left.name == 'x'
        assert check2.args.exprs[0].left.left.name == 'y'
        assert check3.args.exprs[0].left.left.name == 'z'

    def test_check_complex_expression(self):
        """Test creating a check for a complex expression"""
        symbol_table = SymbolTable()
        inserter = CheckInserter(symbol_table)

        # Create: (a * b) / c
        expr = c_ast.BinaryOp(
            op='/',
            left=c_ast.BinaryOp(
                op='*',
                left=c_ast.ID(name='a'),
                right=c_ast.ID(name='b')
            ),
            right=c_ast.ID(name='c')
        )

        check = inserter.create_check_expr(expr)

        generator = c_generator.CGenerator()
        generated = generator.visit(check)

        # Should contain the full expression check
        assert 'an_assert' in generated
        assert '*' in generated
        assert '/' in generated
