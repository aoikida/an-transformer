/*
 * Test Case: User-Defined Functions
 *
 * Purpose: Test function parameter and return value transformation
 *
 * Expected transformation:
 * - Function parameters: int → long long
 * - Return type: int → long long
 * - Function calls: pass encoded values directly
 */

int add(int a, int b) {
    return a + b;
}

int multiply(int x, int y) {
    return x * y;  // Should be transformed to (x * y) / A
}

int main() {
    int x = 5;
    int y = 3;

    int sum = add(x, y);
    int prod = multiply(x, y);

    return 0;
}
