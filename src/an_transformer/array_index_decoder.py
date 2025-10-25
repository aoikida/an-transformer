"""
Array Index Decoder

Automatically decodes encoded variables when used as array subscripts.

This solves the Phase 2 limitation where encoded loop variables cannot be used
as array indices. For example:

    for (i = 0; i < 5; i = i + 1) {
        arr[i] = 10;  // i is encoded, needs decode: arr[i / A]
    }

Without this decoder, arr[i] becomes arr[i * A] which causes out-of-bounds access.
"""

import sys
from pathlib import Path
from typing import Optional

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable


class ArrayIndexDecoder(c_ast.NodeVisitor):
    """
    AST visitor that decodes variables used as array subscripts

    Transformation:
    - arr[i] where i is encoded -> arr[i / A]
    - matrix[i][j] where both encoded -> matrix[i / A][j / A]
    """

    A = 58659  # Encoding constant

    def __init__(self, symbol_table: SymbolTable):
        """
        Initialize array index decoder

        Args:
            symbol_table: Symbol table to check if variables are encoded
        """
        self.symbol_table = symbol_table

    def visit_FuncDef(self, node: c_ast.FuncDef) -> c_ast.FuncDef:
        """
        Visit function definition

        Args:
            node: FuncDef node

        Returns:
            Modified node
        """
        # Enter function scope (must match TypeConverter scope management)
        self.symbol_table.enter_scope()

        try:
            # Visit children
            self.generic_visit(node)
        finally:
            # Exit scope - symbols are persisted in _persistent_symbols
            self.symbol_table.exit_scope()

        return node

    def visit_ArrayRef(self, node: c_ast.ArrayRef) -> c_ast.ArrayRef:
        """
        Visit array reference and decode subscript if needed

        Args:
            node: ArrayRef node (e.g., arr[i])

        Returns:
            Modified ArrayRef with decoded subscript
        """
        # First, recursively visit the array name (for multi-dimensional arrays)
        if isinstance(node.name, c_ast.ArrayRef):
            node.name = self.visit_ArrayRef(node.name)
        else:
            self.visit(node.name)

        # Check if subscript needs decoding
        if isinstance(node.subscript, c_ast.ID):
            var_name = node.subscript.name

            # Check if this variable is encoded
            if var_name in self.symbol_table and self.symbol_table.is_encoded(var_name):
                # Decode the subscript: i / A
                a_id = c_ast.ID(name='A')
                decoded_subscript = c_ast.BinaryOp(
                    op='/',
                    left=node.subscript,
                    right=a_id,
                    coord=node.subscript.coord
                )
                node.subscript = decoded_subscript

        # Handle subscript expressions (e.g., arr[i + 1])
        elif isinstance(node.subscript, c_ast.BinaryOp):
            # Visit the subscript expression to handle nested operations
            self.visit(node.subscript)

        # Handle other subscript types
        else:
            self.visit(node.subscript)

        return node

    def visit_FuncCall(self, node: c_ast.FuncCall) -> c_ast.FuncCall:
        """
        Visit function call and process arguments

        Args:
            node: FuncCall node

        Returns:
            Node (unchanged, but children visited)
        """
        # Visit arguments
        if node.args:
            self.visit(node.args)
        return node

    def visit_Assignment(self, node: c_ast.Assignment) -> c_ast.Assignment:
        """
        Visit assignment and process both sides

        Args:
            node: Assignment node

        Returns:
            Modified node
        """
        # Visit left side (may contain array references)
        if isinstance(node.lvalue, c_ast.ArrayRef):
            node.lvalue = self.visit_ArrayRef(node.lvalue)
        else:
            self.visit(node.lvalue)

        # Visit right side (may contain array references)
        if isinstance(node.rvalue, c_ast.ArrayRef):
            node.rvalue = self.visit_ArrayRef(node.rvalue)
        elif isinstance(node.rvalue, c_ast.BinaryOp):
            self.visit(node.rvalue)
        else:
            self.visit(node.rvalue)

        return node

    def visit_Decl(self, node: c_ast.Decl) -> c_ast.Decl:
        """
        Visit declaration and process initialization

        Args:
            node: Decl node

        Returns:
            Modified node
        """
        if node.init:
            if isinstance(node.init, c_ast.ArrayRef):
                node.init = self.visit_ArrayRef(node.init)
            else:
                self.visit(node.init)

        return node

    def visit_BinaryOp(self, node: c_ast.BinaryOp) -> c_ast.BinaryOp:
        """
        Visit binary operation and process operands

        Args:
            node: BinaryOp node

        Returns:
            Modified node
        """
        # Visit left operand
        if isinstance(node.left, c_ast.ArrayRef):
            node.left = self.visit_ArrayRef(node.left)
        elif isinstance(node.left, c_ast.BinaryOp):
            node.left = self.visit_BinaryOp(node.left)
        else:
            self.visit(node.left)

        # Visit right operand
        if isinstance(node.right, c_ast.ArrayRef):
            node.right = self.visit_ArrayRef(node.right)
        elif isinstance(node.right, c_ast.BinaryOp):
            node.right = self.visit_BinaryOp(node.right)
        else:
            self.visit(node.right)

        return node

    def visit_UnaryOp(self, node: c_ast.UnaryOp) -> c_ast.UnaryOp:
        """
        Visit unary operation and process operand

        Args:
            node: UnaryOp node

        Returns:
            Modified node
        """
        if isinstance(node.expr, c_ast.ArrayRef):
            node.expr = self.visit_ArrayRef(node.expr)
        else:
            self.visit(node.expr)

        return node

    def visit_Return(self, node: c_ast.Return) -> c_ast.Return:
        """
        Visit return statement and process expression

        Args:
            node: Return node

        Returns:
            Modified node
        """
        if node.expr:
            if isinstance(node.expr, c_ast.ArrayRef):
                node.expr = self.visit_ArrayRef(node.expr)
            else:
                self.visit(node.expr)

        return node

    def visit_If(self, node: c_ast.If) -> c_ast.If:
        """
        Visit if statement and process condition and bodies

        Args:
            node: If node

        Returns:
            Modified node
        """
        # Visit condition
        if isinstance(node.cond, c_ast.ArrayRef):
            node.cond = self.visit_ArrayRef(node.cond)
        else:
            self.visit(node.cond)

        # Visit if-body
        if node.iftrue:
            self.visit(node.iftrue)

        # Visit else-body
        if node.iffalse:
            self.visit(node.iffalse)

        return node

    def visit_For(self, node: c_ast.For) -> c_ast.For:
        """
        Visit for loop and process all parts

        Args:
            node: For node

        Returns:
            Modified node
        """
        # Visit init
        if node.init:
            self.visit(node.init)

        # Visit condition
        if node.cond:
            if isinstance(node.cond, c_ast.ArrayRef):
                node.cond = self.visit_ArrayRef(node.cond)
            else:
                self.visit(node.cond)

        # Visit next (increment)
        if node.next:
            self.visit(node.next)

        # Visit body
        if node.stmt:
            self.visit(node.stmt)

        return node

    def visit_While(self, node: c_ast.While) -> c_ast.While:
        """
        Visit while loop and process condition and body

        Args:
            node: While node

        Returns:
            Modified node
        """
        # Visit condition
        if isinstance(node.cond, c_ast.ArrayRef):
            node.cond = self.visit_ArrayRef(node.cond)
        else:
            self.visit(node.cond)

        # Visit body
        if node.stmt:
            self.visit(node.stmt)

        return node
