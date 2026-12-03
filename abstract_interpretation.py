"""
Часть 2. Процедура для абстрактной интерпретации.

Исследуемая процедура содержит более 10 строк исполняемого кода.
Она вычисляет расстояние между a и b и увеличивает его на limit,
если limit положителен.
"""


def distance_after_steps(a: int, b: int, limit: int) -> int:
    x = a
    y = b
    delta = x - y
    if delta > 0:
        total = delta
    else:
        total = y - x
    i = 0
    while i < limit:
        total = total + 1
        i = i + 1
    result = total
    return result


def main() -> None:
    examples = [
        (8, 3, 2),
        (2, 7, 0),
        (-4, -4, 3),
        (1, 5, -2),
    ]
    for a, b, limit in examples:
        print(
            f"a={a}, b={b}, limit={limit} -> "
            f"{distance_after_steps(a, b, limit)}"
        )


if __name__ == "__main__":
    main()
