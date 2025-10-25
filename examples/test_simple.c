/*
 * Test Case: Simple Addition
 *
 * Purpose: Test basic variable declaration, constant encoding, and addition
 *
 * Expected transformation:
 * - int → long long
 * - Constants 5, 3 → 5*58659, 3*58659
 * - Addition a + b → a + b (preserved)
 */

int main() {
    int a = 5;
    int b = 3;
    int c = a + b;
    return 0;
}
