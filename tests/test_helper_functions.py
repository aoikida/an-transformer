"""
Unit tests for HelperFunctionWriter
"""

import sys
sys.path.insert(0, 'pycparser')

from an_transformer.helper_functions import HelperFunctionWriter


class TestHelperFunctionWriter:
    """Test cases for HelperFunctionWriter"""

    def test_get_encoding_constant(self):
        """Test that encoding constant is correct"""
        assert HelperFunctionWriter.get_encoding_constant() == 58659

    def test_get_helper_functions_returns_string(self):
        """Test that get_helper_functions returns a string"""
        result = HelperFunctionWriter.get_helper_functions()
        assert isinstance(result, str)
        assert len(result) > 0

    def test_helper_functions_contain_includes(self):
        """Test that helper functions contain necessary includes"""
        result = HelperFunctionWriter.get_helper_functions()
        assert "#include <stdio.h>" in result
        assert "#include <stdlib.h>" in result

    def test_helper_functions_contain_define_a(self):
        """Test that helper functions define constant A"""
        result = HelperFunctionWriter.get_helper_functions()
        assert "#define A 58659" in result

    def test_helper_functions_contain_an_assert(self):
        """Test that helper functions contain an_assert"""
        result = HelperFunctionWriter.get_helper_functions()
        assert "void an_assert(int condition)" in result
        assert "fprintf(stderr" in result
        assert "abort()" in result

    def test_helper_functions_contain_an_decode(self):
        """Test that helper functions contain an_decode"""
        result = HelperFunctionWriter.get_helper_functions()
        assert "long long an_decode" in result
        assert "v_enc % A == 0" in result
        assert "v_enc / A" in result

    def test_helper_functions_contain_an_encode(self):
        """Test that helper functions contain an_encode"""
        result = HelperFunctionWriter.get_helper_functions()
        assert "unsigned long long an_encode" in result
        assert "v * A" in result

    def test_helper_functions_are_inline(self):
        """Test that helper functions are declared as inline"""
        result = HelperFunctionWriter.get_helper_functions()
        assert "static inline void an_assert" in result
        assert "static inline long long an_decode" in result
        assert "static inline unsigned long long an_encode" in result
