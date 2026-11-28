from application import cart_total


def test_intentional_failure():
    assert cart_total([100], 0) == 99, 'INTENTIONAL_PACKAGE_FAILURE'
