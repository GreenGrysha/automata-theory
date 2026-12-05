"""Абстрактный интерпретатор для процедуры distance_after_steps.

Пользователь задаёт не конкретные числа, а их абстрактные знаки:
NEG (отрицательное), ZERO (ноль), POS (положительное), ANY (любое).
Интерпретатор читает исходный код функции ниже и вычисляет возможные
знаки переменных по ходу выполнения.
"""

import ast
import inspect
import textwrap
from itertools import product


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


NEG, ZERO, POS = -1, 0, 1
TOP = frozenset({NEG, ZERO, POS})
BOTTOM = frozenset()
NAMES = {NEG: "NEG", ZERO: "ZERO", POS: "POS"}
INPUT_SIGNS = {
    "NEG": frozenset({NEG}),
    "ZERO": frozenset({ZERO}),
    "POS": frozenset({POS}),
    "ANY": TOP,
}
ADD_TABLE = {
    (POS, POS): {POS}, (POS, ZERO): {POS}, (POS, NEG): {NEG, ZERO, POS},
    (ZERO, POS): {POS}, (ZERO, ZERO): {ZERO}, (ZERO, NEG): {NEG},
    (NEG, POS): {NEG, ZERO, POS}, (NEG, ZERO): {NEG}, (NEG, NEG): {NEG},
}
MUL_TABLE = {
    (POS, POS): {POS}, (POS, ZERO): {ZERO}, (POS, NEG): {NEG},
    (ZERO, POS): {ZERO}, (ZERO, ZERO): {ZERO}, (ZERO, NEG): {ZERO},
    (NEG, POS): {NEG}, (NEG, ZERO): {ZERO}, (NEG, NEG): {POS},
}


def sign_name(signs: frozenset) -> str:
    if signs == TOP:
        return "ANY (NEG | ZERO | POS)"
    if not signs:
        return "BOTTOM (недостижимо)"
    return " | ".join(NAMES[v] for v in sorted(signs))


def join(a: frozenset, b: frozenset) -> frozenset:
    return a | b


def negate(signs: frozenset) -> frozenset:
    return frozenset(-v for v in signs)


def abstract_binop(op: str, left: frozenset, right: frozenset) -> frozenset:
    if op == "Sub":
        right = negate(right)
        table = ADD_TABLE
    elif op == "Add":
        table = ADD_TABLE
    else:
        raise NotImplementedError(f"Операция {op} пока не поддерживается")
    result = set()
    for a, b in product(left, right):
        result.update(table[(a, b)])
    return frozenset(result)


def refine_gt_zero(signs: frozenset, holds: bool) -> frozenset:
    return signs & ({POS} if holds else {NEG, ZERO})


class SignState(dict):
    def copy(self):
        return SignState(self)

    @staticmethod
    def merge(first, second):
        keys = set(first) | set(second)
        return SignState({key: join(first.get(key, BOTTOM), second.get(key, BOTTOM)) for key in keys})


class SignInterpreter:
    def __init__(self):
        self.defs = {}
        self.expr_facts = {}
        self.trace = []

    @staticmethod
    def canon_sub(node):
        if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub)
                and isinstance(node.left, ast.Name) and isinstance(node.right, ast.Name)):
            return ("sub", node.left.id, node.right.id)
        return None

    def eval_expr(self, node, state):
        if isinstance(node, ast.Name):
            return state[node.id]
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            value = node.value
            return frozenset({POS if value > 0 else NEG if value < 0 else ZERO})
        if isinstance(node, ast.BinOp):
            op = type(node.op).__name__
            result = abstract_binop(op, self.eval_expr(node.left, state), self.eval_expr(node.right, state))
            key = self.canon_sub(node)
            if key is not None:
                fact = self.expr_facts.get(key)
                reverse = self.expr_facts.get(("sub", key[2], key[1]))
                if fact is not None:
                    result = result & fact or result
                elif reverse is not None:
                    result = result & negate(reverse) or result
            return result
        raise NotImplementedError(f"Неподдерживаемое выражение: {ast.dump(node)}")

    def record(self, label, state):
        self.trace.append((label, state.copy()))

    def exec_stmts(self, statements, state):
        for statement in statements:
            state = self.exec_stmt(statement, state)
        return state

    def exec_stmt(self, stmt, state):
        if isinstance(stmt, ast.Assign):
            value = self.eval_expr(stmt.value, state)
            target = stmt.targets[0].id
            state = state.copy()
            state[target] = value
            key = self.canon_sub(stmt.value)
            if key is not None:
                self.defs[target] = key
            else:
                self.defs.pop(target, None)
            self.record(f"Присваивание {target}", state)
            return state

        if isinstance(stmt, ast.If):
            cond = stmt.test
            if not (isinstance(cond, ast.Compare) and len(cond.ops) == 1
                    and isinstance(cond.ops[0], ast.Gt) and isinstance(cond.left, ast.Name)
                    and isinstance(cond.comparators[0], ast.Constant) and cond.comparators[0].value == 0):
                raise NotImplementedError("Поддерживается условие вида имя > 0")
            var = cond.left.id
            fact_key = self.defs.get(var)
            saved_facts = dict(self.expr_facts)
            branches = []

            then_state = state.copy()
            then_state[var] = refine_gt_zero(state[var], True)
            if then_state[var]:
                if fact_key is not None:
                    self.expr_facts[fact_key] = then_state[var]
                branches.append(self.exec_stmts(stmt.body, then_state))

            self.expr_facts = dict(saved_facts)
            else_state = state.copy()
            else_state[var] = refine_gt_zero(state[var], False)
            if else_state[var]:
                if fact_key is not None:
                    self.expr_facts[fact_key] = else_state[var]
                branches.append(self.exec_stmts(stmt.orelse, else_state))

            self.expr_facts = saved_facts
            if not branches:
                return state
            merged = branches[0]
            for branch in branches[1:]:
                merged = SignState.merge(merged, branch)
            self.record("Объединение достижимых ветвей if/else", merged)
            return merged

        if isinstance(stmt, ast.While):
            cond = stmt.test
            if not (isinstance(cond, ast.Compare) and len(cond.ops) == 1
                    and isinstance(cond.ops[0], ast.Lt)
                    and isinstance(cond.left, ast.Name) and isinstance(cond.comparators[0], ast.Name)):
                raise NotImplementedError("Поддерживается условие цикла вида имя < имя")
            left_name = cond.left.id
            right_name = cond.comparators[0].id

            def may_be_less(left, right):
                for a in left:
                    for b in right:
                        if (a == NEG and b in {NEG, ZERO, POS}) or \
                           (a == ZERO and b == POS) or \
                           (a == POS and b == POS):
                            return True
                return False

            fixed = state
            if not may_be_less(fixed[left_name], fixed[right_name]):
                self.record("Цикл while пропущен: условие недостижимо", fixed)
                return fixed
            for _ in range(100):
                after_body = self.exec_stmts(stmt.body, fixed)
                updated = SignState.merge(fixed, after_body)
                if updated == fixed:
                    self.record("Неподвижная точка цикла while", fixed)
                    return fixed
                fixed = updated
                if not may_be_less(fixed[left_name], fixed[right_name]):
                    self.record("Неподвижная точка цикла while", fixed)
                    return fixed
            raise RuntimeError("Не удалось найти неподвижную точку")

        if isinstance(stmt, (ast.Return, ast.Pass, ast.Expr)):
            return state
        raise NotImplementedError(f"Неподдерживаемый оператор: {ast.dump(stmt)}")


def analyze(func, input_signs):
    source = textwrap.dedent(inspect.getsource(func))
    tree = ast.parse(source)
    function_node = tree.body[0]
    interpreter = SignInterpreter()
    initial = SignState({arg.arg: input_signs[arg.arg] for arg in function_node.args.args})
    final_state = interpreter.exec_stmts(function_node.body, initial)
    return initial, interpreter.trace, final_state



def sign_of_number(value: int) -> frozenset:
    """Преобразует конкретное целое число в его абстрактный знак."""
    if value > 0:
        return frozenset({POS})
    if value < 0:
        return frozenset({NEG})
    return frozenset({ZERO})


def print_state(title, state):
    print(f"\n{title}")
    print("-" * 64)
    for name in ["a", "b", "limit", "x", "y", "delta", "total", "i", "result"]:
        if name in state:
            print(f"{name:10} {sign_name(state[name])}")


def run_test(a: int, b: int, limit: int, number: int) -> None:
    print("\n" + "=" * 72)
    print(f"ТЕСТ №{number}: a={a}, b={b}, limit={limit}")
    concrete_result = distance_after_steps(a, b, limit)
    print(f"Обычное выполнение функции: result = {concrete_result}")

    input_signs = {
        "a": sign_of_number(a),
        "b": sign_of_number(b),
        "limit": sign_of_number(limit),
    }
    initial, trace, final = analyze(distance_after_steps, input_signs)
    print_state("Начальные абстрактные знаки", initial)
    print("\nХод абстрактной интерпретации:")
    for index, (label, state) in enumerate(trace, 1):
        print(f"\nШаг {index}: {label}")
        for name in ["x", "y", "delta", "total", "i", "result"]:
            if name in state:
                print(f"  {name:8} -> {sign_name(state[name])}")
    print_state("ИТОГ АБСТРАКТНОЙ ИНТЕРПРЕТАЦИИ", final)
    if "result" in final:
        actual_sign = sign_name(sign_of_number(concrete_result))
        abstract_result = final["result"]
        print(f"\nПроверка: знак конкретного ответа = {actual_sign}")
        print(f"Абстрактный результат содержит этот знак: {sign_of_number(concrete_result).issubset(abstract_result)}")


def main():
    tests = [
        (5, 2, 3),
        (2, 5, 0),
        (-4, -4, 3),
        (-2, 3, 2),
        (3, -4, 1),
        (0, 0, 0),
        (7, 2, -3),
    ]
    print("АБСТРАКТНАЯ ИНТЕРПРЕТАЦИЯ ПРОЦЕДУРЫ distance_after_steps")
    print("Для каждого теста программа показывает конкретный ответ функции")
    print("и абстрактные знаки переменных, полученные анализом её исходного кода.")
    for index, (a, b, limit) in enumerate(tests, 1):
        run_test(a, b, limit, index)


if __name__ == "__main__":
    main()
