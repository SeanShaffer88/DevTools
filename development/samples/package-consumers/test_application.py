"""Original positive pytest cases, including parameterization and exception checks."""
import pytest
from application import cart_total


@pytest.mark.parametrize('prices,discount,expected', [([], 0, 0), ([100, 250], 0, 350), ([100, 250], 20, 280)])
def test_totals(prices, discount, expected):
    assert cart_total(prices, discount) == expected
    assert cart_total((price for price in prices), discount) == expected


@pytest.mark.parametrize('prices,discount', [([-1], 0), ([True], 0), ([100], 101)])
def test_invalid_inputs(prices, discount):
    with pytest.raises(ValueError):
        cart_total(prices, discount)
