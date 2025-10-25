"""
Unit tests for Parser
"""

import sys
sys.path.insert(0, 'pycparser')

import pytest
import tempfile
from pathlib import Path
from an_transformer.parser import Parser, ParseError
from pycparser import c_ast


class TestParser:
    """Test cases for Parser"""

    def test_init(self):
        """Test parser initialization"""
        parser = Parser()
        assert parser is not None

    def test_parse_simple_code(self):
        """Test parsing simple C code"""
        code = "int main() { return 0; }"

        parser = Parser()
        ast = parser.parse_string(code)

        assert ast is not None
        assert isinstance(ast, c_ast.FileAST)

    def test_parse_with_function(self):
        """Test parsing code with function definition"""
        code = """
int add(int a, int b) {
    return a + b;
}
"""
        parser = Parser()
        ast = parser.parse_string(code)

        assert ast is not None
        # Should have one function definition
        assert len(ast.ext) == 1
        assert isinstance(ast.ext[0], c_ast.FuncDef)
        assert ast.ext[0].decl.name == "add"

    def test_parse_with_variables(self):
        """Test parsing code with variable declarations"""
        code = """
int x = 5;
int y = 10;
"""
        parser = Parser()
        ast = parser.parse_string(code)

        assert ast is not None
        # Should have two declarations
        assert len(ast.ext) == 2
        assert isinstance(ast.ext[0], c_ast.Decl)
        assert isinstance(ast.ext[1], c_ast.Decl)

    def test_parse_file(self):
        """Test parsing from file"""
        # Create temporary file with C code
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=".i",
            delete=False
        ) as f:
            f.write("int main() { return 0; }\n")
            temp_file = Path(f.name)

        try:
            parser = Parser()
            ast = parser.parse(temp_file)

            assert ast is not None
            assert isinstance(ast, c_ast.FileAST)
            assert len(ast.ext) == 1
            assert isinstance(ast.ext[0], c_ast.FuncDef)

        finally:
            if temp_file.exists():
                temp_file.unlink()

    def test_parse_nonexistent_file(self):
        """Test parsing nonexistent file raises error"""
        parser = Parser()
        with pytest.raises(ParseError, match="not found"):
            parser.parse(Path("/nonexistent/file.i"))

    def test_parse_invalid_syntax(self):
        """Test parsing invalid C syntax raises error"""
        code = "this is not valid C code !!!"

        parser = Parser()
        with pytest.raises(ParseError):
            parser.parse_string(code)

    def test_parse_with_arithmetic(self):
        """Test parsing code with arithmetic operations"""
        code = """
int main() {
    int a = 5;
    int b = 3;
    int c = a + b;
    int d = a * b;
    return c;
}
"""
        parser = Parser()
        ast = parser.parse_string(code)

        assert ast is not None
        # Should have main function
        assert len(ast.ext) == 1
        func_def = ast.ext[0]
        assert isinstance(func_def, c_ast.FuncDef)
        assert func_def.decl.name == "main"

    def test_parse_with_comparison(self):
        """Test parsing code with comparison operations"""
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
        parser = Parser()
        ast = parser.parse_string(code)

        assert ast is not None
        assert isinstance(ast, c_ast.FileAST)

    def test_parse_preserves_structure(self):
        """Test that parsing preserves code structure"""
        code = """
int add(int x, int y) {
    return x + y;
}

int main() {
    int result = add(5, 3);
    return 0;
}
"""
        parser = Parser()
        ast = parser.parse_string(code)

        # Should have two function definitions
        assert len(ast.ext) == 2
        assert ast.ext[0].decl.name == "add"
        assert ast.ext[1].decl.name == "main"
