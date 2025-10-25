"""
Operation Encoder

Transforms arithmetic operations to work with AN-encoded values.

Transformation rules:
- Addition (+): a + b -> a_enc + b_enc (preserves encoding)
- Subtraction (-): a - b -> a_enc - b_enc (preserves encoding)
- Multiplication (*): a * b -> (a_enc * b_enc) / A
- Division (/): a / b -> (a_enc * A) / b_enc
- Comparison (==, !=, <, >, <=, >=): work directly on encoded values
"""

import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable


class OperationEncoder(c_ast.NodeVisitor):
    """
    AST visitor that transforms arithmetic operations for AN-encoding
    """

    A = 58659  # Encoding constant

    def __init__(self, symbol_table: SymbolTable):
        """
        Initialize operation encoder

        Args:
            symbol_table: Symbol table to track encoded variables
        """
        self.symbol_table = symbol_table

    def visit_BinaryOp(self, node: c_ast.BinaryOp):
        """
        Visit binary operation and transform if needed

        Args:
            node: BinaryOp node

        Returns:
            Transformed node (or original if no transformation needed)
        """
        # First, recursively visit children to handle nested operations
        if isinstance(node.left, c_ast.BinaryOp):
            node.left = self.visit_BinaryOp(node.left)
        else:
            self.visit(node.left)

        if isinstance(node.right, c_ast.BinaryOp):
            node.right = self.visit_BinaryOp(node.right)
        else:
            self.visit(node.right)

        # Transform based on operation type
        if node.op == '+':
            # Addition: a + b -> a_enc + b_enc (no change needed)
            return node

        elif node.op == '-':
            # Subtraction: a - b -> a_enc - b_enc (no change needed)
            return node

        elif node.op == '*':
            # Check if this is already an encoded constant (n * A)
            # If right operand is ID 'A', this is from ValueEncoder - don't transform
            if isinstance(node.right, c_ast.ID) and node.right.name == 'A':
                return node

            # Check if left operand is ID 'A' (A * n form)
            if isinstance(node.left, c_ast.ID) and node.left.name == 'A':
                return node

            # Multiplication: a * b -> (a_enc * b_enc) / A
            # Create: (a_enc * b_enc) / A
            mult_result = c_ast.BinaryOp(
                op='*',
                left=node.left,
                right=node.right,
                coord=node.coord
            )

            # Divide by A (use ID node for macro)
            a_id = c_ast.ID(name='A')
            result = c_ast.BinaryOp(
                op='/',
                left=mult_result,
                right=a_id,
                coord=node.coord
            )

            return result

        elif node.op == '/':
            # Division: a / b -> (a_enc * A) / b_enc
            # Create: a_enc * A (use ID node for macro)
            a_id = c_ast.ID(name='A')
            mult_by_a = c_ast.BinaryOp(
                op='*',
                left=node.left,
                right=a_id,
                coord=node.coord
            )

            # Create: (a_enc * A) / b_enc
            result = c_ast.BinaryOp(
                op='/',
                left=mult_by_a,
                right=node.right,
                coord=node.coord
            )

            return result

        elif node.op in ['==', '!=', '<', '>', '<=', '>=']:
            # Comparison operations: work directly on encoded values
            # No transformation needed
            return node

        elif node.op == '%':
            # Modulo: For Phase 1, we'll leave as-is
            # Note: This may not preserve encoding correctly
            # TODO: Handle in Phase 3 or warn user
            return node

        elif node.op in ['&', '|', '^', '<<', '>>']:
            # Phase 2: Bitwise operations require decode-operate-encode pattern
            return self._transform_bitwise_op(node)

        else:
            # Other operations - leave as-is
            return node

    def _transform_bitwise_op(self, node: c_ast.BinaryOp):
        """
        Transform bitwise operation using decode-operate-encode pattern

        Pattern: a & b -> ((a_enc / A) & (b_enc / A)) * A

        For shift operations (<<, >>), the shift amount is NOT decoded:
        a << n -> ((a_enc / A) << n) * A

        Args:
            node: BinaryOp node with bitwise operator

        Returns:
            Transformed expression with decode-operate-encode
        """
        # Create decode expressions
        a_id = c_ast.ID(name='A')

        # Decode left operand: left_enc / A
        left_decoded = c_ast.BinaryOp(
            op='/',
            left=node.left,
            right=a_id,
            coord=node.coord
        )

        # For shift operations, decode right operand to get actual shift amount
        # (shift amount should be the raw value, not encoded)
        if node.op in ['<<', '>>']:
            # Decode shift amount: shift_enc / A
            right_decoded = c_ast.BinaryOp(
                op='/',
                left=node.right,
                right=a_id,
                coord=node.coord
            )
            right_operand = right_decoded
        else:
            # Decode right operand: right_enc / A
            right_decoded = c_ast.BinaryOp(
                op='/',
                left=node.right,
                right=a_id,
                coord=node.coord
            )
            right_operand = right_decoded

        # Perform bitwise operation on decoded values
        bitwise_result = c_ast.BinaryOp(
            op=node.op,
            left=left_decoded,
            right=right_operand,
            coord=node.coord
        )

        # Encode result: result * A
        encoded_result = c_ast.BinaryOp(
            op='*',
            left=bitwise_result,
            right=c_ast.ID(name='A'),
            coord=node.coord
        )

        return encoded_result

    def visit_UnaryOp(self, node: c_ast.UnaryOp):
        """
        Visit unary operation

        Args:
            node: UnaryOp node

        Returns:
            Node (unary operations generally don't need transformation)
        """
        # Recursively visit the expression
        self.visit(node.expr)

        # Phase 2: Handle bitwise NOT (~)
        if node.op == '~':
            return self._transform_bitwise_not(node)

        # Unary operations like - (negation) work fine with encoded values
        # -a_enc is still a valid encoded value (-(a*A) = (-a)*A)
        return node

    def _transform_bitwise_not(self, node: c_ast.UnaryOp):
        """
        Transform bitwise NOT operation using decode-operate-encode pattern

        Pattern: ~a -> (~(a_enc / A)) * A

        Args:
            node: UnaryOp node with ~ operator

        Returns:
            Transformed expression with decode-operate-encode
        """
        a_id = c_ast.ID(name='A')

        # Decode operand: expr_enc / A
        decoded = c_ast.BinaryOp(
            op='/',
            left=node.expr,
            right=a_id,
            coord=node.coord
        )

        # Apply bitwise NOT to decoded value
        not_result = c_ast.UnaryOp(
            op='~',
            expr=decoded,
            coord=node.coord
        )

        # Encode result: result * A
        encoded_result = c_ast.BinaryOp(
            op='*',
            left=not_result,
            right=c_ast.ID(name='A'),
            coord=node.coord
        )

        return encoded_result

    def visit_Assignment(self, node: c_ast.Assignment):
        """
        Visit assignment and transform right-hand side

        Args:
            node: Assignment node

        Returns:
            Modified node
        """
        # Transform the right-hand side expression
        if isinstance(node.rvalue, c_ast.BinaryOp):
            node.rvalue = self.visit_BinaryOp(node.rvalue)
        elif isinstance(node.rvalue, c_ast.UnaryOp):
            node.rvalue = self.visit_UnaryOp(node.rvalue)
        else:
            self.visit(node.rvalue)

        # Don't transform left-hand side (it's a variable reference)
        return node

    def visit_Return(self, node: c_ast.Return):
        """
        Visit return statement and transform expression

        Args:
            node: Return node

        Returns:
            Modified node
        """
        if node.expr is not None:
            if isinstance(node.expr, c_ast.BinaryOp):
                node.expr = self.visit_BinaryOp(node.expr)
            elif isinstance(node.expr, c_ast.UnaryOp):
                node.expr = self.visit_UnaryOp(node.expr)
            else:
                self.visit(node.expr)

        return node

    def visit_Decl(self, node: c_ast.Decl):
        """
        Visit declaration and transform initialization expression

        Args:
            node: Declaration node

        Returns:
            Modified node
        """
        if node.init is not None:
            if isinstance(node.init, c_ast.BinaryOp):
                node.init = self.visit_BinaryOp(node.init)
            elif isinstance(node.init, c_ast.UnaryOp):
                node.init = self.visit_UnaryOp(node.init)
            else:
                self.visit(node.init)

        return node

    def visit_If(self, node: c_ast.If):
        """
        Visit if statement and transform condition

        Args:
            node: If node

        Returns:
            Modified node
        """
        # Transform condition (may contain comparisons)
        if isinstance(node.cond, c_ast.BinaryOp):
            node.cond = self.visit_BinaryOp(node.cond)
        else:
            self.visit(node.cond)

        # Visit if-body and else-body
        if node.iftrue:
            self.visit(node.iftrue)
        if node.iffalse:
            self.visit(node.iffalse)

        return node
