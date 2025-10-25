"""
Unit tests for CodeGenerator
"""

import sys
sys.path.insert(0, 'pycparser')

from pathlib import Path
import tempfile
from pycparser import c_parser, c_ast
from an_transformer.code_generator import CodeGenerator


class TestCodeGenerator:
    """Test cases for CodeGenerator"""

    def test_init(self):
        """Test CodeGenerator initialization"""
        generator = CodeGenerator()
        assert generator is not None
        assert generator.generator is not None

    def test_generate_simple_code(self):
        """Test generating code from simple AST"""
        code = """
int main() {
    int x = 5;
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should contain the function
        assert 'main' in generated
        assert 'int x' in generated
        assert 'return 0' in generated

    def test_generate_with_helpers(self):
        """Test generating code with helper functions"""
        code = """
int main() {
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=True)

        # Should contain helper functions
        assert 'an_assert' in generated
        assert 'an_decode' in generated
        assert 'an_encode' in generated
        assert '#define A 58659' in generated
        assert '#include <stdio.h>' in generated

        # Should contain main function
        assert 'main' in generated

    def test_generate_without_helpers(self):
        """Test generating code without helper functions"""
        code = """
int main() {
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should NOT contain helper functions
        assert 'an_assert' not in generated
        assert 'an_decode' not in generated
        assert 'an_encode' not in generated

        # Should contain main function
        assert 'main' in generated

    def test_generate_function_with_params(self):
        """Test generating code with function parameters"""
        code = """
int add(int a, int b) {
    return a + b;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should contain function declaration
        assert 'add' in generated
        assert 'int a' in generated
        assert 'int b' in generated
        assert 'return' in generated

    def test_generate_complex_expression(self):
        """Test generating code with complex expressions"""
        code = """
int main() {
    int x = 5;
    int y = 3;
    int z = (x + y) * 2;
    return z;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should contain variables and expressions
        assert 'int x' in generated
        assert 'int y' in generated
        assert 'int z' in generated

    def test_generate_to_file(self):
        """Test generating code to file"""
        code = """
int main() {
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()

        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as tmp:
            tmp_path = Path(tmp.name)

        try:
            # Generate to file
            generator.generate_to_file(ast, tmp_path, include_helpers=True)

            # Read back and verify
            with open(tmp_path, 'r') as f:
                content = f.read()

            assert 'an_assert' in content
            assert 'main' in content
            assert 'return 0' in content
        finally:
            # Clean up
            if tmp_path.exists():
                tmp_path.unlink()

    def test_generate_preserves_structure(self):
        """Test that generation preserves AST structure"""
        code = """
int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should contain factorial function
        assert 'factorial' in generated
        # Should contain if statement
        assert 'if' in generated
        # Should contain recursive call
        assert generated.count('factorial') >= 2  # Definition + call

    def test_generate_multiple_functions(self):
        """Test generating code with multiple functions"""
        code = """
int add(int a, int b) {
    return a + b;
}

int multiply(int x, int y) {
    return x * y;
}

int main() {
    int result = add(5, 3);
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=True)

        # Should contain all functions
        assert 'add' in generated
        assert 'multiply' in generated
        assert 'main' in generated

        # Should contain helper functions
        assert 'an_assert' in generated

    def test_generate_with_binary_operations(self):
        """Test generating code with binary operations"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    int sum = a + b;
    int diff = a - b;
    int prod = a * b;
    int quot = a / b;
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should contain all operations
        assert '+' in generated or 'sum' in generated
        assert '-' in generated or 'diff' in generated
        assert '*' in generated or 'prod' in generated
        assert '/' in generated or 'quot' in generated

    def test_generate_comparison_operators(self):
        """Test generating code with comparison operators"""
        code = """
int main() {
    int a = 10;
    int b = 5;
    if (a > b) {
        return 1;
    }
    return 0;
}
"""
        parser = c_parser.CParser()
        ast = parser.parse(code)

        generator = CodeGenerator()
        generated = generator.generate(ast, include_helpers=False)

        # Should contain comparison
        assert '>' in generated
        assert 'if' in generated
