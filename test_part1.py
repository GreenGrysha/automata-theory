"""Контрольные проверки вычислителя варианта 4."""

from part1_primitive_recursion import (
    Z,
    compute,
    compute_encoded,
    z_predecessor,
    z_successor,
)


CASES = [
    (0, 0, -1),
    (1, 0, 0),
    (2, 3, 4),
    (5, 2, 12),
    (-2, 3, -12),
    (3, -4, -6),
    (-2, -3, 6),
    (10, -1, 0),
]


def main() -> None:
    for x, y, expected in CASES:
        actual = compute(x, y)
        assert actual == expected, (
            f"Ошибка для ({x}, {y}): ожидалось {expected}, получено {actual}"
        )
        print(f"f({x}, {y}) = {actual} [OK]")

    for n in range(-20, 21):
        value = Z.from_int(n)
        assert z_successor(value).to_int() == n + 1
        assert z_predecessor(value).to_int() == n - 1

    for x in range(-10, 11):
        for y in range(-10, 11):
            assert compute_encoded(Z.from_int(x), Z.from_int(y)).to_int() == (x - 1) * (y + 1)

    print(f"Успешно пройдено примеров функции: {len(CASES)}")
    print("Дополнительно проверены successor/predecessor на [-20; 20]")
    print("Дополнительно проверены 441 пары аргументов из [-10; 10]")


if __name__ == "__main__":
    main()
