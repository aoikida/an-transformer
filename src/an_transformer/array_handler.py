"""
Array Handler

Detects array declarations and registers them in the symbol table.
Phase 2: Supports 1D, 2D, and 3D arrays.
"""

import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable, SymbolInfo, TypeKind


class ArrayHandler(c_ast.NodeVisitor):
    """
    AST visitor that detects array declarations and registers them in symbol table

    Phase 2 supports:
    - 1D arrays (int arr[10])
    - 2D arrays (int matrix[3][4])
    - 3D arrays (int tensor[2][3][4])
    - Arrays of basic types (char, short, int, long)

    Phase 2 does NOT support:
    - Arrays with more than 3 dimensions - will raise error
    - Arrays of structs - will raise error
    - Variable-length arrays (VLA) - will raise error
    """

    # Type conversion mapping (same as TypeConverter and PointerHandler)
    TYPE_CONVERSION = {
        'char': 'int',
        'signed char': 'int',
        'unsigned char': 'unsigned int',
        'short': 'int',
        'short int': 'int',
        'signed short': 'int',
        'signed short int': 'int',
        'unsigned short': 'unsigned int',
        'unsigned short int': 'unsigned int',
        'int': 'long long',
        'signed int': 'long long',
        'signed': 'long long',
        'unsigned': 'unsigned long long',
        'unsigned int': 'unsigned long long',
        'long': 'long long',
        'long int': 'long long',
        'signed long': 'long long',
        'signed long int': 'long long',
        'unsigned long': 'unsigned long long',
        'unsigned long int': 'unsigned long long',
        'long long': 'long long',  # Already encoded - no conversion
        'signed long long': 'long long',
        'unsigned long long': 'unsigned long long',
    }

    def __init__(self, symbol_table: SymbolTable):
        """
        Initialize array handler

        Args:
            symbol_table: Symbol table to register arrays
        """
        self.symbol_table = symbol_table

    def visit_Decl(self, node: c_ast.Decl) -> None:
        """
        Visit declaration node and check if it's an array

        Args:
            node: Declaration node
        """
        # Check if this is an array declaration
        if isinstance(node.type, c_ast.ArrayDecl):
            self._process_array_decl(node)

        # Continue visiting children
        self.generic_visit(node)

    def _process_array_decl(self, node: c_ast.Decl) -> None:
        """
        Process an array declaration

        Args:
            node: Declaration node with ArrayDecl type
        """
        # Extract dimensions by traversing nested ArrayDecl nodes
        dimensions = []
        current = node.type

        while isinstance(current, c_ast.ArrayDecl):
            # Get dimension size
            if current.dim is None:
                # Array without explicit size (e.g., int arr[] = {1, 2, 3})
                # For now, we skip these as they require initialization analysis
                return
            elif isinstance(current.dim, c_ast.Constant):
                # Fixed size array
                dim_size = int(current.dim.value)
                dimensions.append(dim_size)
            else:
                # Variable-length array (VLA) - not supported in Phase 2
                raise NotImplementedError(
                    f"Variable-length arrays are not supported in Phase 2: {node.name}"
                )

            # Move to next level
            current = current.type

        # Check dimension limit (Phase 2 limitation)
        if len(dimensions) > 3:
            raise NotImplementedError(
                f"Arrays with more than 3 dimensions are not supported in Phase 2: {node.name}"
            )

        # Get element type
        if isinstance(current, c_ast.TypeDecl):
            if isinstance(current.type, c_ast.IdentifierType):
                # Get original type as string
                element_type = ' '.join(current.type.names)

                # Check if it's a supported type
                if element_type not in self.TYPE_CONVERSION:
                    # Not an integer type - skip (might be void, etc.)
                    return

                # Get encoded type
                element_encoded_type = self.TYPE_CONVERSION[element_type]

                # Map string types to TypeKind
                original_type_kind = self._string_to_typekind(element_type)
                encoded_type_kind = self._string_to_typekind(element_encoded_type)

                if original_type_kind and encoded_type_kind and node.name:
                    # Create symbol info for the array
                    symbol = SymbolInfo(
                        name=node.name,
                        original_type=original_type_kind,
                        encoded_type=encoded_type_kind,
                        is_encoded=True,
                        is_function_param=False,
                        # Array-specific fields
                        is_array=True,
                        array_dimensions=dimensions,
                        element_type=element_type,
                        element_encoded_type=element_encoded_type
                    )

                    # Add to symbol table if not already present
                    if node.name not in self.symbol_table:
                        self.symbol_table.add_symbol(symbol)

            elif isinstance(current.type, c_ast.Struct):
                raise NotImplementedError(
                    f"Arrays of structs are not supported in Phase 2: {node.name}"
                )

    def _string_to_typekind(self, type_string: str) -> TypeKind:
        """
        Convert type string to TypeKind enum

        Args:
            type_string: Type as string (e.g., "int", "long long")

        Returns:
            TypeKind enum value or None
        """
        type_map = {
            'char': TypeKind.CHAR,
            'signed char': TypeKind.CHAR,
            'unsigned char': TypeKind.UNSIGNED_CHAR,
            'short': TypeKind.SHORT,
            'short int': TypeKind.SHORT,
            'signed short': TypeKind.SHORT,
            'signed short int': TypeKind.SHORT,
            'unsigned short': TypeKind.UNSIGNED_SHORT,
            'unsigned short int': TypeKind.UNSIGNED_SHORT,
            'int': TypeKind.INT,
            'signed int': TypeKind.INT,
            'signed': TypeKind.INT,
            'unsigned int': TypeKind.UNSIGNED_INT,
            'unsigned': TypeKind.UNSIGNED_INT,
            'long': TypeKind.LONG,
            'long int': TypeKind.LONG,
            'signed long': TypeKind.LONG,
            'signed long int': TypeKind.LONG,
            'unsigned long': TypeKind.UNSIGNED_LONG,
            'unsigned long int': TypeKind.UNSIGNED_LONG,
            'long long': TypeKind.LONG_LONG,
            'signed long long': TypeKind.LONG_LONG,
            'unsigned long long': TypeKind.UNSIGNED_LONG_LONG,
        }

        return type_map.get(type_string)
