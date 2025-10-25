"""
Parser

Wrapper for pycparser to parse preprocessed C code into AST.
"""

import sys
from pathlib import Path
from typing import Optional

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import parse_file, c_parser, c_ast


class ParseError(Exception):
    """Raised when parsing fails"""
    pass


class Parser:
    """
    Wrapper for pycparser

    Parses preprocessed C code and generates an Abstract Syntax Tree (AST).
    """

    def __init__(self, fake_libc_include: Optional[Path] = None):
        """
        Initialize parser

        Args:
            fake_libc_include: Path to fake libc includes (for pycparser)
        """
        self.fake_libc_include = fake_libc_include

    def parse(self, preprocessed_file: Path) -> c_ast.FileAST:
        """
        Parse preprocessed C file into AST

        Args:
            preprocessed_file: Path to preprocessed C file

        Returns:
            pycparser FileAST node

        Raises:
            ParseError: If parsing fails
        """
        if not preprocessed_file.exists():
            raise ParseError(f"Preprocessed file not found: {preprocessed_file}")

        try:
            # Parse without preprocessing (file is already preprocessed)
            ast = parse_file(
                str(preprocessed_file),
                use_cpp=False,  # Already preprocessed
                parser=None  # Use default parser
            )
            return ast
        except Exception as e:
            raise ParseError(
                f"Failed to parse {preprocessed_file}:\n"
                f"Error: {str(e)}"
            ) from e

    def parse_string(self, code: str, filename: str = "<string>") -> c_ast.FileAST:
        """
        Parse C code from string

        Args:
            code: C source code (should be preprocessed)
            filename: Filename for error messages

        Returns:
            pycparser FileAST node

        Raises:
            ParseError: If parsing fails
        """
        try:
            parser = c_parser.CParser()
            ast = parser.parse(code, filename=filename)
            return ast
        except Exception as e:
            raise ParseError(
                f"Failed to parse code from string:\n"
                f"Error: {str(e)}"
            ) from e
