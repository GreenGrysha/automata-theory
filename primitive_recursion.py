"""Вычислитель f(x, y) = (x - 1) * (y + 1).

Вычислительное ядро использует представление натуральных чисел Пеано
(0 и конструктор S), схему примитивной рекурсии и конечные знаковые
ветвления. Преобразование Python int <-> представление Пеано — только
ввод/вывод, вне вычислительного ядра.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import TypeAlias


Nat: TypeAlias = tuple["Nat"] | None
ZERO: Nat = None


def nat_succ(n: Nat) -> Nat:
    """S(n): базовая функция следования, конструктор Пеано."""
    return (n,)


def nat_pred(n: Nat) -> Nat:
    """P(0)=0; P(S(n))=n — примитивно-рекурсивный предшественник."""
    if n is ZERO:
        return ZERO
    return n[0]


def nat_add(x: Nat, y: Nat) -> Nat:
    """add(x,0)=x; add(x,S(y))=S(add(x,y))."""
    if y is ZERO:
        return x
    return nat_succ(nat_add(x, nat_pred(y)))


def nat_mul(x: Nat, y: Nat) -> Nat:
    """mul(x,0)=0; mul(x,S(y))=add(mul(x,y),x)."""
    if y is ZERO:
        return ZERO
    return nat_add(nat_mul(x, nat_pred(y)), x)


def nat_from_int(value: int) -> Nat:
    """Кодирование Python int как Пеано; только операция ввода."""
    if value < 0:
        raise ValueError("Ожидалось натуральное число")
    result = ZERO
    for _ in range(value):
        result = nat_succ(result)
    return result


def nat_to_int(value: Nat) -> int:
    """Декодирование Пеано в Python int; только операция вывода."""
    result = 0
    current = value
    while current is not ZERO:
        result += 1
        current = current[0]
    return result


@dataclass(frozen=True)
class Z:
    """Код целого: знак ±1 и натуральный модуль в представлении Пеано."""
    sign: int
    magnitude: Nat

    def __post_init__(self) -> None:
        if self.sign not in (-1, 1):
            raise ValueError("Знак должен быть -1 или 1")
        if self.magnitude is ZERO and self.sign == -1:
            object.__setattr__(self, "sign", 1)

    @staticmethod
    def from_int(value: int) -> "Z":
        """Кодирование входного Python int (вспомогательная операция ввода)."""
        return Z(-1, nat_from_int(-value)) if value < 0 else Z(1, nat_from_int(value))

    def to_int(self) -> int:
        """Декодирование результата (вспомогательная операция вывода)."""
        return self.sign * nat_to_int(self.magnitude)


def z_successor(value: Z) -> Z:
    """Следование на Z через PR-функции S/P и конечное ветвление."""
    if value.sign == 1:
        return Z(1, nat_succ(value.magnitude))
    if value.magnitude is not ZERO and value.magnitude[0] is ZERO:
        return Z(1, ZERO)
    return Z(-1, nat_pred(value.magnitude))


def z_predecessor(value: Z) -> Z:
    """Предшественник на Z через PR-функции S/P и конечное ветвление."""
    if value.sign == -1:
        return Z(-1, nat_succ(value.magnitude))
    if value.magnitude is ZERO:
        return Z(-1, nat_from_int(1))
    return Z(1, nat_pred(value.magnitude))


def z_multiply(left: Z, right: Z) -> Z:
    """Умножение целых: PR-умножение модулей и конечная таблица знаков."""
    magnitude = nat_mul(left.magnitude, right.magnitude)
    if magnitude is ZERO:
        return Z(1, ZERO)
    sign = 1 if left.sign == right.sign else -1
    return Z(sign, magnitude)


def compute_encoded(x: Z, y: Z) -> Z:
    """Вычислительное ядро над знаково-кодированными целыми числами."""
    x_minus_one = z_predecessor(x)
    y_plus_one = z_successor(y)
    return z_multiply(x_minus_one, y_plus_one)


def compute(x: int, y: int) -> int:
    """Удобная оболочка: ввод/вывод Python int вокруг PR-ядра."""
    result = compute_encoded(Z.from_int(x), Z.from_int(y))
    return result.to_int()


def main() -> None:
    parser = argparse.ArgumentParser(description="f(x,y)=(x-1)*(y+1)")
    parser.add_argument("x", type=int)
    parser.add_argument("y", type=int)
    args = parser.parse_args()
    print(f"f({args.x}, {args.y}) = ({args.x} - 1) * ({args.y} + 1) = {compute(args.x, args.y)}")


if __name__ == "__main__":
    main()
