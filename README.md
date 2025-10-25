# AN-Encoding Source Transformer

A source-to-source transformer that applies AN-encoding to C programs for arithmetic error detection.

## Overview

This tool transforms C source code to include AN-encoding, a technique that encodes arithmetic values as `v_enc = v × A` (where A = 58659) to detect computation errors caused by soft errors (bit flips).

## Current Status: Phase 1 (MVP)

Phase 1 implements basic AN-encoding for:
- Integer variables and constants (`char`, `short`, `int`)
- Basic arithmetic operations (`+`, `-`, `*`, `/`)
- Comparison operations (`==`, `!=`, `<`, `>`, `<=`, `>=`)
- User-defined functions

### Not Yet Supported (Phase 2+)
- Pointers and arrays
- Bit operations
- External library function calls
- Optimizations (accumulation-based checks)

## Installation

```bash
# Install in development mode
pip install -e .

# Install with development dependencies
pip install -e ".[dev]"
```

## Usage

```bash
# Basic usage
an-transformer input.c -o output.c

# With custom encoding constant
an-transformer input.c -o output.c --encoding-constant 58659

# Verbose output
an-transformer input.c -o output.c -v
```

## Example

**Input C code** (`example.c`):
```c
int add(int a, int b) {
    return a + b;
}

int main() {
    int x = 5;
    int y = 3;
    int z = add(x, y);
    return 0;
}
```

**Transformed code**:
```c
#include <stdio.h>
#include <stdlib.h>

#define A 58659

static inline void an_assert(int condition) {
    if (!condition) {
        fprintf(stderr, "AN-encoding error detected!\n");
        abort();
    }
}

long long add(long long a, long long b) {
    return a + b;
}

long long main() {
    long long x = 5 * 58659;
    long long y = 3 * 58659;
    long long z = add(x, y);
    return 0;
}
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=an_transformer

# Run specific test
pytest tests/test_symbol_table.py
```

### Project Structure

```
.
├── src/an_transformer/     # Main package
│   ├── __init__.py
│   ├── cli.py              # Command-line interface
│   ├── pipeline.py         # Transformation pipeline
│   ├── preprocessor.py     # C preprocessor wrapper
│   ├── parser.py           # pycparser wrapper
│   ├── symbol_table.py     # Symbol table for variables
│   ├── type_converter.py   # Type conversion (int → long long)
│   ├── value_encoder.py    # Value encoding (n → n × A)
│   ├── operation_encoder.py # Operation encoding
│   ├── function_transformer.py # Function transformation
│   ├── check_inserter.py   # Error check insertion
│   ├── code_generator.py   # C code generation
│   └── helper_functions.py # Helper function generation
├── tests/                  # Test suite
│   ├── unit/               # Unit tests
│   └── integration/        # Integration tests
├── examples/               # Example C programs
└── docs/                   # Documentation

```

## Requirements

- Python 3.7 or higher
- pycparser 2.20 or higher
- GCC or Clang (for compiling generated code)

## License

TBD

## References

Based on the AN-encoding technique described in the paper:
- "AN-Encoding: Arithmetic Error Detection through Algorithmic Number Theory"
