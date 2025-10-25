"""
Transformer Pipeline

Orchestrates all transformation steps from input C file to output AN-encoded C file.
"""

import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

# Add pycparser to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'pycparser'))

from pycparser import c_ast
from an_transformer.preprocessor import Preprocessor, PreprocessorConfig
from an_transformer.parser import Parser
from an_transformer.symbol_table import SymbolTable
from an_transformer.type_converter import TypeConverter
from an_transformer.value_encoder import ValueEncoder
from an_transformer.operation_encoder import OperationEncoder
from an_transformer.array_index_decoder import ArrayIndexDecoder
from an_transformer.check_inserter import CheckInserter
from an_transformer.check_strategy import CheckStrategy
from an_transformer.check_mode import CheckMode
from an_transformer.pointer_encoding_strategy import PointerEncodingStrategy, PointerEncodingConfig
from an_transformer.pointer_value_encoder import PointerValueEncoder
from an_transformer.code_generator import CodeGenerator


@dataclass
class TransformConfig:
    """Configuration for the transformation pipeline"""
    encoding_constant: int = 58659
    enable_checks: bool = True
    check_strategy: str = 'A'
    check_mode: str = 'immediate'
    pointer_encoding: str = 'none'
    preprocessor_config: Optional[PreprocessorConfig] = None

    def __post_init__(self):
        """Initialize default preprocessor config if not provided"""
        if self.preprocessor_config is None:
            self.preprocessor_config = PreprocessorConfig()

        # Validate check_strategy
        if self.check_strategy.upper() not in ['A', 'B']:
            raise ValueError(f"Invalid check_strategy: {self.check_strategy}. Must be 'A' or 'B'.")

        # Validate check_mode
        if self.check_mode.lower() not in ['immediate', 'accumulation']:
            raise ValueError(f"Invalid check_mode: {self.check_mode}. Must be 'immediate' or 'accumulation'.")

        # Validate pointer_encoding
        if self.pointer_encoding.lower() not in ['none', 'all', 'selective']:
            raise ValueError(f"Invalid pointer_encoding: {self.pointer_encoding}. Must be 'none', 'all', or 'selective'.")


class TransformerPipeline:
    """
    AN-encoding transformation pipeline

    This class orchestrates all transformation steps:
    1. Preprocess C source file
    2. Parse into AST
    3. Transform AST (type conversion, value encoding, operation encoding, checks)
    4. Generate output C code with helper functions
    """

    def __init__(self, config: Optional[TransformConfig] = None):
        """
        Initialize transformation pipeline

        Args:
            config: Transformation configuration (uses defaults if None)
        """
        self.config = config or TransformConfig()
        self.symbol_table = SymbolTable()

        # Initialize all components
        self.preprocessor = Preprocessor(self.config.preprocessor_config)
        self.parser = Parser()
        self.type_converter = TypeConverter(self.symbol_table)
        self.value_encoder = ValueEncoder(self.symbol_table)
        self.operation_encoder = OperationEncoder(self.symbol_table)
        self.array_index_decoder = ArrayIndexDecoder(self.symbol_table)

        # Phase 3: Pointer value encoder
        pointer_strategy = PointerEncodingStrategy.from_string(self.config.pointer_encoding)
        self.pointer_encoding_config = PointerEncodingConfig(pointer_strategy)
        self.pointer_value_encoder = PointerValueEncoder(
            self.symbol_table,
            self.pointer_encoding_config
        )

        # Convert string strategy and mode to enum
        strategy_enum = CheckStrategy.from_string(self.config.check_strategy)
        mode_enum = CheckMode.from_string(self.config.check_mode)
        self.check_inserter = CheckInserter(
            self.symbol_table,
            check_strategy=strategy_enum,
            check_mode=mode_enum
        )
        self.code_generator = CodeGenerator()

    def transform(self, input_file: Path, output_file: Path) -> bool:
        """
        Transform C source file to AN-encoded version

        Args:
            input_file: Path to input C file
            output_file: Path to output C file

        Returns:
            True if transformation succeeded, False otherwise
        """
        try:
            # Step 1: Preprocess
            print(f"[1/4] Preprocessing {input_file}...")
            preprocessed_file = self.preprocessor.preprocess(input_file)

            # Step 2: Parse
            print(f"[2/4] Parsing...")
            ast = self.parser.parse(preprocessed_file)

            # Step 3: Transform AST
            print(f"[3/4] Transforming AST...")
            self._transform_ast(ast)

            # Step 4: Generate code
            print(f"[4/4] Generating code to {output_file}...")
            include_pointer_helpers = self.pointer_encoding_config.is_phase3_enabled()
            self.code_generator.generate_to_file(
                ast,
                output_file,
                include_helpers=True,
                include_pointer_helpers=include_pointer_helpers,
                use_fast_pointer_helpers=False  # Default: use safe version
            )

            print(f"✓ Transformation completed successfully!")
            return True

        except Exception as e:
            print(f"✗ Transformation failed: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _transform_ast(self, ast: c_ast.FileAST) -> None:
        """
        Apply all AST transformations in the correct order

        Args:
            ast: AST to transform (modified in-place)
        """
        # Order is important!
        # 1. Type conversion (int -> long long)
        print("  - Converting types...")
        self.type_converter.visit(ast)

        # 2. Value encoding (constants: n -> n * A)
        print("  - Encoding values...")
        self.value_encoder.visit(ast)

        # 3. Operation encoding (*, / transformations)
        print("  - Encoding operations...")
        self.operation_encoder.visit(ast)

        # 4. Decode array indices (Phase 2: fix loop variable issue)
        print("  - Decoding array indices...")
        self.array_index_decoder.visit(ast)

        # 5. Pointer value encoding (Phase 3: encode pointer addresses)
        if self.pointer_encoding_config.is_phase3_enabled():
            strategy_name = self.config.pointer_encoding.upper()
            print(f"  - Encoding pointer values (Phase 3, {strategy_name} strategy)...")
            self.pointer_value_encoder.visit(ast)

        # 6. Insert checks (Phase 1: minimal)
        if self.config.enable_checks:
            strategy_name = f"Configuration {self.config.check_strategy.upper()}"
            mode_name = self.config.check_mode.capitalize()
            print(f"  - Inserting checks ({strategy_name}, {mode_name} mode)...")
            self.check_inserter.visit(ast)

    def transform_string(self, code: str) -> str:
        """
        Transform C code string to AN-encoded version

        Args:
            code: C source code as string

        Returns:
            AN-encoded C source code as string

        Raises:
            Exception: If transformation fails
        """
        # Parse the code
        preprocessed = self.preprocessor.preprocess_string(code)
        ast = self.parser.parse_string(preprocessed)

        # Transform
        self._transform_ast(ast)

        # Generate
        include_pointer_helpers = self.pointer_encoding_config.is_phase3_enabled()
        return self.code_generator.generate(
            ast,
            include_helpers=True,
            include_pointer_helpers=include_pointer_helpers,
            use_fast_pointer_helpers=False
        )
