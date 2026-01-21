"""Example test file to verify the test framework setup."""
import pytest

class TestExample:
    """Example test class."""

    def test_example(self):
        """Simple test that should always pass."""
        assert 1 + 1 == 2

    @pytest.mark.parametrize("a,b,expected", [
        (1, 2, 3),
        (5, 5, 10),
        (0, 0, 0),
    ])
    def test_addition(self, a, b, expected):
        """Test addition with different parameters."""
        assert a + b == expected
