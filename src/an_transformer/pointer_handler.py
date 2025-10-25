"""
Pointer Handler

Detects pointer declarations and registers them in the symbol table.
Phase 2: Supports single-level pointers only (int *p).
"""

import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable, SymbolInfo, TypeKind


class PointerHandler(c_ast.NodeVisitor):
    """
    AST visitor that detects pointer declarations and registers them in symbol table

    Phase 2 supports:
    - Single-level pointers (int *p)
    - Pointers to basic types (char, short, int, long)

    Phase 2 does NOT support:
    - Multi-level pointers (int **pp) - will raise error
    - Pointers in structs - will raise error
    - Function pointers - will raise error
    """

    # Type conversion mapping (same as TypeConverter)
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
        Initialize pointer handler

        Args:
            symbol_table: Symbol table to register pointers
        """
        self.symbol_table = symbol_table

    def visit_Decl(self, node: c_ast.Decl) -> None:
        """
        Visit declaration node and check if it's a pointer

        Args:
            node: Declaration node
        """
        # Check if this is a pointer declaration
        if isinstance(node.type, c_ast.PtrDecl):
            self._process_pointer_decl(node)

        # Continue visiting children
        self.generic_visit(node)

    def _process_pointer_decl(self, node: c_ast.Decl) -> None:
        """
        Process a pointer declaration

        Args:
            node: Declaration node with PtrDecl type
        """
        ptr_decl = node.type

        # Check for multi-level pointers (Phase 2 limitation)
        if isinstance(ptr_decl.type, c_ast.PtrDecl):
            raise NotImplementedError(
                f"Multi-level pointers are not supported in Phase 2: {node.name}"
            )

        # Get the pointed-to type
        if isinstance(ptr_decl.type, c_ast.TypeDecl):
            type_decl = ptr_decl.type

            if isinstance(type_decl.type, c_ast.IdentifierType):
                # Get original type as string
                pointed_type = ' '.join(type_decl.type.names)

                # Check if it's a supported type
                if pointed_type not in self.TYPE_CONVERSION:
                    # Not an integer type - skip (might be void*, etc.)
                    return

                # Get encoded type
                pointed_encoded_type = self.TYPE_CONVERSION[pointed_type]

                # Map string types to TypeKind
                original_type_kind = self._string_to_typekind(pointed_type)
                encoded_type_kind = self._string_to_typekind(pointed_encoded_type)

                if original_type_kind and encoded_type_kind and node.name:
                    # Create symbol info for the pointer
                    symbol = SymbolInfo(
                        name=node.name,
                        original_type=original_type_kind,
                        encoded_type=encoded_type_kind,
                        is_encoded=True,
                        is_function_param=False,
                        # Pointer-specific fields
                        is_pointer=True,
                        pointer_level=1,
                        pointed_type=pointed_type,
                        pointed_encoded_type=pointed_encoded_type
                    )

                    # Add to symbol table if not already present
                    if node.name not in self.symbol_table:
                        self.symbol_table.add_symbol(symbol)

            elif isinstance(type_decl.type, c_ast.Struct):
                raise NotImplementedError(
                    f"Pointers to structs are not supported in Phase 2: {node.name}"
                )

        elif isinstance(ptr_decl.type, c_ast.FuncDecl):
            raise NotImplementedError(
                f"Function pointers are not supported in Phase 2: {node.name}"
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
