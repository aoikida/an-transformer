"""
Unit tests for SymbolTable
"""

import pytest
from an_transformer.symbol_table import SymbolTable, SymbolInfo, TypeKind


class TestSymbolTable:
    """Test cases for SymbolTable"""

    def test_init_creates_empty_table(self):
        """Test that initialization creates an empty table"""
        table = SymbolTable()
        assert len(table) == 0

    def test_add_symbol(self):
        """Test adding a symbol"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(symbol)

        assert len(table) == 1
        assert "x" in table

    def test_get_symbol(self):
        """Test retrieving a symbol"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(symbol)

        retrieved = table.get_symbol("x")
        assert retrieved is not None
        assert retrieved.name == "x"
        assert retrieved.original_type == TypeKind.INT
        assert retrieved.encoded_type == TypeKind.LONG_LONG

    def test_get_nonexistent_symbol(self):
        """Test retrieving a nonexistent symbol returns None"""
        table = SymbolTable()
        assert table.get_symbol("nonexistent") is None

    def test_is_encoded(self):
        """Test checking if symbol is encoded"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True
        )
        table.add_symbol(symbol)

        assert table.is_encoded("x") is True
        assert table.is_encoded("nonexistent") is False

    def test_get_encoded_type(self):
        """Test getting encoded type"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(symbol)

        assert table.get_encoded_type("x") == TypeKind.LONG_LONG
        assert table.get_encoded_type("nonexistent") is None

    def test_get_original_type(self):
        """Test getting original type"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(symbol)

        assert table.get_original_type("x") == TypeKind.INT
        assert table.get_original_type("nonexistent") is None

    def test_is_function_param(self):
        """Test checking if symbol is a function parameter"""
        table = SymbolTable()
        param = SymbolInfo(
            name="a",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_function_param=True
        )
        var = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_function_param=False
        )

        table.add_symbol(param)
        table.add_symbol(var)

        assert table.is_function_param("a") is True
        assert table.is_function_param("x") is False
        assert table.is_function_param("nonexistent") is False

    def test_scope_management(self):
        """Test scope enter and exit"""
        table = SymbolTable()

        # Global scope
        global_var = SymbolInfo(
            name="global",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(global_var)

        # Enter new scope
        table.enter_scope()
        local_var = SymbolInfo(
            name="local",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(local_var)

        assert "global" in table
        assert "local" in table
        assert len(table) == 2

        # Exit scope - local var should be removed
        table.exit_scope()
        assert "global" in table
        assert "local" not in table
        assert len(table) == 1

    def test_nested_scopes(self):
        """Test nested scopes"""
        table = SymbolTable()

        # Global
        table.add_symbol(SymbolInfo("g", TypeKind.INT, TypeKind.LONG_LONG))

        # Level 1
        table.enter_scope()
        table.add_symbol(SymbolInfo("l1", TypeKind.INT, TypeKind.LONG_LONG))

        # Level 2
        table.enter_scope()
        table.add_symbol(SymbolInfo("l2", TypeKind.INT, TypeKind.LONG_LONG))

        assert len(table) == 3

        # Exit level 2
        table.exit_scope()
        assert len(table) == 2
        assert "l2" not in table
        assert "l1" in table

        # Exit level 1
        table.exit_scope()
        assert len(table) == 1
        assert "l1" not in table
        assert "g" in table

    def test_cannot_exit_global_scope(self):
        """Test that exiting global scope raises error"""
        table = SymbolTable()
        with pytest.raises(RuntimeError, match="Cannot exit global scope"):
            table.exit_scope()

    def test_duplicate_symbol_in_same_scope(self):
        """Test that adding duplicate symbol raises error"""
        table = SymbolTable()
        symbol1 = SymbolInfo("x", TypeKind.INT, TypeKind.LONG_LONG)
        symbol2 = SymbolInfo("x", TypeKind.INT, TypeKind.LONG_LONG)

        table.add_symbol(symbol1)
        with pytest.raises(ValueError, match="already defined"):
            table.add_symbol(symbol2)

    @pytest.mark.skip(reason="Shadowing support not required for Phase 1")
    def test_shadowing_in_nested_scope(self):
        """Test that variables can be shadowed in nested scopes"""
        # Note: This feature is not required for Phase 1
        # Phase 1 does not support block-level scopes, only function scopes
        # Variable shadowing can be implemented in Phase 2 if needed
        pass

    # Phase 2 tests: Pointer support
    def test_pointer_symbol(self):
        """Test adding a pointer symbol"""
        table = SymbolTable()
        pointer = SymbolInfo(
            name="ptr",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long"
        )
        table.add_symbol(pointer)

        assert table.is_pointer("ptr") is True
        assert table.get_pointer_level("ptr") == 1
        retrieved = table.get_symbol("ptr")
        assert retrieved.pointed_type == "int"
        assert retrieved.pointed_encoded_type == "long long"

    def test_non_pointer_symbol(self):
        """Test that non-pointer symbols return False for is_pointer"""
        table = SymbolTable()
        var = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(var)

        assert table.is_pointer("x") is False
        assert table.get_pointer_level("x") == 0

    def test_is_pointer_nonexistent(self):
        """Test is_pointer for nonexistent symbol returns False"""
        table = SymbolTable()
        assert table.is_pointer("nonexistent") is False

    # Phase 2 tests: Array support
    def test_array_symbol_1d(self):
        """Test adding a 1D array symbol"""
        table = SymbolTable()
        array = SymbolInfo(
            name="arr",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_array=True,
            array_dimensions=[10],
            element_type="int",
            element_encoded_type="long long"
        )
        table.add_symbol(array)

        assert table.is_array("arr") is True
        assert table.get_array_dimensions("arr") == [10]
        retrieved = table.get_symbol("arr")
        assert retrieved.element_type == "int"
        assert retrieved.element_encoded_type == "long long"

    def test_array_symbol_2d(self):
        """Test adding a 2D array symbol"""
        table = SymbolTable()
        array = SymbolInfo(
            name="matrix",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_array=True,
            array_dimensions=[3, 4],
            element_type="int",
            element_encoded_type="long long"
        )
        table.add_symbol(array)

        assert table.is_array("matrix") is True
        assert table.get_array_dimensions("matrix") == [3, 4]

    def test_array_symbol_3d(self):
        """Test adding a 3D array symbol"""
        table = SymbolTable()
        array = SymbolInfo(
            name="tensor",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_array=True,
            array_dimensions=[2, 3, 4],
            element_type="int",
            element_encoded_type="long long"
        )
        table.add_symbol(array)

        assert table.is_array("tensor") is True
        assert table.get_array_dimensions("tensor") == [2, 3, 4]

    def test_non_array_symbol(self):
        """Test that non-array symbols return False for is_array"""
        table = SymbolTable()
        var = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(var)

        assert table.is_array("x") is False
        assert table.get_array_dimensions("x") == []

    def test_is_array_nonexistent(self):
        """Test is_array for nonexistent symbol returns False"""
        table = SymbolTable()
        assert table.is_array("nonexistent") is False
        assert table.get_array_dimensions("nonexistent") == []

    # Phase 2 tests: Combined pointer and array
    def test_pointer_to_array(self):
        """Test pointer to array (e.g., int (*p)[10])"""
        table = SymbolTable()
        ptr_array = SymbolInfo(
            name="ptr_arr",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_level=1,
            is_array=True,
            array_dimensions=[10],
            element_type="int",
            element_encoded_type="long long"
        )
        table.add_symbol(ptr_array)

        assert table.is_pointer("ptr_arr") is True
        assert table.is_array("ptr_arr") is True
        assert table.get_array_dimensions("ptr_arr") == [10]

    def test_default_values_for_phase2_fields(self):
        """Test that Phase 2 fields have correct default values"""
        table = SymbolTable()
        # Create symbol without Phase 2 fields (Phase 1 style)
        symbol = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG
        )
        table.add_symbol(symbol)

        retrieved = table.get_symbol("x")
        # Verify Phase 2 fields have correct defaults
        assert retrieved.is_pointer is False
        assert retrieved.pointer_level == 0
        assert retrieved.pointed_type is None
        assert retrieved.pointed_encoded_type is None
        assert retrieved.is_array is False
        assert retrieved.array_dimensions == []
        assert retrieved.element_type is None
        assert retrieved.element_encoded_type is None
