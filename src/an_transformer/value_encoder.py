"""
Value Encoder

Encodes integer constants and variable initializations.
Converts n -> n * A where A = 58659
"""

import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable


class ValueEncoder(c_ast.NodeVisitor):
    """
    AST visitor that encodes integer constants and initializations

    Encoding rule: n -> n * A (where A = 58659)
    """

    A = 58659  # Encoding constant

    def __init__(self, symbol_table: SymbolTable):
        """
        Initialize value encoder

        Args:
            symbol_table: Symbol table to track encoded variables
        """
        self.symbol_table = symbol_table

    def encode_constant(self, value: str) -> c_ast.BinaryOp:
        """
        Encode a constant value

        Args:
            value: Constant value as string (e.g., "5", "0x10")

        Returns:
            BinaryOp node representing value * A
        """
        # Create constant node for the original value
        const_node = c_ast.Constant(type='int', value=value)

        # Use ID node for A (macro) instead of constant
        a_node = c_ast.ID(name='A')

        # Create binary operation: value * A
        encoded = c_ast.BinaryOp(
            op='*',
            left=const_node,
            right=a_node
        )

        return encoded

    def visit_Constant(self, node: c_ast.Constant):
        """
        Visit constant node and encode it

        Note: This is called for ALL constants in the AST.
        We need to be careful not to encode constants that shouldn't be encoded
        (like array indices in Phase 2).

        For Phase 1, we encode all integer constants.

        Args:
            node: Constant node

        Returns:
            Encoded constant (BinaryOp node)
        """
        # Only encode integer constants
        if node.type in ['int', 'long', 'long long', 'char']:
            # Return encoded value
            return self.encode_constant(node.value)

        # For non-integer constants, return as-is
        return node

    def visit_Decl(self, node: c_ast.Decl):
        """
        Visit declaration and encode initialization

        Args:
            node: Declaration node

        Returns:
            Modified declaration node
        """
        # If variable has initialization
        if node.init is not None:
            # If initialization is a constant, encode it
            if isinstance(node.init, c_ast.Constant):
                node.init = self.visit_Constant(node.init)
            # If initialization is an expression, visit it (will encode constants within)
            elif isinstance(node.init, (c_ast.BinaryOp, c_ast.UnaryOp)):
                # Visit the expression to encode any constants
                self.visit(node.init)
            # For ID nodes (variable references), don't encode

        # Don't call generic_visit to avoid double-visiting
        # The initialization has already been handled above
        return node

    def visit_BinaryOp(self, node: c_ast.BinaryOp):
        """
        Visit binary operation and encode constants

        Args:
            node: BinaryOp node

        Returns:
            Modified node
        """
        # Visit left operand
        if isinstance(node.left, c_ast.Constant):
            node.left = self.visit_Constant(node.left)
        else:
            self.visit(node.left)

        # Visit right operand
        if isinstance(node.right, c_ast.Constant):
            node.right = self.visit_Constant(node.right)
        else:
            self.visit(node.right)

        return node

    def visit_UnaryOp(self, node: c_ast.UnaryOp):
        """
        Visit unary operation and encode constants

        Args:
            node: UnaryOp node

        Returns:
            Modified node
        """
        # Visit the expression
        if isinstance(node.expr, c_ast.Constant):
            node.expr = self.visit_Constant(node.expr)
        else:
            self.visit(node.expr)

        return node

    def visit_Return(self, node: c_ast.Return):
        """
        Visit return statement and encode constant returns

        Special case: return 0 is not encoded (exit code should remain 0)

        Args:
            node: Return node

        Returns:
            Modified node
        """
        if node.expr is not None:
            # Special case: don't encode return 0 (exit code)
            if isinstance(node.expr, c_ast.Constant):
                if node.expr.value == '0':
                    # Don't encode return 0
                    pass
                else:
                    node.expr = self.visit_Constant(node.expr)
            else:
                self.visit(node.expr)

        return node

    def visit_Assignment(self, node: c_ast.Assignment):
        """
        Visit assignment and encode constant values

        Args:
            node: Assignment node

        Returns:
            Modified node
        """
        # Encode the right-hand side if it's a constant
        if isinstance(node.rvalue, c_ast.Constant):
            node.rvalue = self.visit_Constant(node.rvalue)
        else:
            self.visit(node.rvalue)

        # Don't encode the left-hand side (it's a variable reference)
        return node
