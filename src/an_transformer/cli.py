"""
Command Line Interface for AN-Encoding Transformer
"""

import sys
import argparse
from pathlib import Path
from typing import Optional

from an_transformer.pipeline import TransformerPipeline, TransformConfig
from an_transformer.preprocessor import PreprocessorConfig


class CLI:
    """Command-line interface for the AN-encoding transformer"""

    def __init__(self):
        """Initialize CLI"""
        self.parser = self._create_parser()

    def _create_parser(self) -> argparse.ArgumentParser:
        """
        Create argument parser

        Returns:
            Configured ArgumentParser instance
        """
        parser = argparse.ArgumentParser(
            prog='an-transformer',
            description='Transform C source code to use AN-encoding for error detection',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog='''
Examples:
  # Transform a single file
  an-transformer input.c -o output.c

  # Transform with custom encoding constant
  an-transformer input.c -o output.c --encoding-constant 12345

  # Disable runtime checks
  an-transformer input.c -o output.c --no-checks

  # Use custom preprocessor
  an-transformer input.c -o output.c --cpp-path /usr/bin/gcc

For more information, visit: https://github.com/yourusername/an-transformer
            '''
        )

        # Positional argument
        parser.add_argument(
            'input_file',
            type=str,
            help='Input C source file to transform'
        )

        # Optional arguments
        parser.add_argument(
            '-o', '--output',
            type=str,
            default=None,
            help='Output file path (default: <input>_encoded.c)'
        )

        parser.add_argument(
            '--encoding-constant',
            type=int,
            default=58659,
            help='Encoding constant A (default: 58659)'
        )

        parser.add_argument(
            '--no-checks',
            action='store_true',
            help='Disable runtime error checks'
        )

        parser.add_argument(
            '--cpp-path',
            type=str,
            default='gcc',
            help='Path to C preprocessor (default: gcc)'
        )

        parser.add_argument(
            '--cpp-args',
            type=str,
            nargs='*',
            default=[],
            help='Additional arguments for the C preprocessor'
        )

        parser.add_argument(
            '-v', '--verbose',
            action='store_true',
            help='Enable verbose output'
        )

        parser.add_argument(
            '--version',
            action='version',
            version='%(prog)s 0.1.0 (Phase 1 MVP)'
        )

        return parser

    def run(self, args: Optional[list[str]] = None) -> int:
        """
        Run the CLI

        Args:
            args: Command-line arguments (None to use sys.argv)

        Returns:
            Exit code (0 for success, non-zero for error)
        """
        # Parse arguments
        parsed_args = self.parser.parse_args(args)

        # Convert input file to Path
        input_file = Path(parsed_args.input_file)

        # Determine output file
        if parsed_args.output:
            output_file = Path(parsed_args.output)
        else:
            # Default: <input>_encoded.c
            output_file = input_file.parent / f"{input_file.stem}_encoded{input_file.suffix}"

        # Check if input file exists
        if not input_file.exists():
            print(f"Error: Input file not found: {input_file}", file=sys.stderr)
            return 1

        # Create preprocessor config
        preprocessor_config = PreprocessorConfig(
            cpp_path=parsed_args.cpp_path,
            cpp_args=parsed_args.cpp_args
        )

        # Create transform config
        transform_config = TransformConfig(
            encoding_constant=parsed_args.encoding_constant,
            enable_checks=not parsed_args.no_checks,
            preprocessor_config=preprocessor_config
        )

        # Create pipeline
        pipeline = TransformerPipeline(transform_config)

        # Perform transformation
        if parsed_args.verbose:
            print(f"Input file: {input_file}")
            print(f"Output file: {output_file}")
            print(f"Encoding constant: {parsed_args.encoding_constant}")
            print(f"Checks enabled: {not parsed_args.no_checks}")
            print(f"Preprocessor: {parsed_args.cpp_path}")
            print()

        try:
            success = pipeline.transform(input_file, output_file)

            if success:
                if not parsed_args.verbose:
                    print(f"✓ Successfully transformed {input_file} -> {output_file}")
                return 0
            else:
                print(f"✗ Transformation failed", file=sys.stderr)
                return 2

        except KeyboardInterrupt:
            print("\n✗ Transformation interrupted by user", file=sys.stderr)
            return 130  # Standard exit code for SIGINT

        except Exception as e:
            print(f"✗ Unexpected error: {e}", file=sys.stderr)
            if parsed_args.verbose:
                import traceback
                traceback.print_exc()
            return 3


def main():
    """Main entry point for the CLI"""
    cli = CLI()
    exit_code = cli.run()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
