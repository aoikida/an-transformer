"""
Unit tests for PointerValueEncoder (Phase 3)

Tests AST transformation logic for pointer value encoding.
Covers:
- T041-T046: Declaration and category detection
- T051-T053: Address-of operator transformation
- T061-T063: Dereference operator transformation
- T071-T072: Pointer assignment transformation
- T081-T085: Category-based encoding logic
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import pytest
from pycparser import c_parser, c_ast
from an_transformer.symbol_table import SymbolTable, SymbolInfo, TypeKind
from an_transformer.pointer_encoding_strategy import (
    PointerEncodingStrategy,
    PointerEncodingConfig,
    PointerCategory
)
from an_transformer.pointer_value_encoder import PointerValueEncoder


class TestPointerDeclarationTransformation:
    """Test T041-T046: Pointer declaration transformation"""

    def test_simple_pointer_declaration_selective(self):
        """T041: Transform simple pointer declaration with SELECTIVE strategy"""
        # Setup
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Create AST: int *p;
        parser = c_parser.CParser()
        ast = parser.parse("int *p;")
        decl = ast.ext[0]

        # Add to symbol table as LOCAL pointer (should be encoded in SELECTIVE)
        symbol_table.enter_scope()  # Enter function scope
        symbol_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        symbol_table.add_symbol(symbol_info)

        # Transform
        transformed = encoder.visit_Decl(decl)

        # Verify: should be transformed to long long p_enc;
        assert transformed.name == "p_enc"
        assert isinstance(transformed.type, c_ast.TypeDecl)
        assert isinstance(transformed.type.type, c_ast.IdentifierType)
        assert transformed.type.type.names == ['long', 'long']

    def test_pointer_declaration_with_init_address_of(self):
        """T042: Transform pointer declaration with address-of initialization"""
        # Setup
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add x to symbol table
        x_info = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True
        )
        symbol_table.add_symbol(x_info)

        # Create AST: int *p = &x;
        parser = c_parser.CParser()
        ast = parser.parse("int *p = &x;")
        decl = ast.ext[0]

        # Add p to symbol table
        symbol_table.enter_scope()
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        symbol_table.add_symbol(p_info)

        # Transform
        transformed = encoder.visit_Decl(decl)

        # Verify: long long p_enc = an_encode_ptr(&x_enc);
        assert transformed.name == "p_enc"
        assert isinstance(transformed.init, c_ast.FuncCall)
        assert transformed.init.name.name == "an_encode_ptr"

    def test_pointer_declaration_with_null_init(self):
        """T043: Transform pointer declaration with NULL initialization"""
        # Setup
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Create AST: int *p = 0;
        parser = c_parser.CParser()
        ast = parser.parse("int *p = 0;")
        decl = ast.ext[0]

        # Add p to symbol table
        symbol_table.enter_scope()
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        symbol_table.add_symbol(p_info)

        # Transform
        transformed = encoder.visit_Decl(decl)

        # Verify: long long p_enc = 0;
        assert transformed.name == "p_enc"
        assert isinstance(transformed.init, c_ast.Constant)
        assert transformed.init.value == '0'

    def test_pointer_declaration_none_strategy(self):
        """T044: NONE strategy should not transform pointer declarations"""
        # Setup
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.NONE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Create AST: int *p;
        parser = c_parser.CParser()
        ast = parser.parse("int *p;")
        decl = ast.ext[0]

        # Add to symbol table
        symbol_table.enter_scope()
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=False  # NONE strategy
        )
        symbol_table.add_symbol(p_info)

        # Transform
        transformed = encoder.visit_Decl(decl)

        # Verify: should NOT be transformed (return original)
        assert transformed.name == "p"
        assert isinstance(transformed.type, c_ast.PtrDecl)


class TestCategoryDetection:
    """Test T081-T085: Pointer category detection"""

    def test_detect_local_pointer(self):
        """T081: Detect LOCAL pointer category"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Enter function scope
        symbol_table.enter_scope()

        # Create AST: int *p;
        parser = c_parser.CParser()
        ast = parser.parse("int *p;")
        decl = ast.ext[0]

        # Add to symbol table
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1
        )
        symbol_table.add_symbol(p_info)

        # Determine category
        category = encoder._determine_category(decl)

        # Verify
        assert category == PointerCategory.LOCAL

    def test_detect_parameter_pointer(self):
        """T082: Detect PARAMETER pointer category"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Enter function scope
        symbol_table.enter_scope()

        # Create AST: int *p; (but mark as parameter)
        parser = c_parser.CParser()
        ast = parser.parse("int *p;")
        decl = ast.ext[0]

        # Add to symbol table as parameter
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_function_param=True,  # Mark as parameter
            is_pointer=True,
            pointer_level=1
        )
        symbol_table.add_symbol(p_info)

        # Determine category
        category = encoder._determine_category(decl)

        # Verify
        assert category == PointerCategory.PARAMETER

    def test_detect_global_pointer(self):
        """T083: Detect GLOBAL pointer category"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Create AST in global scope: int *p;
        parser = c_parser.CParser()
        ast = parser.parse("int *p;")
        decl = ast.ext[0]

        # Add to symbol table (global scope - no enter_scope())
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1
        )
        symbol_table.add_symbol(p_info)

        # Determine category
        category = encoder._determine_category(decl)

        # Verify
        assert category == PointerCategory.GLOBAL

    def test_detect_struct_pointer(self):
        """T084: Detect STRUCT_POINTER category"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Enter function scope
        symbol_table.enter_scope()

        # Create AST: struct Node *p;
        parser = c_parser.CParser()
        ast = parser.parse("struct Node { int data; }; struct Node *p;")
        decl = ast.ext[1]  # Second declaration is the pointer

        # Add to symbol table
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1
        )
        symbol_table.add_symbol(p_info)

        # Determine category
        category = encoder._determine_category(decl)

        # Verify
        assert category == PointerCategory.STRUCT_POINTER

    def test_detect_void_pointer(self):
        """T085: Detect VOID_POINTER category"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Enter function scope
        symbol_table.enter_scope()

        # Create AST: void *p;
        parser = c_parser.CParser()
        ast = parser.parse("void *p;")
        decl = ast.ext[0]

        # Add to symbol table
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1
        )
        symbol_table.add_symbol(p_info)

        # Determine category
        category = encoder._determine_category(decl)

        # Verify
        assert category == PointerCategory.VOID_POINTER


class TestAddressOfOperator:
    """Test T051-T053: Address-of operator transformation"""

    def test_address_of_encoded_variable(self):
        """T051: Transform &x - Phase 3 keeps variable names unchanged"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add x to symbol table
        x_info = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True
        )
        symbol_table.add_symbol(x_info)

        # Create AST: &x
        parser = c_parser.CParser()
        ast = parser.parse("int main() { int x; int *p = &x; }")
        # Navigate to &x node
        func_def = ast.ext[0]
        compound = func_def.body
        decl_stmt = compound.block_items[1]  # int *p = &x;
        decl = decl_stmt
        addr_of = decl.init  # &x

        # Transform
        transformed = encoder._handle_address_of(addr_of)

        # Verify: Phase 3 keeps variable names unchanged (no _enc suffix on variables)
        # Only pointer values get _enc suffix
        assert isinstance(transformed, c_ast.UnaryOp)
        assert transformed.op == '&'
        assert isinstance(transformed.expr, c_ast.ID)
        assert transformed.expr.name == "x"  # Not x_enc in Phase 3

    def test_address_of_non_encoded_variable(self):
        """T052: &x should remain &x when x is not encoded"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add x to symbol table (NOT encoded)
        x_info = SymbolInfo(
            name="x",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.INT,
            is_encoded=False
        )
        symbol_table.add_symbol(x_info)

        # Create AST: &x
        parser = c_parser.CParser()
        ast = parser.parse("int main() { int x; int *p = &x; }")
        func_def = ast.ext[0]
        compound = func_def.body
        decl_stmt = compound.block_items[1]
        decl = decl_stmt
        addr_of = decl.init

        # Transform
        transformed = encoder._handle_address_of(addr_of)

        # Verify: should remain &x
        assert isinstance(transformed, c_ast.UnaryOp)
        assert transformed.op == '&'
        assert isinstance(transformed.expr, c_ast.ID)
        assert transformed.expr.name == "x"


class TestDereferenceOperator:
    """Test T061-T063: Dereference operator transformation"""

    def test_dereference_encoded_pointer(self):
        """T061: Transform *p when p is value-encoded"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add p to symbol table with pointed type info
        symbol_table.enter_scope()
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointed_type="int",
            pointed_encoded_type="long long",  # Required for cast generation
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        symbol_table.add_symbol(p_info)

        # Create AST: *p
        parser = c_parser.CParser()
        ast = parser.parse("int main() { int *p; int y = *p; }")
        func_def = ast.ext[0]
        compound = func_def.body
        decl_stmt = compound.block_items[1]  # int y = *p;
        decl = decl_stmt
        deref = decl.init  # *p

        # Transform
        transformed = encoder._handle_dereference(deref)

        # Verify: should be *(long long*)an_decode_ptr(p_enc)
        assert isinstance(transformed, c_ast.UnaryOp)
        assert transformed.op == '*'
        # The expr should be a Cast wrapping the an_decode_ptr call
        assert isinstance(transformed.expr, c_ast.Cast)
        # Inside the cast is the an_decode_ptr function call
        assert isinstance(transformed.expr.expr, c_ast.FuncCall)
        assert transformed.expr.expr.name.name == "an_decode_ptr"

    def test_dereference_non_encoded_pointer(self):
        """T062: *p should remain *p when p is not value-encoded"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.NONE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add p to symbol table (NOT value-encoded)
        symbol_table.enter_scope()
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointer_value_encoded=False  # Phase 2 behavior
        )
        symbol_table.add_symbol(p_info)

        # Create AST: *p
        parser = c_parser.CParser()
        ast = parser.parse("int main() { int *p; int y = *p; }")
        func_def = ast.ext[0]
        compound = func_def.body
        decl_stmt = compound.block_items[1]
        decl = decl_stmt
        deref = decl.init

        # Transform
        transformed = encoder._handle_dereference(deref)

        # Verify: should remain *p
        assert isinstance(transformed, c_ast.UnaryOp)
        assert transformed.op == '*'
        assert isinstance(transformed.expr, c_ast.ID)
        assert transformed.expr.name == "p"


class TestPointerAssignment:
    """Test T071-T072: Pointer assignment transformation"""

    def test_pointer_to_pointer_assignment(self):
        """T071: Transform p1 = p2 for encoded pointers"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add p1 and p2 to symbol table
        symbol_table.enter_scope()
        p1_info = SymbolInfo(
            name="p1",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        p2_info = SymbolInfo(
            name="p2",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        symbol_table.add_symbol(p1_info)
        symbol_table.add_symbol(p2_info)

        # Create AST: p1 = p2; (need separate statements)
        parser = c_parser.CParser()
        ast = parser.parse("int main() { int *p1; int *p2; p1 = p2; }")
        func_def = ast.ext[0]
        compound = func_def.body
        assignment = compound.block_items[2]  # p1 = p2; (third statement)

        # Transform
        transformed = encoder.visit_Assignment(assignment)

        # Verify: should be p1_enc = p2_enc;
        assert isinstance(transformed.lvalue, c_ast.ID)
        assert transformed.lvalue.name == "p1_enc"
        assert isinstance(transformed.rvalue, c_ast.ID)
        assert transformed.rvalue.name == "p2_enc"

    def test_pointer_null_assignment(self):
        """T072: Transform p = NULL for encoded pointer"""
        symbol_table = SymbolTable()
        config = PointerEncodingConfig(PointerEncodingStrategy.SELECTIVE)
        encoder = PointerValueEncoder(symbol_table, config)

        # Add p to symbol table
        symbol_table.enter_scope()
        p_info = SymbolInfo(
            name="p",
            original_type=TypeKind.INT,
            encoded_type=TypeKind.LONG_LONG,
            is_encoded=True,
            is_pointer=True,
            pointer_level=1,
            pointer_category=PointerCategory.LOCAL,
            pointer_value_encoded=True
        )
        symbol_table.add_symbol(p_info)

        # Create AST: p = 0;
        parser = c_parser.CParser()
        ast = parser.parse("int main() { int *p; p = 0; }")
        func_def = ast.ext[0]
        compound = func_def.body
        assignment = compound.block_items[1]  # p = 0;

        # Transform
        transformed = encoder.visit_Assignment(assignment)

        # Verify: should be p_enc = 0;
        assert isinstance(transformed.lvalue, c_ast.ID)
        assert transformed.lvalue.name == "p_enc"
        assert isinstance(transformed.rvalue, c_ast.Constant)
        assert transformed.rvalue.value == '0'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
