"""
Unit tests for SymbolTable Phase 3 extensions

Tests the new Phase 3 fields and methods:
- pointer_category
- pointer_value_encoded
- is_pointer_value_encoded()
- get_pointer_category()
"""

import pytest
from an_transformer.symbol_table import SymbolTable, SymbolInfo, TypeKind
from an_transformer.pointer_encoding_strategy import PointerCategory


class TestSymbolInfoPhase3Fields:
    """Test Phase 3 fields in SymbolInfo"""

    def test_pointer_category_field_default(self):
        """T021: pointer_category field with default value"""
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True
        )
        assert symbol.pointer_category is None

    def test_pointer_category_field_local(self):
        """T021: pointer_category field set to LOCAL"""
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_category=PointerCategory.LOCAL
        )
        assert symbol.pointer_category == PointerCategory.LOCAL

    def test_pointer_category_field_parameter(self):
        """T021: pointer_category field set to PARAMETER"""
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            is_function_param=True,
            pointer_category=PointerCategory.PARAMETER
        )
        assert symbol.pointer_category == PointerCategory.PARAMETER
        assert symbol.is_function_param is True

    def test_pointer_value_encoded_field_default(self):
        """T022: pointer_value_encoded field with default value (False)"""
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True
        )
        assert symbol.pointer_value_encoded is False

    def test_pointer_value_encoded_field_true(self):
        """T022: pointer_value_encoded field set to True (Phase 3)"""
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_value_encoded=True
        )
        assert symbol.pointer_value_encoded is True

    def test_phase2_and_phase3_fields_coexist(self):
        """T025: Phase 2 and Phase 3 fields coexist correctly"""
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            # Phase 2 fields
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",
            # Phase 3 fields
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        # Phase 2 fields
        assert symbol.is_pointer is True
        assert symbol.pointer_level == 1
        assert symbol.pointed_type == "int"
        assert symbol.pointed_encoded_type == "long long"
        # Phase 3 fields
        assert symbol.pointer_category == PointerCategory.LOCAL
        assert symbol.pointer_value_encoded is True


class TestSymbolTablePhase3Methods:
    """Test Phase 3 methods in SymbolTable"""

    def test_is_pointer_value_encoded_true(self):
        """T023: is_pointer_value_encoded() returns True for encoded pointer"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="p_enc",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_value_encoded=True
        )
        table.add_symbol(symbol)

        assert table.is_pointer_value_encoded("p_enc") is True

    def test_is_pointer_value_encoded_false(self):
        """T023: is_pointer_value_encoded() returns False for non-encoded pointer (Phase 2)"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_value_encoded=False
        )
        table.add_symbol(symbol)

        assert table.is_pointer_value_encoded("p") is False

    def test_is_pointer_value_encoded_nonexistent_symbol(self):
        """T121: is_pointer_value_encoded() returns False for nonexistent symbol"""
        table = SymbolTable()
        assert table.is_pointer_value_encoded("nonexistent") is False

    def test_get_pointer_category_local(self):
        """T024: get_pointer_category() returns LOCAL category"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="local_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_category=PointerCategory.LOCAL
        )
        table.add_symbol(symbol)

        assert table.get_pointer_category("local_p") == PointerCategory.LOCAL

    def test_get_pointer_category_parameter(self):
        """T024: get_pointer_category() returns PARAMETER category"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="param_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            is_function_param=True,
            pointer_category=PointerCategory.PARAMETER
        )
        table.add_symbol(symbol)

        assert table.get_pointer_category("param_p") == PointerCategory.PARAMETER

    def test_get_pointer_category_global(self):
        """T024: get_pointer_category() returns GLOBAL category"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="global_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_category=PointerCategory.GLOBAL
        )
        table.add_symbol(symbol)

        assert table.get_pointer_category("global_p") == PointerCategory.GLOBAL

    def test_get_pointer_category_struct_pointer(self):
        """T024: get_pointer_category() returns STRUCT_POINTER category"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="struct_p",
            original_type=TypeKind.INT,  # Simplified for test
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_category=PointerCategory.STRUCT_POINTER
        )
        table.add_symbol(symbol)

        assert table.get_pointer_category("struct_p") == PointerCategory.STRUCT_POINTER

    def test_get_pointer_category_none(self):
        """T024: get_pointer_category() returns None for pointer without category"""
        table = SymbolTable()
        symbol = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True
            # pointer_category not set (Phase 2 behavior)
        )
        table.add_symbol(symbol)

        assert table.get_pointer_category("p") is None

    def test_get_pointer_category_nonexistent_symbol(self):
        """T121: get_pointer_category() returns None for nonexistent symbol"""
        table = SymbolTable()
        assert table.get_pointer_category("nonexistent") is None


class TestSymbolTablePhase3Integration:
    """Integration tests for Phase 3 features with existing functionality"""

    def test_phase3_fields_do_not_affect_existing_tests(self):
        """T025: Phase 3 fields have default values that don't break Phase 2 functionality"""
        table = SymbolTable()

        # Create a Phase 2 style pointer symbol (without Phase 3 fields)
        symbol = SymbolInfo(
            name="phase2_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long"
        )
        table.add_symbol(symbol)

        # Phase 2 methods should work as before
        assert table.is_pointer("phase2_p") is True
        assert table.get_pointer_level("phase2_p") == 1

        # Phase 3 fields should have safe defaults
        assert table.is_pointer_value_encoded("phase2_p") is False
        assert table.get_pointer_category("phase2_p") is None

    def test_complete_phase3_pointer_symbol(self):
        """T025: Complete Phase 3 pointer symbol with all fields"""
        table = SymbolTable()

        # Create a complete Phase 3 pointer symbol
        symbol = SymbolInfo(
            name="phase3_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_function_param=False,
            # Phase 2 fields
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",
            # Phase 3 fields
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        table.add_symbol(symbol)

        # All methods should work correctly
        assert table.is_encoded("phase3_p") is True
        assert table.is_pointer("phase3_p") is True
        assert table.get_pointer_level("phase3_p") == 1
        assert table.is_pointer_value_encoded("phase3_p") is True
        assert table.get_pointer_category("phase3_p") == PointerCategory.LOCAL

    def test_scoped_phase3_symbols(self):
        """Test Phase 3 symbols in nested scopes"""
        table = SymbolTable()

        # Global scope pointer
        global_symbol = SymbolInfo(
            name="global_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_category=PointerCategory.GLOBAL,
            pointer_value_encoded=False  # Not encoded in SELECTIVE mode
        )
        table.add_symbol(global_symbol)

        # Enter function scope
        table.enter_scope()

        # Local scope pointer
        local_symbol = SymbolInfo(
            name="local_p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_pointer=True,
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True  # Encoded in SELECTIVE mode
        )
        table.add_symbol(local_symbol)

        # Both should be accessible
        assert table.get_pointer_category("global_p") == PointerCategory.GLOBAL
        assert table.get_pointer_category("local_p") == PointerCategory.LOCAL
        assert table.is_pointer_value_encoded("global_p") is False
        assert table.is_pointer_value_encoded("local_p") is True

        # Exit scope
        table.exit_scope()

        # Global symbol should still exist
        assert table.get_pointer_category("global_p") == PointerCategory.GLOBAL
        # Local symbol should be persisted (Phase 1 improvement: persistent symbols)
        # This allows cross-pass symbol table sharing
        assert table.get_pointer_category("local_p") == PointerCategory.LOCAL
