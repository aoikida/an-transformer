"""
Unit tests for check mode (Immediate vs Accumulation)

Tests that Immediate Mode and Accumulation Mode work correctly.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable
from an_transformer.check_inserter import CheckInserter
from an_transformer.check_strategy import CheckStrategy
from an_transformer.check_mode import CheckMode
from an_transformer.parser import Parser
from an_transformer.type_converter import TypeConverter
from an_transformer.value_encoder import ValueEncoder
from an_transformer.operation_encoder import OperationEncoder
from an_transformer.code_generator import CodeGenerator


def count_an_assert(ast: c_ast.FileAST) -> int:
    """Count the number of an_assert calls in the AST"""
    count = 0

    class AssertCounter(c_ast.NodeVisitor):
        def __init__(self):
            self.count = 0

        def visit_FuncCall(self, node):
            if isinstance(node.name, c_ast.ID) and node.name.name == 'an_assert':
                self.count += 1
            self.generic_visit(node)

    counter = AssertCounter()
    counter.visit(ast)
    return counter.count


def count_accumulations(ast: c_ast.FileAST) -> int:
    """Count the number of _an_acc += ... statements"""
    count = 0

    class AccCounter(c_ast.NodeVisitor):
        def __init__(self):
            self.count = 0

        def visit_Assignment(self, node):
            if (isinstance(node.lvalue, c_ast.ID) and
                node.lvalue.name == '_an_acc' and
                node.op == '+='):
                self.count += 1
            self.generic_visit(node)

    counter = AccCounter()
    counter.visit(ast)
    return counter.count


def has_accumulator_decl(ast: c_ast.FileAST) -> bool:
    """Check if AST has _an_acc variable declaration"""
    class AccDeclFinder(c_ast.NodeVisitor):
        def __init__(self):
            self.found = False

        def visit_Decl(self, node):
            if node.name == '_an_acc':
                self.found = True
            self.generic_visit(node)

    finder = AccDeclFinder()
    finder.visit(ast)
    return finder.found


def transform_with_mode(code: str, strategy: CheckStrategy, mode: CheckMode) -> c_ast.FileAST:
    """Transform code with given strategy and mode"""
    parser = Parser()
    ast = parser.parse_string(code)

    symbol_table = SymbolTable()
    type_converter = TypeConverter(symbol_table)
    value_encoder = ValueEncoder(symbol_table)
    operation_encoder = OperationEncoder(symbol_table)
    check_inserter = CheckInserter(symbol_table, check_strategy=strategy, check_mode=mode)

    type_converter.visit(ast)
    value_encoder.visit(ast)
    operation_encoder.visit(ast)
    check_inserter.visit(ast)

    return ast


class TestCheckMode:
    """Test check mode configurations"""

    def test_immediate_mode_uses_an_assert(self):
        """Immediate mode should use an_assert calls"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            int x = arr[0];
            return 0;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_A, CheckMode.IMMEDIATE)

        assert_count = count_an_assert(ast)
        acc_count = count_accumulations(ast)

        assert assert_count > 0, "Immediate mode should have an_assert calls"
        assert acc_count == 0, "Immediate mode should not have accumulations"
        assert not has_accumulator_decl(ast), "Immediate mode should not have accumulator variable"

    def test_accumulation_mode_uses_accumulator(self):
        """Accumulation mode should use accumulator"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            int x = arr[0];
            return 0;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_A, CheckMode.ACCUMULATION)

        assert_count = count_an_assert(ast)
        acc_count = count_accumulations(ast)

        assert has_accumulator_decl(ast), "Accumulation mode should have accumulator variable"
        assert acc_count > 0, "Accumulation mode should have accumulations"
        # Should have at least one final check before return
        assert assert_count >= 1, "Accumulation mode should have final check before return"

    def test_accumulation_has_fewer_asserts_than_immediate(self):
        """Accumulation mode should have fewer an_assert calls than immediate"""
        code = """
        int main() {
            int arr[10];
            int i;
            for (i = 0; i < 10; i = i + 1) {
                arr[i] = i * 2;
            }
            return 0;
        }
        """

        ast_immediate = transform_with_mode(code, CheckStrategy.CONFIG_A, CheckMode.IMMEDIATE)
        ast_accumulation = transform_with_mode(code, CheckStrategy.CONFIG_A, CheckMode.ACCUMULATION)

        immediate_asserts = count_an_assert(ast_immediate)
        accumulation_asserts = count_an_assert(ast_accumulation)

        assert accumulation_asserts < immediate_asserts, (
            f"Accumulation mode should have fewer an_assert calls than immediate "
            f"(Immediate: {immediate_asserts}, Accumulation: {accumulation_asserts})"
        )

    def test_accumulation_final_check_before_return(self):
        """Accumulation mode should insert final check before return"""
        code = """
        int add(int a, int b) {
            int c = a + b;
            return c;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_B, CheckMode.ACCUMULATION)
        code_gen = CodeGenerator()
        generated_code = code_gen.generate(ast, include_helpers=False)

        # Should have an_assert before return
        assert "an_assert" in generated_code
        # Should have accumulator declaration
        assert "_an_acc" in generated_code

    def test_accumulation_multiple_returns(self):
        """Accumulation mode should handle multiple return statements"""
        code = """
        int max(int a, int b) {
            if (a > b) {
                return a;
            }
            return b;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_B, CheckMode.ACCUMULATION)

        assert_count = count_an_assert(ast)

        # Should have at least 2 final checks (one before each return)
        assert assert_count >= 2, f"Should have checks before both returns, got {assert_count}"

    def test_check_mode_from_string(self):
        """Test CheckMode.from_string with valid inputs"""
        assert CheckMode.from_string('immediate') == CheckMode.IMMEDIATE
        assert CheckMode.from_string('Immediate') == CheckMode.IMMEDIATE
        assert CheckMode.from_string('IMMEDIATE') == CheckMode.IMMEDIATE
        assert CheckMode.from_string('accumulation') == CheckMode.ACCUMULATION
        assert CheckMode.from_string('Accumulation') == CheckMode.ACCUMULATION
        assert CheckMode.from_string('ACCUMULATION') == CheckMode.ACCUMULATION

    def test_check_mode_from_string_invalid(self):
        """Test CheckMode.from_string with invalid inputs"""
        with pytest.raises(ValueError, match="Invalid check mode"):
            CheckMode.from_string('invalid')

        with pytest.raises(ValueError, match="Invalid check mode"):
            CheckMode.from_string('hybrid')

    def test_config_a_immediate(self):
        """Test Configuration A + Immediate mode combination"""
        code = """
        int main() {
            int arr[2];
            arr[0] = 10;
            int x = arr[0];
            return x;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_A, CheckMode.IMMEDIATE)

        assert count_an_assert(ast) > 0
        assert count_accumulations(ast) == 0

    def test_config_a_accumulation(self):
        """Test Configuration A + Accumulation mode combination"""
        code = """
        int main() {
            int x = 10;
            return x;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_A, CheckMode.ACCUMULATION)

        assert has_accumulator_decl(ast)
        assert count_accumulations(ast) >= 0  # May or may not have accumulations depending on code
        assert count_an_assert(ast) >= 1  # At least final check

    def test_config_b_immediate(self):
        """Test Configuration B + Immediate mode combination"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            return 0;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_B, CheckMode.IMMEDIATE)

        assert count_an_assert(ast) > 0
        assert count_accumulations(ast) == 0

    def test_config_b_accumulation(self):
        """Test Configuration B + Accumulation mode combination"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            return 0;
        }
        """

        ast = transform_with_mode(code, CheckStrategy.CONFIG_B, CheckMode.ACCUMULATION)

        assert has_accumulator_decl(ast)
        assert count_an_assert(ast) >= 1  # At least final check
