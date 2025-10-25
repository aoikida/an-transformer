"""
Symbol Table

Manages variable and type information for AN-encoding transformation.
Tracks which variables are encoded and their type conversions.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

# Import PointerCategory for Phase 3
try:
    from an_transformer.pointer_encoding_strategy import PointerCategory
except ImportError:
    # Fallback if pointer_encoding_strategy is not yet available
    PointerCategory = None


class TypeKind(Enum):
    """C language type kinds"""
    CHAR = "char"
    UNSIGNED_CHAR = "unsigned char"
    SHORT = "short"
    UNSIGNED_SHORT = "unsigned short"
    INT = "int"
    UNSIGNED_INT = "unsigned int"
    LONG = "long"
    UNSIGNED_LONG = "unsigned long"
    LONG_LONG = "long long"
    UNSIGNED_LONG_LONG = "unsigned long long"


@dataclass
class SymbolInfo:
    """Information about a symbol (variable or parameter)"""
    # Phase 1 fields
    name: str
    original_type: TypeKind
    encoded_type: TypeKind
    is_encoded: bool = True
    is_function_param: bool = False

    # Phase 2 fields: Pointer information
    is_pointer: bool = False
    pointer_level: int = 0  # 0 for non-pointers, 1 for single-level pointers (Phase 2 limit)
    pointed_type: Optional[str] = None  # Original type that pointer points to (e.g., "int")
    pointed_encoded_type: Optional[str] = None  # Encoded type that pointer points to (e.g., "long long")

    # Phase 2 fields: Array information
    is_array: bool = False
    array_dimensions: list[int] = field(default_factory=list)  # e.g., [10] for arr[10], [3, 4] for arr[3][4]
    element_type: Optional[str] = None  # Original element type (e.g., "int")
    element_encoded_type: Optional[str] = None  # Encoded element type (e.g., "long long")

    # Phase 3 fields: Pointer value encoding
    pointer_category: Optional['PointerCategory'] = None
    """Pointer category (LOCAL, PARAMETER, GLOBAL, etc.)

    This field is only populated for pointers when Phase 3 is enabled.
    It determines whether the pointer value itself should be encoded.

    Examples:
        - LOCAL: Local variable pointer (int *p in function)
        - PARAMETER: Function parameter pointer (void func(int *p))
        - GLOBAL: Global scope pointer
        - STRUCT_POINTER: Pointer to struct (struct Node *p)
    """

    pointer_value_encoded: bool = False
    """Whether the pointer value (address) itself is encoded

    Phase 2: pointer_value_encoded = False
        int *p → long long *p (pointer value NOT encoded)

    Phase 3: pointer_value_encoded = True
        int *p → long long p_enc (pointer value IS encoded)

    This field is True only when:
    - Phase 3 is enabled (pointer_encoding != 'none')
    - The pointer's category should be encoded (based on PointerEncodingConfig)
    """

    # Scope tracking (for technical debt resolution)
    scope_depth: int = 1
    """Scope depth where this symbol was defined

    1 = Global scope
    2 = Function scope (first level)
    3+ = Nested block scope

    This field helps distinguish between global and local variables
    even when scope management is disabled across multiple transformer passes.
    """


class SymbolTable:
    """
    Symbol table for managing variable and type information

    Supports nested scopes for functions and blocks.
    """

    def __init__(self):
        self._symbols: dict[str, SymbolInfo] = {}
        self._scope_stack: list[set[str]] = [set()]  # Global scope
        # Phase 3: Symbol persistence for multi-pass architecture
        self._persistent_symbols: dict[tuple[str, int], SymbolInfo] = {}
        """Persistent symbol storage for cross-pass symbol table sharing

        Key: (symbol_name, scope_depth)
        Value: SymbolInfo

        This allows symbols to persist across transformer passes even when
        scope management is disabled (technical debt workaround).
        """

    def enter_scope(self) -> None:
        """Enter a new scope (e.g., function or block)"""
        self._scope_stack.append(set())

    def exit_scope(self) -> None:
        """
        Exit the current scope

        Removes all symbols defined in the current scope from active table,
        but persists them in _persistent_symbols for cross-pass access.
        """
        if len(self._scope_stack) <= 1:
            raise RuntimeError("Cannot exit global scope")

        # Persist symbols before removing them
        current_scope = self._scope_stack[-1]
        scope_depth = len(self._scope_stack)

        for symbol_name in current_scope:
            if symbol_name in self._symbols:
                symbol = self._symbols[symbol_name]
                # Store with scope depth information
                key = (symbol_name, scope_depth)
                self._persistent_symbols[key] = symbol
                # Remove from active table
                del self._symbols[symbol_name]

        self._scope_stack.pop()

    def add_symbol(self, symbol: SymbolInfo) -> None:
        """
        Add a symbol to the current scope

        Args:
            symbol: Symbol information to add

        Raises:
            ValueError: If symbol already exists in current scope

        Warnings:
            Warns if symbol shadows another symbol in outer scope
        """
        if symbol.name in self._scope_stack[-1]:
            raise ValueError(f"Symbol '{symbol.name}' already defined in current scope")

        # Set scope depth for this symbol
        symbol.scope_depth = len(self._scope_stack)

        # Check for shadowing (same name in outer scope)
        existing = self.get_symbol(symbol.name)
        if existing and existing.scope_depth != symbol.scope_depth:
            import warnings
            warnings.warn(
                f"Variable '{symbol.name}' (depth {symbol.scope_depth}) shadows "
                f"another variable in outer scope (depth {existing.scope_depth}). "
                f"Phase 3 may not distinguish them correctly.",
                RuntimeWarning,
                stacklevel=2
            )

        self._symbols[symbol.name] = symbol
        self._scope_stack[-1].add(symbol.name)

    def get_symbol(self, name: str) -> Optional[SymbolInfo]:
        """
        Get symbol information

        Searches in active symbols first, then in persistent symbols.
        This allows cross-pass symbol table access.

        Args:
            name: Symbol name

        Returns:
            Symbol information if found, None otherwise
        """
        # First check active symbols
        if name in self._symbols:
            return self._symbols[name]

        # Then check persistent symbols (search from deepest to shallowest scope)
        # Note: After exit_scope(), symbols may be in any depth, so search all depths
        for key in sorted(self._persistent_symbols.keys(), key=lambda k: k[1], reverse=True):
            if key[0] == name:
                return self._persistent_symbols[key]

        return None

    def is_encoded(self, name: str) -> bool:
        """
        Check if a variable is encoded

        Args:
            name: Variable name

        Returns:
            True if variable is encoded, False otherwise
        """
        symbol = self.get_symbol(name)
        return symbol.is_encoded if symbol else False

    def get_encoded_type(self, name: str) -> Optional[TypeKind]:
        """
        Get the encoded type of a variable

        Args:
            name: Variable name

        Returns:
            Encoded type if symbol exists, None otherwise
        """
        symbol = self.get_symbol(name)
        return symbol.encoded_type if symbol else None

    def get_original_type(self, name: str) -> Optional[TypeKind]:
        """
        Get the original type of a variable

        Args:
            name: Variable name

        Returns:
            Original type if symbol exists, None otherwise
        """
        symbol = self.get_symbol(name)
        return symbol.original_type if symbol else None

    def is_function_param(self, name: str) -> bool:
        """
        Check if a symbol is a function parameter

        Args:
            name: Symbol name

        Returns:
            True if symbol is a function parameter, False otherwise
        """
        symbol = self.get_symbol(name)
        return symbol.is_function_param if symbol else False

    def is_pointer(self, name: str) -> bool:
        """
        Check if a variable is a pointer

        Args:
            name: Variable name

        Returns:
            True if variable is a pointer, False otherwise
        """
        symbol = self.get_symbol(name)
        return symbol.is_pointer if symbol else False

    def is_array(self, name: str) -> bool:
        """
        Check if a variable is an array

        Args:
            name: Variable name

        Returns:
            True if variable is an array, False otherwise
        """
        symbol = self.get_symbol(name)
        return symbol.is_array if symbol else False

    def get_pointer_level(self, name: str) -> int:
        """
        Get the pointer level of a variable

        Args:
            name: Variable name

        Returns:
            Pointer level (0 for non-pointers, 1 for single-level pointers)
        """
        symbol = self.get_symbol(name)
        return symbol.pointer_level if symbol else 0

    def get_array_dimensions(self, name: str) -> list[int]:
        """
        Get the dimensions of an array

        Args:
            name: Variable name

        Returns:
            List of dimensions (empty list if not an array)
        """
        symbol = self.get_symbol(name)
        return symbol.array_dimensions if symbol else []

    def is_pointer_value_encoded(self, name: str) -> bool:
        """
        Check if a pointer value is encoded (Phase 3)

        Args:
            name: Variable name

        Returns:
            True if pointer value is encoded, False otherwise

        Examples:
            Phase 2: is_pointer_value_encoded("p") → False
            Phase 3 SELECTIVE: is_pointer_value_encoded("p") → True (if LOCAL/PARAMETER)
        """
        symbol = self.get_symbol(name)
        return symbol.pointer_value_encoded if symbol else False

    def get_pointer_category(self, name: str) -> Optional['PointerCategory']:
        """
        Get the pointer category (Phase 3)

        Args:
            name: Variable name

        Returns:
            PointerCategory if symbol is a pointer with assigned category, None otherwise

        Examples:
            get_pointer_category("p") → PointerCategory.LOCAL
            get_pointer_category("param_ptr") → PointerCategory.PARAMETER
        """
        symbol = self.get_symbol(name)
        return symbol.pointer_category if symbol else None

    def __contains__(self, name: str) -> bool:
        """Check if symbol exists in table (active or persistent)"""
        if name in self._symbols:
            return True
        # Check persistent symbols (any depth)
        for key in self._persistent_symbols:
            if key[0] == name:
                return True
        return False

    def __len__(self) -> int:
        """Get number of symbols in table"""
        return len(self._symbols)
