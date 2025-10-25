/*
 * Test Case: Arithmetic Operations
 *
 * Purpose: Test all basic arithmetic operations (+, -, *, /)
 *
 * Expected transformation:
 * - int → long long
 * - Constants → n * 58659
 * - Addition/Subtraction → preserved
 * - Multiplication: (m_enc * n_enc) / A
 * - Division: (m_enc * A) / n_enc
 */

int main() {
    int a = 10;
    int b = 5;

    // Addition
    int sum = a + b;

    // Subtraction
    int diff = a - b;

    // Multiplication
    int prod = a * b;

    // Division
    int quot = a / b;

    return 0;
}
