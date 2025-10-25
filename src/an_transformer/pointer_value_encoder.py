"""
Pointer Value Encoder (Phase 3)

Encodes pointer values (addresses) themselves using AN-Encoding to detect
pointer corruption that could lead to Silent Data Corruption (SDC).

This module transforms pointer operations:
- Pointer declarations: int *p → long long p_enc
- Address-of operator: &x → an_encode_ptr(&x_enc)
- Dereference operator: *p → *an_decode_ptr(p_enc)
- Pointer assignment: p1 = p2 → p1_enc = p2_enc
"""

import sys
from pathlib import Path
from typing import Optional

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable
from an_transformer.pointer_encoding_strategy import (
    PointerEncodingConfig,
    PointerCategory
)


class PointerValueEncoder(c_ast.NodeVisitor):
    """
    AST visitor that encodes pointer values for Phase 3

    Phase 2: Pointer values NOT encoded
        int *p → long long *p (pointer value is plain address)

    Phase 3: Pointer values ARE encoded
        int *p → long long p_enc (pointer value is encoded with A)

    Examples:
        # Input
        int x = 10;
        int *p = &x;
        int y = *p;

        # Phase 3 output (SELECTIVE mode)
        long long x_enc = 10 * A;
        long long p_enc = an_encode_ptr(&x_enc);

        an_assert(p_enc % A == 0);
        long long y_enc = *an_decode_ptr(p_enc);
    """

    def __init__(
        self,
        symbol_table: SymbolTable,
        config: PointerEncodingConfig
    ):
        """
        Initialize PointerValueEncoder

        Args:
            symbol_table: Symbol table for tracking variable information
            config: Pointer encoding configuration (NONE/ALL/SELECTIVE)
        """
        self.symbol_table = symbol_table
        self.config = config

    def visit_FuncDef(self, node: c_ast.FuncDef):
        """
        Visit function definition and manage scope

        Args:
            node: Function definition node

        Returns:
            Node (unchanged)
        """
        # Enter function scope (re-enabled with persistent symbol table)
        # Symbols defined in TypeConverter are available via _persistent_symbols
        self.symbol_table.enter_scope()

        try:
            # Visit children (function body)
            self.generic_visit(node)
        finally:
            # Exit scope - not needed for symbol persistence but maintains symmetry
            self.symbol_table.exit_scope()

        return node

    def _is_pointer_decl(self, node: c_ast.Decl) -> bool:
        """
        Check if a declaration is a pointer declaration

        Args:
            node: Declaration node

        Returns:
            True if this is a pointer declaration

        Examples:
            int *p;     → True
            int x;      → False
            int arr[10]; → False
        """
        return isinstance(node.type, c_ast.PtrDecl)

    def _should_encode_this_pointer(self, node: c_ast.Decl) -> bool:
        """
        Determine if this pointer should be value-encoded based on configuration

        Args:
            node: Pointer declaration node

        Returns:
            True if this pointer's value should be encoded

        Examples:
            NONE strategy → Always False (Phase 2 behavior)
            ALL strategy → Always True
            SELECTIVE strategy → True if category is LOCAL/PARAMETER/STRUCT_POINTER
        """
        # Phase 3 disabled
        if not self.config.is_phase3_enabled():
            return False

        # Determine pointer category
        category = self._determine_category(node)

        # Check if this category should be encoded
        return self.config.should_encode_pointer(category)

    def _determine_category(self, node: c_ast.Decl) -> PointerCategory:
        """
        Determine the category of a pointer

        Args:
            node: Pointer declaration node

        Returns:
            PointerCategory enum value

        Examples:
            int *p; (in function) → LOCAL
            void func(int *p)     → PARAMETER
            int *global_p;        → GLOBAL
            struct Node *p;       → STRUCT_POINTER
            void *p;              → VOID_POINTER
        """
        # Check if symbol exists in symbol table
        symbol = self.symbol_table.get_symbol(node.name)

        # 1. Check if function parameter
        if symbol and symbol.is_function_param:
            return PointerCategory.PARAMETER

        # 2. Check if global scope (using scope_depth field)
        if symbol and hasattr(symbol, 'scope_depth'):
            if symbol.scope_depth == 1:  # Global scope
                return PointerCategory.GLOBAL

        # 3. Check pointer type for special categories
        if self._is_void_pointer(node.type):
            return PointerCategory.VOID_POINTER

        if self._is_function_pointer(node.type):
            return PointerCategory.FUNCTION_POINTER

        if self._is_struct_pointer(node.type):
            return PointerCategory.STRUCT_POINTER

        # 4. Default: LOCAL (local variable in function scope)
        return PointerCategory.LOCAL

    def _is_void_pointer(self, node_type: c_ast.PtrDecl) -> bool:
        """
        Check if pointer is void*

        Args:
            node_type: Pointer type node

        Returns:
            True if this is void*
        """
        if not isinstance(node_type, c_ast.PtrDecl):
            return False

        type_decl = node_type.type
        if isinstance(type_decl, c_ast.TypeDecl):
            if isinstance(type_decl.type, c_ast.IdentifierType):
                return 'void' in type_decl.type.names

        return False

    def _is_function_pointer(self, node_type: c_ast.PtrDecl) -> bool:
        """
        Check if pointer is a function pointer

        Args:
            node_type: Pointer type node

        Returns:
            True if this is a function pointer

        Examples:
            int (*func_ptr)(int, int) → True
            int *p → False
        """
        if not isinstance(node_type, c_ast.PtrDecl):
            return False

        # Function pointers have FuncDecl inside PtrDecl
        return isinstance(node_type.type, c_ast.FuncDecl)

    def _is_struct_pointer(self, node_type: c_ast.PtrDecl) -> bool:
        """
        Check if pointer points to a struct

        Args:
            node_type: Pointer type node

        Returns:
            True if this is struct*

        Examples:
            struct Node *p → True
            int *p → False
        """
        if not isinstance(node_type, c_ast.PtrDecl):
            return False

        type_decl = node_type.type
        if isinstance(type_decl, c_ast.TypeDecl):
            if isinstance(type_decl.type, c_ast.Struct):
                return True

        return False

    def visit_Decl(self, node: c_ast.Decl):
        """
        Transform pointer declarations to encoded form

        Args:
            node: Declaration node

        Returns:
            Transformed declaration node

        Examples:
            Input:  int *p = &x;
            Output: long long p_enc = an_encode_ptr(&x_enc);

            Input:  int *p = NULL;
            Output: long long p_enc = 0;

            Input:  int *p;
            Output: long long p_enc;
        """
        # Continue visiting children first
        self.generic_visit(node)

        # Not a pointer declaration - return as-is
        if not self._is_pointer_decl(node):
            return node

        # Determine category for this pointer
        category = self._determine_category(node)

        # Update symbol table with category information
        symbol = self.symbol_table.get_symbol(node.name)
        if symbol and symbol.is_pointer:
            symbol.pointer_category = category
            # Determine if this pointer should be value-encoded
            should_encode = self.config.should_encode_pointer(category)
            symbol.pointer_value_encoded = should_encode

            # If should encode, transform the declaration
            if should_encode:
                # Transform in-place by replacing node attributes
                transformed = self._convert_pointer_type_to_encoded(node)
                node.name = transformed.name
                node.type = transformed.type
                node.init = transformed.init

        return node

    def _convert_pointer_type_to_encoded(self, node: c_ast.Decl) -> c_ast.Decl:
        """
        Convert pointer type declaration to encoded form

        Args:
            node: Pointer declaration node (e.g., int *p = &x;)

        Returns:
            Encoded declaration node (e.g., long long p_enc = an_encode_ptr(&x_enc);)

        Transformation:
            Type: int* → long long
            Name: p → p_enc
            Init: &x → an_encode_ptr(&x_enc)
        """
        # Get original pointer information
        original_name = node.name
        ptr_decl = node.type  # PtrDecl node

        # Determine the pointed type name (e.g., "int" from "int*")
        pointed_type = self._get_pointed_type_name(ptr_decl)

        # Create new TypeDecl for long long
        encoded_type = c_ast.TypeDecl(
            declname=f"{original_name}_enc",
            quals=[],
            align=None,
            type=c_ast.IdentifierType(names=['long', 'long'])
        )

        # Handle initialization
        new_init = None
        if node.init is not None:
            new_init = self._convert_pointer_init(node.init)

        # Create new declaration
        new_decl = c_ast.Decl(
            name=f"{original_name}_enc",
            quals=node.quals,
            align=node.align,
            storage=node.storage,
            funcspec=node.funcspec,
            type=encoded_type,
            init=new_init,
            bitsize=node.bitsize
        )

        return new_decl

    def _get_pointed_type_name(self, ptr_decl: c_ast.PtrDecl) -> str:
        """
        Extract the type name that pointer points to

        Args:
            ptr_decl: PtrDecl node

        Returns:
            Type name string (e.g., "int", "char", "struct Node")

        Examples:
            int *p → "int"
            char *s → "char"
            struct Node *node → "struct Node"
        """
        type_decl = ptr_decl.type

        if isinstance(type_decl, c_ast.TypeDecl):
            if isinstance(type_decl.type, c_ast.IdentifierType):
                # Simple types: int, char, etc.
                return ' '.join(type_decl.type.names)
            elif isinstance(type_decl.type, c_ast.Struct):
                # Struct types
                struct_name = type_decl.type.name or "anonymous"
                return f"struct {struct_name}"

        return "unknown"

    def _convert_pointer_init(self, init_node: c_ast.Node) -> Optional[c_ast.Node]:
        """
        Convert pointer initialization expression

        Args:
            init_node: Initialization expression node

        Returns:
            Converted initialization node, or None

        Examples:
            NULL → 0
            &x → an_encode_ptr(&x_enc)
            other_ptr → other_ptr_enc
        """
        # Case 1: NULL pointer (represented as constant 0 or ID "NULL")
        if isinstance(init_node, c_ast.Constant):
            if init_node.value == '0' or init_node.value == 'NULL':
                return c_ast.Constant(type='int', value='0')

        if isinstance(init_node, c_ast.ID):
            if init_node.name == 'NULL':
                return c_ast.Constant(type='int', value='0')

        # Case 2: Address-of operator (&x)
        if isinstance(init_node, c_ast.UnaryOp):
            if init_node.op == '&':
                # &x → an_encode_ptr(&x)
                # Note: Variables keep their original names (x, not x_enc)
                # The _enc suffix is only for pointer values
                operand = init_node.expr

                # Create an_encode_ptr(&x)
                return self._create_encode_ptr_call(init_node)

        # Case 3: Another pointer variable (p2)
        if isinstance(init_node, c_ast.ID):
            # p1 = p2 → p1_enc = p2_enc
            if self.symbol_table.is_pointer(init_node.name):
                if self.symbol_table.is_pointer_value_encoded(init_node.name):
                    return c_ast.ID(name=f"{init_node.name}_enc")

        # Default: return as-is
        return init_node

    def _create_encode_ptr_call(self, addr_expr: c_ast.Node) -> c_ast.FuncCall:
        """
        Create an_encode_ptr() function call

        Args:
            addr_expr: Address expression (e.g., &x_enc)

        Returns:
            FuncCall node for an_encode_ptr(&x_enc)

        Example:
            Input: &x_enc
            Output: an_encode_ptr(&x_enc)
        """
        return c_ast.FuncCall(
            name=c_ast.ID(name='an_encode_ptr'),
            args=c_ast.ExprList(exprs=[addr_expr])
        )

    def visit_UnaryOp(self, node: c_ast.UnaryOp):
        """
        Transform unary operators involving pointers

        Handles:
        1. Address-of operator (&): &x → an_encode_ptr(&x_enc)
        2. Dereference operator (*): *p → *an_decode_ptr(p_enc)

        Args:
            node: UnaryOp node

        Returns:
            Transformed node

        Examples:
            # Address-of (when assigned to encoded pointer)
            Input:  p = &x;
            Output: p_enc = an_encode_ptr(&x_enc);

            # Dereference (when p is encoded)
            Input:  y = *p;
            Output: y_enc = *an_decode_ptr(p_enc);
        """
        # Continue visiting children first
        self.generic_visit(node)

        # Handle address-of operator (&)
        if node.op == '&':
            transformed = self._handle_address_of(node)
            if transformed != node:
                node.op = transformed.op
                node.expr = transformed.expr

        # Handle dereference operator (*)
        elif node.op == '*':
            transformed = self._handle_dereference(node)
            if transformed != node:
                node.op = transformed.op
                node.expr = transformed.expr

        return node

    def _handle_address_of(self, node: c_ast.UnaryOp) -> c_ast.Node:
        """
        Handle address-of operator (&)

        Args:
            node: UnaryOp node with op='&'

        Returns:
            Transformed node

        Note: In Phase 3, variables keep their original names.
        The _enc suffix is only for pointer values, not for regular variables.

        Examples:
            &x → &x (unchanged, x is the variable name)
        """
        # Phase 3: Variables keep original names
        # No transformation needed here
        return node

    def _handle_dereference(self, node: c_ast.UnaryOp) -> c_ast.Node:
        """
        Handle dereference operator (*)

        Args:
            node: UnaryOp node with op='*'

        Returns:
            Transformed node

        Transformation:
        - If pointer is value-encoded: *p → *(PointedType*)an_decode_ptr(p_enc)
        - If pointer is not value-encoded: *p → *p (or adapt for Phase 2)

        Examples:
            *p (p is value-encoded) → *(long long*)an_decode_ptr(p_enc)
            *p (p is not value-encoded) → *p
        """
        operand = node.expr

        # Check if operand is an encoded pointer variable
        if isinstance(operand, c_ast.ID):
            if self.symbol_table.is_pointer(operand.name):
                # Check if pointer value is encoded (Phase 3)
                if self.symbol_table.is_pointer_value_encoded(operand.name):
                    # *p → *(pointed_type*)an_decode_ptr(p_enc)
                    encoded_ptr = c_ast.ID(name=f"{operand.name}_enc")
                    decode_call = self._create_decode_ptr_call(encoded_ptr)

                    # Get pointed type from symbol table
                    symbol = self.symbol_table.get_symbol(operand.name)
                    if symbol and symbol.pointed_encoded_type:
                        # Create cast: (pointed_type*)decode_call
                        pointed_type_names = symbol.pointed_encoded_type.split()
                        pointed_ptr_type = c_ast.PtrDecl(
                            quals=[],
                            type=c_ast.TypeDecl(
                                declname=None,
                                quals=[],
                                align=None,
                                type=c_ast.IdentifierType(names=pointed_type_names)
                            )
                        )
                        casted = c_ast.Cast(
                            to_type=c_ast.Typename(
                                name=None,
                                quals=[],
                                align=None,
                                type=pointed_ptr_type
                            ),
                            expr=decode_call
                        )
                        return c_ast.UnaryOp(op='*', expr=casted)

        # Return as-is (Phase 2 behavior or non-encoded pointer)
        return node

    def _create_decode_ptr_call(self, ptr_expr: c_ast.Node) -> c_ast.FuncCall:
        """
        Create an_decode_ptr() function call

        Args:
            ptr_expr: Pointer expression (e.g., p_enc)

        Returns:
            FuncCall node for an_decode_ptr(p_enc)

        Example:
            Input: p_enc
            Output: an_decode_ptr(p_enc)
        """
        return c_ast.FuncCall(
            name=c_ast.ID(name='an_decode_ptr'),
            args=c_ast.ExprList(exprs=[ptr_expr])
        )

    def visit_Assignment(self, node: c_ast.Assignment):
        """
        Transform pointer assignments

        Handles:
        1. Pointer-to-pointer assignment: p1 = p2 → p1_enc = p2_enc
        2. Address-of assignment: p = &x → p_enc = an_encode_ptr(&x_enc)
        3. NULL assignment: p = NULL → p_enc = 0

        Args:
            node: Assignment node

        Returns:
            Transformed assignment node

        Examples:
            # Pointer-to-pointer
            Input:  p1 = p2;
            Output: p1_enc = p2_enc;

            # Address-of
            Input:  p = &x;
            Output: p_enc = an_encode_ptr(&x_enc);

            # NULL assignment
            Input:  p = NULL;
            Output: p_enc = 0;
        """
        # Continue visiting children first
        self.generic_visit(node)

        lvalue = node.lvalue
        rvalue = node.rvalue

        # Check if lvalue is an encoded pointer
        if isinstance(lvalue, c_ast.ID):
            if self.symbol_table.is_pointer(lvalue.name):
                if self.symbol_table.is_pointer_value_encoded(lvalue.name):
                    # Transform lvalue: p → p_enc
                    node.lvalue = c_ast.ID(name=f"{lvalue.name}_enc")

                    # Transform rvalue based on its type
                    node.rvalue = self._convert_pointer_assignment_rvalue(rvalue)

        return node

    def _convert_pointer_assignment_rvalue(self, rvalue: c_ast.Node) -> c_ast.Node:
        """
        Convert right-hand side of pointer assignment

        Args:
            rvalue: Right-hand side expression

        Returns:
            Transformed expression

        Transformations:
        - NULL/0 → 0
        - &x → an_encode_ptr(&x_enc)
        - p2 → p2_enc (if p2 is encoded)
        - other → other (non-pointer expressions)

        Examples:
            NULL → 0
            &x → an_encode_ptr(&x_enc)
            p2 → p2_enc
        """
        # Case 1: NULL or 0
        if isinstance(rvalue, c_ast.Constant):
            if rvalue.value == '0' or rvalue.value == 'NULL':
                return c_ast.Constant(type='int', value='0')

        if isinstance(rvalue, c_ast.ID):
            if rvalue.name == 'NULL':
                return c_ast.Constant(type='int', value='0')

        # Case 2: Address-of operator (&x)
        if isinstance(rvalue, c_ast.UnaryOp) and rvalue.op == '&':
            # &x → an_encode_ptr(&x)
            # Variables keep their original names
            return self._create_encode_ptr_call(rvalue)

        # Case 3: Another pointer variable (p2)
        if isinstance(rvalue, c_ast.ID):
            if self.symbol_table.is_pointer(rvalue.name):
                if self.symbol_table.is_pointer_value_encoded(rvalue.name):
                    # p2 → p2_enc
                    return c_ast.ID(name=f"{rvalue.name}_enc")

        # Default: return as-is
        return rvalue
