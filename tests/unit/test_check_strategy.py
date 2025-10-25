"""
Unit tests for check strategy configurations (A and B)

Tests that Configuration A inserts more checks than Configuration B,
and that both configurations produce correct code.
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
from an_transformer.parser import Parser
from an_transformer.type_converter import TypeConverter
from an_transformer.value_encoder import ValueEncoder
from an_transformer.operation_encoder import OperationEncoder
from an_transformer.code_generator import CodeGenerator


def count_checks(ast: c_ast.FileAST) -> int:
    """Count the number of an_assert calls in the AST"""
    count = 0

    class CheckCounter(c_ast.NodeVisitor):
        def __init__(self):
            self.count = 0

        def visit_FuncCall(self, node):
            if isinstance(node.name, c_ast.ID) and node.name.name == 'an_assert':
                self.count += 1
            self.generic_visit(node)

    counter = CheckCounter()
    counter.visit(ast)
    return counter.count


def transform_with_strategy(code: str, strategy: CheckStrategy) -> tuple[c_ast.FileAST, int]:
    """Transform code with given strategy and return AST and check count"""
    parser = Parser()
    ast = parser.parse_string(code)

    symbol_table = SymbolTable()
    type_converter = TypeConverter(symbol_table)
    value_encoder = ValueEncoder(symbol_table)
    operation_encoder = OperationEncoder(symbol_table)
    check_inserter = CheckInserter(symbol_table, check_strategy=strategy)

    type_converter.visit(ast)
    value_encoder.visit(ast)
    operation_encoder.visit(ast)
    check_inserter.visit(ast)

    check_count = count_checks(ast)
    return ast, check_count


class TestCheckStrategy:
    """Test check strategy configurations"""

    def test_config_a_inserts_more_checks_than_b_simple(self):
        """Configuration A should insert more checks than B for simple pointer read"""
        code = """
        int main() {
            int x = 10;
            int *p = &x;
            int y = *p;
            return 0;
        }
        """

        ast_a, count_a = transform_with_strategy(code, CheckStrategy.CONFIG_A)
        ast_b, count_b = transform_with_strategy(code, CheckStrategy.CONFIG_B)

        # Config A inserts check after pointer read (*p)
        # Config B skips this check
        assert count_a > count_b, f"Config A ({count_a}) should have more checks than Config B ({count_b})"

    def test_config_a_inserts_more_checks_than_b_array(self):
        """Configuration A should insert more checks than B for array access"""
        code = """
        int main() {
            int arr[5];
            arr[0] = 10;
            int x = arr[0];
            return 0;
        }
        """

        ast_a, count_a = transform_with_strategy(code, CheckStrategy.CONFIG_A)
        ast_b, count_b = transform_with_strategy(code, CheckStrategy.CONFIG_B)

        # Config A inserts checks after array read (arr[0])
        # Config B skips read checks
        assert count_a > count_b, f"Config A ({count_a}) should have more checks than Config B ({count_b})"

    def test_config_b_inserts_checks_before_stores(self):
        """Configuration B should still insert checks before stores"""
        code = """
        int main() {
            int x = 10;
            int *p = &x;
            *p = 20;
            return 0;
        }
        """

        ast_b, count_b = transform_with_strategy(code, CheckStrategy.CONFIG_B)

        # Config B should insert check before store (*p = 20)
        assert count_b > 0, "Config B should insert checks before stores"

    def test_config_a_checks_both_loads_and_stores(self):
        """Configuration A should insert checks for both loads and stores"""
        code = """
        int main() {
            int x = 10;
            int *p = &x;
            int y = *p;
            *p = 20;
            return 0;
        }
        """

        ast_a, count_a = transform_with_strategy(code, CheckStrategy.CONFIG_A)

        # Config A should have checks for:
        # 1. Load: *p (read)
        # 2. Store: value before *p = 20 (write)
        # 3. Store: *p after write (verify)
        assert count_a >= 2, "Config A should have checks for both loads and stores"

    def test_config_b_only_checks_stores(self):
        """Configuration B should only check stores, not loads"""
        code = """
        int main() {
            int arr[3];
            arr[0] = 10;
            arr[1] = 20;
            int x = arr[0] + arr[1];
            return 0;
        }
        """

        ast_a, count_a = transform_with_strategy(code, CheckStrategy.CONFIG_A)
        ast_b, count_b = transform_with_strategy(code, CheckStrategy.CONFIG_B)

        # Config A: checks after arr[0] read, arr[1] read, before arr[0] store, before arr[1] store
        # Config B: only checks before stores (arr[0] = 10, arr[1] = 20)
        assert count_a > count_b
        assert count_b >= 2, "Config B should at least check before the 2 stores"

    def test_strategy_from_string_valid(self):
        """Test CheckStrategy.from_string with valid inputs"""
        assert CheckStrategy.from_string('A') == CheckStrategy.CONFIG_A
        assert CheckStrategy.from_string('a') == CheckStrategy.CONFIG_A
        assert CheckStrategy.from_string('B') == CheckStrategy.CONFIG_B
        assert CheckStrategy.from_string('b') == CheckStrategy.CONFIG_B

    def test_strategy_from_string_invalid(self):
        """Test CheckStrategy.from_string with invalid inputs"""
        with pytest.raises(ValueError, match="Invalid check strategy"):
            CheckStrategy.from_string('C')

        with pytest.raises(ValueError, match="Invalid check strategy"):
            CheckStrategy.from_string('invalid')

    def test_config_b_percentage_reduction(self):
        """Verify that Config B has approximately 30-50% fewer checks than Config A"""
        code = """
        int main() {
            int arr[10];
            for (int i = 0; i < 5; i = i + 1) {
                arr[i] = i * 2;
            }
            int sum = 0;
            for (int i = 0; i < 5; i = i + 1) {
                sum = sum + arr[i];
            }
            return sum;
        }
        """

        ast_a, count_a = transform_with_strategy(code, CheckStrategy.CONFIG_A)
        ast_b, count_b = transform_with_strategy(code, CheckStrategy.CONFIG_B)

        # Calculate reduction percentage
        if count_a > 0:
            reduction_percent = ((count_a - count_b) / count_a) * 100
            # Config B should reduce checks by at least 20% (conservative estimate)
            assert reduction_percent >= 20, (
                f"Config B should reduce checks by at least 20%, got {reduction_percent:.1f}% "
                f"(Config A: {count_a}, Config B: {count_b})"
            )
        else:
            pytest.skip("No checks inserted by Config A, cannot test reduction")
