"""
Code Generator

Converts transformed AST back to C source code and adds helper functions.
"""

import sys
from pathlib import Path

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from pycparser.c_generator import CGenerator as PycparserCGenerator
from an_transformer.helper_functions import HelperFunctionWriter


class CodeGenerator:
    """
    Generates C source code from transformed AST

    This class wraps pycparser's CGenerator and adds helper functions
    to the generated code.
    """

    def __init__(self):
        """Initialize code generator"""
        self.generator = PycparserCGenerator()

    def generate(
        self,
        ast: c_ast.FileAST,
        include_helpers: bool = True,
        include_pointer_helpers: bool = False,
        use_fast_pointer_helpers: bool = False
    ) -> str:
        """
        Generate C source code from AST

        Args:
            ast: Transformed FileAST to generate code from
            include_helpers: Whether to include helper functions at the top
            include_pointer_helpers: Whether to include Phase 3 pointer helpers
            use_fast_pointer_helpers: Whether to use fast (no check) pointer helpers

        Returns:
            Generated C source code as string
        """
        # Generate code from AST
        generated_code = self.generator.visit(ast)

        # Add helper functions at the beginning if requested
        if include_helpers:
            helpers = HelperFunctionWriter.get_helper_functions(
                include_pointer_helpers=include_pointer_helpers,
                use_fast_pointer_helpers=use_fast_pointer_helpers
            )
            full_code = helpers + "\n\n" + generated_code
        else:
            full_code = generated_code

        return full_code

    def generate_to_file(
        self,
        ast: c_ast.FileAST,
        output_file: Path,
        include_helpers: bool = True,
        include_pointer_helpers: bool = False,
        use_fast_pointer_helpers: bool = False
    ) -> None:
        """
        Generate C source code and write to file

        Args:
            ast: Transformed FileAST to generate code from
            output_file: Path to output file
            include_helpers: Whether to include helper functions at the top
            include_pointer_helpers: Whether to include Phase 3 pointer helpers
            use_fast_pointer_helpers: Whether to use fast (no check) pointer helpers
        """
        code = self.generate(
            ast,
            include_helpers=include_helpers,
            include_pointer_helpers=include_pointer_helpers,
            use_fast_pointer_helpers=use_fast_pointer_helpers
        )

        # Write to file
        with open(output_file, 'w') as f:
            f.write(code)
