BASIS_LOW = (1, 3, 7, 11, 9, 5, 3, 1)
BASIS_HIGH = (9, 7, 3, 1, 2, 4, 6, 9)


def mixed(low, high):
    return [round(a * low + b * high, 5) for a, b in zip(BASIS_LOW, BASIS_HIGH, strict=True)]
