"""
Type Converter

Converts integer types to larger types to accommodate AN-encoded values.
For example: int -> long long, char -> int
"""

import sys
from pathlib import Path
from typing import Optional

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.symbol_table import SymbolTable, SymbolInfo, TypeKind


class TypeConverter(c_ast.NodeVisitor):
    """
    AST visitor that converts integer types to larger types

    Conversion rules:
    - char -> int
    - short -> int
    - int -> long long
    - long -> long long
    """

    # Type conversion mapping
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
    }

    def __init__(self, symbol_table: SymbolTable):
        """
        Initialize type converter

        Args:
            symbol_table: Symbol table to track type conversions
        """
        self.symbol_table = symbol_table

    def convert_type(self, type_node: c_ast.Node) -> c_ast.Node:
        """
        Convert a type node to its encoded equivalent

        Args:
            type_node: Type node (TypeDecl, IdentifierType, etc.)

        Returns:
            Converted type node
        """
        if isinstance(type_node, c_ast.IdentifierType):
            # Get the type name (could be multiple words like "unsigned int")
            original_type = ' '.join(type_node.names)

            # Look up converted type
            converted_type = self.TYPE_CONVERSION.get(original_type, original_type)

            # Create new IdentifierType with converted type
            # Split converted type back into words
            new_names = converted_type.split()
            new_type = c_ast.IdentifierType(names=new_names, coord=type_node.coord)

            return new_type

        return type_node

    def visit_Decl(self, node: c_ast.Decl) -> c_ast.Decl:
        """
        Visit variable declaration and convert type

        Args:
            node: Declaration node

        Returns:
            Modified declaration node
        """
        # Phase 2: Handle array types
        if isinstance(node.type, c_ast.ArrayDecl):
            self._convert_array_type(node)
        # Phase 2: Handle pointer types
        elif isinstance(node.type, c_ast.PtrDecl):
            self._convert_pointer_type(node)
        # Phase 1: Handle regular type declarations
        elif isinstance(node.type, c_ast.TypeDecl):
            # Convert the type
            if isinstance(node.type.type, c_ast.IdentifierType):
                original_type = ' '.join(node.type.type.names)

                # Only convert integer types
                if original_type in self.TYPE_CONVERSION:
                    # Convert the type
                    node.type.type = self.convert_type(node.type.type)

                    # Add to symbol table
                    converted_type = ' '.join(node.type.type.names)

                    # Map string types to TypeKind enum
                    original_type_kind = self._string_to_typekind(original_type)
                    converted_type_kind = self._string_to_typekind(converted_type)

                    if original_type_kind and converted_type_kind:
                        symbol = SymbolInfo(
                            name=node.name,
                            original_type=original_type_kind,
                            encoded_type=converted_type_kind,
                            is_encoded=True,
                            is_function_param=False
                        )

                        # Only add if not already in symbol table
                        if node.name not in self.symbol_table:
                            self.symbol_table.add_symbol(symbol)

        # Continue visiting children
        self.generic_visit(node)
        return node

    def _convert_array_type(self, node: c_ast.Decl) -> None:
        """
        Convert array element type (int arr[10] -> long long arr[10])

        Args:
            node: Declaration node with ArrayDecl type
        """
        # Extract dimensions and find the element type by traversing nested ArrayDecl nodes
        dimensions = []
        current = node.type

        while isinstance(current, c_ast.ArrayDecl):
            # Get dimension size (we don't modify it, just traverse)
            if current.dim and isinstance(current.dim, c_ast.Constant):
                dimensions.append(int(current.dim.value))
            # Move to next level
            current = current.type

        # Now 'current' should be TypeDecl containing the element type
        if isinstance(current, c_ast.TypeDecl):
            if isinstance(current.type, c_ast.IdentifierType):
                # Get original element type as string
                element_type = ' '.join(current.type.names)

                # Check if it's a convertible type
                if element_type in self.TYPE_CONVERSION:
                    # Convert the element type
                    element_encoded_type = self.TYPE_CONVERSION[element_type]

                    # Update the AST node
                    new_names = element_encoded_type.split()
                    current.type = c_ast.IdentifierType(
                        names=new_names,
                        coord=current.type.coord
                    )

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

    def _convert_pointer_type(self, node: c_ast.Decl) -> None:
        """
        Convert pointer type (int *p -> long long *p)

        Args:
            node: Declaration node with PtrDecl type
        """
        ptr_decl = node.type

        # Get the pointed-to type
        if isinstance(ptr_decl.type, c_ast.TypeDecl):
            type_decl = ptr_decl.type

            if isinstance(type_decl.type, c_ast.IdentifierType):
                # Get original type as string
                pointed_type = ' '.join(type_decl.type.names)

                # Check if it's a convertible type
                if pointed_type in self.TYPE_CONVERSION:
                    # Convert the pointed-to type
                    pointed_encoded_type = self.TYPE_CONVERSION[pointed_type]

                    # Update the AST node
                    new_names = pointed_encoded_type.split()
                    type_decl.type = c_ast.IdentifierType(
                        names=new_names,
                        coord=type_decl.type.coord
                    )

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

    def _convert_pointer_param_type(self, param: c_ast.Decl) -> None:
        """
        Convert pointer parameter type (int *p -> long long *p)

        Args:
            param: Parameter declaration node with PtrDecl type
        """
        ptr_decl = param.type

        # Get the pointed-to type
        if isinstance(ptr_decl.type, c_ast.TypeDecl):
            type_decl = ptr_decl.type

            if isinstance(type_decl.type, c_ast.IdentifierType):
                # Get original type as string
                pointed_type = ' '.join(type_decl.type.names)

                # Check if it's a convertible type
                if pointed_type in self.TYPE_CONVERSION:
                    # Convert the pointed-to type
                    pointed_encoded_type = self.TYPE_CONVERSION[pointed_type]

                    # Update the AST node
                    new_names = pointed_encoded_type.split()
                    type_decl.type = c_ast.IdentifierType(
                        names=new_names,
                        coord=type_decl.type.coord
                    )

                    # Map string types to TypeKind
                    original_type_kind = self._string_to_typekind(pointed_type)
                    encoded_type_kind = self._string_to_typekind(pointed_encoded_type)

                    if original_type_kind and encoded_type_kind and param.name:
                        # Create symbol info for the pointer parameter
                        symbol = SymbolInfo(
                            name=param.name,
                            original_type=original_type_kind,
                            encoded_type=encoded_type_kind,
                            is_encoded=True,
                            is_function_param=True,  # This is a function parameter
                            # Pointer-specific fields
                            is_pointer=True,
                            pointer_level=1,
                            pointed_type=pointed_type,
                            pointed_encoded_type=pointed_encoded_type
                        )

                        # Add to symbol table if not already present
                        if param.name not in self.symbol_table:
                            self.symbol_table.add_symbol(symbol)

    def _convert_array_param_type(self, param: c_ast.Decl) -> None:
        """
        Convert array parameter element type (int arr[10] -> long long arr[10])

        Args:
            param: Parameter declaration node with ArrayDecl type
        """
        # Extract dimensions and find the element type by traversing nested ArrayDecl nodes
        dimensions = []
        current = param.type

        while isinstance(current, c_ast.ArrayDecl):
            # Get dimension size (we don't modify it, just traverse)
            if current.dim and isinstance(current.dim, c_ast.Constant):
                dimensions.append(int(current.dim.value))
            # Move to next level
            current = current.type

        # Now 'current' should be TypeDecl containing the element type
        if isinstance(current, c_ast.TypeDecl):
            if isinstance(current.type, c_ast.IdentifierType):
                # Get original element type as string
                element_type = ' '.join(current.type.names)

                # Check if it's a convertible type
                if element_type in self.TYPE_CONVERSION:
                    # Convert the element type
                    element_encoded_type = self.TYPE_CONVERSION[element_type]

                    # Update the AST node
                    new_names = element_encoded_type.split()
                    current.type = c_ast.IdentifierType(
                        names=new_names,
                        coord=current.type.coord
                    )

                    # Map string types to TypeKind
                    original_type_kind = self._string_to_typekind(element_type)
                    encoded_type_kind = self._string_to_typekind(element_encoded_type)

                    if original_type_kind and encoded_type_kind and param.name:
                        # Create symbol info for the array parameter
                        symbol = SymbolInfo(
                            name=param.name,
                            original_type=original_type_kind,
                            encoded_type=encoded_type_kind,
                            is_encoded=True,
                            is_function_param=True,  # This is a function parameter
                            # Array-specific fields
                            is_array=True,
                            array_dimensions=dimensions,
                            element_type=element_type,
                            element_encoded_type=element_encoded_type
                        )

                        # Add to symbol table if not already present
                        if param.name not in self.symbol_table:
                            self.symbol_table.add_symbol(symbol)

    def visit_FuncDef(self, node: c_ast.FuncDef) -> c_ast.FuncDef:
        """
        Visit function definition and convert parameter and return types

        Args:
            node: Function definition node

        Returns:
            Modified function definition node
        """
        # Enter function scope (re-enabled with persistent symbol table)
        self.symbol_table.enter_scope()

        try:
            # Convert return type
            if isinstance(node.decl.type, c_ast.FuncDecl):
                func_decl = node.decl.type

                # Convert return type
                if isinstance(func_decl.type, c_ast.TypeDecl):
                    if isinstance(func_decl.type.type, c_ast.IdentifierType):
                        original_type = ' '.join(func_decl.type.type.names)
                        if original_type in self.TYPE_CONVERSION:
                            func_decl.type.type = self.convert_type(func_decl.type.type)

                # Convert parameter types
                if func_decl.args:
                    for param in func_decl.args.params:
                        if isinstance(param, c_ast.Decl):
                            # Phase 2: Handle array parameters
                            if isinstance(param.type, c_ast.ArrayDecl):
                                self._convert_array_param_type(param)
                            # Phase 2: Handle pointer parameters
                            elif isinstance(param.type, c_ast.PtrDecl):
                                self._convert_pointer_param_type(param)
                            # Phase 1: Handle regular parameters
                            elif isinstance(param.type, c_ast.TypeDecl):
                                if isinstance(param.type.type, c_ast.IdentifierType):
                                    original_type = ' '.join(param.type.type.names)

                                    if original_type in self.TYPE_CONVERSION:
                                        # Convert parameter type
                                        param.type.type = self.convert_type(param.type.type)

                                        # Add parameter to symbol table as function param
                                        converted_type = ' '.join(param.type.type.names)
                                        original_type_kind = self._string_to_typekind(original_type)
                                        converted_type_kind = self._string_to_typekind(converted_type)

                                        if original_type_kind and converted_type_kind and param.name:
                                            symbol = SymbolInfo(
                                                name=param.name,
                                                original_type=original_type_kind,
                                                encoded_type=converted_type_kind,
                                                is_encoded=True,
                                                is_function_param=True
                                            )

                                            # Add to symbol table if not already present
                                            if param.name not in self.symbol_table:
                                                self.symbol_table.add_symbol(symbol)

            # Continue visiting children (function body)
            self.generic_visit(node)

        finally:
            # Exit scope - symbols are persisted in _persistent_symbols
            self.symbol_table.exit_scope()

        return node

    def _string_to_typekind(self, type_string: str) -> Optional[TypeKind]:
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
