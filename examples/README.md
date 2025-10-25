# Example C Programs for AN-Encoding Transformation

This directory contains test cases for Phase 1 (MVP) implementation.

## Test Cases

### 1. test_simple.c
**Purpose**: Test basic variable declaration and addition

**Features tested**:
- Variable declaration with initialization
- Constant encoding
- Addition operation

**Expected transformations**:
- `int` → `long long`
- `5` → `5 * 58659`
- `a + b` → `a + b` (preserved)

### 2. test_arithmetic.c
**Purpose**: Test all basic arithmetic operations

**Features tested**:
- Addition (`+`)
- Subtraction (`-`)
- Multiplication (`*`)
- Division (`/`)

**Expected transformations**:
- Addition/Subtraction: preserved
- Multiplication: `a * b` → `(a * b) / 58659`
- Division: `a / b` → `(a * 58659) / b`

### 3. test_function.c
**Purpose**: Test user-defined functions

**Features tested**:
- Function parameters
- Function return values
- Function calls

**Expected transformations**:
- Parameter types: `int` → `long long`
- Return types: `int` → `long long`
- Encoded values passed directly between user functions

### 4. test_comparison.c
**Purpose**: Test comparison operations and control flow

**Features tested**:
- Equality (`==`, `!=`)
- Relational (`<`, `>`, `<=`, `>=`)
- If statements

**Expected transformations**:
- Comparison operators: preserved (work on encoded values)
- Control flow: preserved

## Usage

After implementing the transformer, test with:

```bash
# Transform a test case
an-transformer examples/test_simple.c -o examples/test_simple_encoded.c

# Compile the transformed code
gcc examples/test_simple_encoded.c -o test_simple

# Run the transformed program
./test_simple
```

## Expected Results

All transformed programs should:
1. Compile successfully with GCC/Clang
2. Produce mathematically correct results
3. Detect errors if values are corrupted (when checks are inserted)

## Phase 1 Limitations

These test cases do NOT include:
- Pointers or arrays (Phase 2)
- Bit operations (Phase 3)
- External library functions like `printf` (Phase 2)
- Optimizations (Phase 3)
