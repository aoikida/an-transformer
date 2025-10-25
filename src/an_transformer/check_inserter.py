"""
Check Inserter

Inserts runtime checks before decode operations.
For Phase 1, this is minimal - just provides the ability to create check nodes.
Phase 2 adds checks for pointer dereferences.
"""

import sys
from pathlib import Path
from typing import Optional

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable
from an_transformer.check_strategy import CheckStrategy
from an_transformer.check_mode import CheckMode


class CheckInserter(c_ast.NodeVisitor):
    """
    AST visitor that inserts runtime checks for AN-encoding validation

    Phase 1: Basic check creation functionality
    Phase 2: Pointer dereference checks
    Configuration A/B: Selective check insertion strategy
    Check Mode: Immediate or Accumulation
    """

    A = 58659  # Encoding constant
    ACC_VAR_NAME = "_an_acc"  # Accumulator variable name

    def __init__(
        self,
        symbol_table: SymbolTable,
        check_strategy: CheckStrategy = CheckStrategy.CONFIG_A,
        check_mode: CheckMode = CheckMode.IMMEDIATE
    ):
        """
        Initialize check inserter

        Args:
            symbol_table: Symbol table to track encoded variables
            check_strategy: Check insertion strategy (CONFIG_A or CONFIG_B)
            check_mode: Check execution mode (IMMEDIATE or ACCUMULATION)
        """
        self.symbol_table = symbol_table
        self.check_strategy = check_strategy
        self.check_mode = check_mode
        self._current_compound = None  # Track current compound statement for insertions
        self._checks_to_insert = []  # List of (position, check) tuples
        self._current_function = None  # Track current function for accumulator

    def create_check(self, var_name: str) -> c_ast.FuncCall:
        """
        Create a runtime check function call

        Args:
            var_name: Variable name to check

        Returns:
            FuncCall node for an_assert(var_name % A == 0)
        """
        # Create: var_name % A
        var_id = c_ast.ID(name=var_name)
        a_const = c_ast.Constant(type='int', value=str(self.A))
        modulo = c_ast.BinaryOp(
            op='%',
            left=var_id,
            right=a_const
        )

        # Create: (var_name % A) == 0
        zero_const = c_ast.Constant(type='int', value='0')
        condition = c_ast.BinaryOp(
            op='==',
            left=modulo,
            right=zero_const
        )

        # Create: an_assert(condition)
        func_id = c_ast.ID(name='an_assert')
        func_call = c_ast.FuncCall(
            name=func_id,
            args=c_ast.ExprList(exprs=[condition])
        )

        return func_call

    def create_check_expr(self, expr: c_ast.Node) -> c_ast.FuncCall:
        """
        Create a runtime check for an expression

        Args:
            expr: Expression to check

        Returns:
            FuncCall node for an_assert(expr % A == 0)
        """
        # Create: expr % A
        a_const = c_ast.Constant(type='int', value=str(self.A))
        modulo = c_ast.BinaryOp(
            op='%',
            left=expr,
            right=a_const
        )

        # Create: (expr % A) == 0
        zero_const = c_ast.Constant(type='int', value='0')
        condition = c_ast.BinaryOp(
            op='==',
            left=modulo,
            right=zero_const
        )

        # Create: an_assert(condition)
        func_id = c_ast.ID(name='an_assert')
        func_call = c_ast.FuncCall(
            name=func_id,
            args=c_ast.ExprList(exprs=[condition])
        )

        return func_call

    def create_accumulation(self, expr: c_ast.Node) -> c_ast.Assignment:
        """
        Create an accumulation statement for Accumulation Mode

        Args:
            expr: Expression to accumulate

        Returns:
            Assignment node for acc += expr
        """
        # Create: _an_acc += expr
        acc_id = c_ast.ID(name=self.ACC_VAR_NAME)
        assignment = c_ast.Assignment(
            op='+=',
            lvalue=acc_id,
            rvalue=expr
        )
        return assignment

    def create_accumulator_decl(self) -> c_ast.Decl:
        """
        Create accumulator variable declaration

        Returns:
            Decl node for: long long _an_acc = 0;
        """
        # Create type: long long
        type_node = c_ast.TypeDecl(
            declname=self.ACC_VAR_NAME,
            quals=[],
            type=c_ast.IdentifierType(names=['long', 'long']),
            align=None
        )

        # Create initialization: 0
        init = c_ast.Constant(type='int', value='0')

        # Create declaration
        decl = c_ast.Decl(
            name=self.ACC_VAR_NAME,
            quals=[],
            storage=[],
            funcspec=[],
            type=type_node,
            init=init,
            bitsize=None,
            align=None
        )

        return decl

    def create_final_check(self) -> c_ast.FuncCall:
        """
        Create final check for Accumulation Mode

        Returns:
            FuncCall node for: an_assert(_an_acc % A == 0)
        """
        acc_id = c_ast.ID(name=self.ACC_VAR_NAME)
        return self.create_check_expr(acc_id)

    def _insert_check_or_accumulation(self, expr: c_ast.Node) -> c_ast.Node:
        """
        Insert check based on check mode

        Args:
            expr: Expression to check

        Returns:
            Check statement (immediate) or accumulation statement
        """
        if self.check_mode == CheckMode.IMMEDIATE:
            return self.create_check_expr(expr)
        else:  # ACCUMULATION
            return self.create_accumulation(expr)

    def _is_pointer_dereference(self, node: c_ast.Node) -> bool:
        """
        Check if node is a pointer dereference (*p)

        Args:
            node: AST node to check

        Returns:
            True if node is a dereference of a pointer variable
        """
        if isinstance(node, c_ast.UnaryOp) and node.op == '*':
            # Check if the operand is a variable that's a pointer
            if isinstance(node.expr, c_ast.ID):
                return self.symbol_table.is_pointer(node.expr.name)
        return False

    def _contains_pointer_dereference(self, node: c_ast.Node) -> list:
        """
        Find all pointer dereferences within an expression tree

        Args:
            node: AST node to search

        Returns:
            List of dereference nodes found
        """
        dereferences = []

        if self._is_pointer_dereference(node):
            dereferences.append(node)

        # Recursively search in binary operations
        if isinstance(node, c_ast.BinaryOp):
            dereferences.extend(self._contains_pointer_dereference(node.left))
            dereferences.extend(self._contains_pointer_dereference(node.right))

        # Search in unary operations (but not the dereference itself)
        elif isinstance(node, c_ast.UnaryOp) and node.op != '*':
            dereferences.extend(self._contains_pointer_dereference(node.expr))

        return dereferences

    def _is_array_access(self, node: c_ast.Node) -> bool:
        """
        Check if node is an array access (arr[i] or matrix[i][j])

        Args:
            node: AST node to check

        Returns:
            True if node is an array access to an encoded array
        """
        if isinstance(node, c_ast.ArrayRef):
            # Find the base array name by traversing nested ArrayRef
            current = node
            while isinstance(current, c_ast.ArrayRef):
                current = current.name

            # Check if base is an ID and if it's an array in symbol table
            if isinstance(current, c_ast.ID):
                return self.symbol_table.is_array(current.name)
        return False

    def _contains_array_access(self, node: c_ast.Node) -> list:
        """
        Find all array accesses within an expression tree

        Args:
            node: AST node to search

        Returns:
            List of ArrayRef nodes found
        """
        accesses = []

        if self._is_array_access(node):
            accesses.append(node)

        # Recursively search in binary operations
        if isinstance(node, c_ast.BinaryOp):
            accesses.extend(self._contains_array_access(node.left))
            accesses.extend(self._contains_array_access(node.right))

        # Search in unary operations
        elif isinstance(node, c_ast.UnaryOp):
            accesses.extend(self._contains_array_access(node.expr))

        # Search in array subscript (don't search the array itself again)
        elif isinstance(node, c_ast.ArrayRef):
            # Only search in the subscript expression, not the array name
            if node.subscript:
                accesses.extend(self._contains_array_access(node.subscript))

        return accesses

    def visit_Compound(self, node: c_ast.Compound) -> c_ast.Compound:
        """
        Visit compound statement (block)

        Phase 2: Insert checks for pointer dereferences and array accesses
        Configuration A: Check after loads AND before stores
        Configuration B: Check ONLY before stores

        Args:
            node: Compound node

        Returns:
            Modified compound node with checks inserted
        """
        if node.block_items is None:
            return node

        new_items = []

        for item in node.block_items:
            # Configuration A: Insert checks after loads (reads from memory)
            # Configuration B: Skip load checks (rely on error propagation)
            if self.check_strategy == CheckStrategy.CONFIG_A:
                # Check for pointer dereference read: int y = *p; or int y = *p + 5;
                # Check for array access read: int y = arr[i]; or int y = arr[i] + 5;
                if isinstance(item, c_ast.Decl) and item.init:
                    # Find all dereferences in the initialization expression
                    dereferences = self._contains_pointer_dereference(item.init)
                    for deref in dereferences:
                        check = self._insert_check_or_accumulation(deref)
                        new_items.append(check)

                    # Find all array accesses in the initialization expression
                    array_accesses = self._contains_array_access(item.init)
                    for access in array_accesses:
                        check = self._insert_check_or_accumulation(access)
                        new_items.append(check)

                # Check for pointer dereference in assignment: y = *p; or y = *p + 5;
                # Check for array access in assignment: y = arr[i]; or y = arr[i] + 5;
                elif isinstance(item, c_ast.Assignment):
                    # Check for dereferences in rvalue (read)
                    dereferences = self._contains_pointer_dereference(item.rvalue)
                    for deref in dereferences:
                        check = self._insert_check_or_accumulation(deref)
                        new_items.append(check)

                    # Check for array accesses in rvalue (read)
                    array_accesses = self._contains_array_access(item.rvalue)
                    for access in array_accesses:
                        check = self._insert_check_or_accumulation(access)
                        new_items.append(check)

            # Both configurations: Insert checks before stores (writes to memory)
            if isinstance(item, c_ast.Assignment):
                # Check for pointer dereference write: *p = value;
                if self._is_pointer_dereference(item.lvalue):
                    # Check before write
                    check_rvalue = self._insert_check_or_accumulation(item.rvalue)
                    new_items.append(check_rvalue)
                    # Add the assignment
                    new_items.append(item)
                    # Check after write (only in Config A, but this is the loaded value)
                    if self.check_strategy == CheckStrategy.CONFIG_A:
                        check = self._insert_check_or_accumulation(item.lvalue)
                        new_items.append(check)
                    # Continue to next item (already added)
                    self.generic_visit(item)
                    continue

                # Check for array access write: arr[i] = value;
                if self._is_array_access(item.lvalue):
                    # Check before write
                    check_rvalue = self._insert_check_or_accumulation(item.rvalue)
                    new_items.append(check_rvalue)
                    # Add the assignment
                    new_items.append(item)
                    # Check after write (only in Config A, but this is the loaded value)
                    if self.check_strategy == CheckStrategy.CONFIG_A:
                        check = self._insert_check_or_accumulation(item.lvalue)
                        new_items.append(check)
                    # Continue to next item (already added)
                    self.generic_visit(item)
                    continue

            # Add the original item
            new_items.append(item)
            # Visit children
            self.generic_visit(item)

        node.block_items = new_items
        return node

    def visit_Assignment(self, node: c_ast.Assignment) -> c_ast.Assignment:
        """
        Visit assignment node

        Phase 2: Checks are inserted at Compound level, not here

        Args:
            node: Assignment node

        Returns:
            Node (unchanged)
        """
        # Continue visiting children
        self.generic_visit(node)
        return node

    def visit_FuncDef(self, node: c_ast.FuncDef) -> c_ast.FuncDef:
        """
        Visit function definition

        For Accumulation Mode:
        - Insert accumulator variable at the beginning of the function
        - Insert final check before all return statements

        Args:
            node: FuncDef node

        Returns:
            Modified function definition
        """
        self._current_function = node

        # Enter function scope (must match TypeConverter scope management)
        self.symbol_table.enter_scope()

        try:
            if self.check_mode == CheckMode.ACCUMULATION:
                # Insert accumulator variable at the beginning
                if node.body and node.body.block_items:
                    acc_decl = self.create_accumulator_decl()
                    node.body.block_items.insert(0, acc_decl)

                    # Insert final checks before all return statements
                    self._insert_final_checks_before_returns(node.body)

            # Visit children
            self.generic_visit(node)
        finally:
            # Exit scope - symbols are persisted in _persistent_symbols
            self.symbol_table.exit_scope()

        self._current_function = None
        return node

    def _insert_final_checks_before_returns(self, node: c_ast.Node) -> None:
        """
        Insert final accumulator checks before all return statements

        Args:
            node: AST node to traverse
        """
        if isinstance(node, c_ast.Return):
            # This should be handled at the Compound level
            return

        if isinstance(node, c_ast.Compound):
            if node.block_items:
                new_items = []
                for item in node.block_items:
                    if isinstance(item, c_ast.Return):
                        # Insert final check before return
                        final_check = self.create_final_check()
                        new_items.append(final_check)
                        new_items.append(item)
                    else:
                        new_items.append(item)
                        # Recursively process nested compounds
                        self._insert_final_checks_before_returns(item)
                node.block_items = new_items
        else:
            # Recursively visit all children
            for child_name, child in node.children():
                if child:
                    self._insert_final_checks_before_returns(child)

    def visit_FuncCall(self, node: c_ast.FuncCall) -> c_ast.FuncCall:
        """
        Visit function call node

        For Phase 1, no special processing is done.
        Phase 2 will add checks for external function calls.

        Args:
            node: FuncCall node

        Returns:
            Node (unchanged in Phase 1)
        """
        # Continue visiting children
        self.generic_visit(node)
        return node
