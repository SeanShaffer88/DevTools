"""Original small domain function with explicit invalid-input behavior."""


def cart_total(prices, discount_percent=0):
    if not 0 <= discount_percent <= 100:
        raise ValueError('Discount must be between zero and one hundred')
    total = 0
    for price in prices:
        if type(price) is not int or price < 0:
            raise ValueError('Prices must be nonnegative integer cents')
        total += price
    return total * (100 - discount_percent) // 100
