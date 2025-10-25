/*
 * Test Case: Comparison Operations
 *
 * Purpose: Test comparison operators and control flow
 *
 * Expected transformation:
 * - int → long long
 * - Comparison operators → preserved (work on encoded values)
 * - Control flow preserved
 */

int main() {
    int a = 10;
    int b = 5;
    int result = 0;

    // Equality
    if (a == b) {
        result = 1;
    }

    // Inequality
    if (a != b) {
        result = 2;
    }

    // Greater than
    if (a > b) {
        result = 3;
    }

    // Less than
    if (a < b) {
        result = 4;
    }

    // Greater than or equal
    if (a >= b) {
        result = 5;
    }

    // Less than or equal
    if (a <= b) {
        result = 6;
    }

    return result;
}
