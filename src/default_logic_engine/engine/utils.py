from collections.abc import Callable

from default_logic_engine.parser.ast_nodes import (
    And,
    Equivalent,
    Exists,
    ForAll,
    Formula,
    Implies,
    Not,
    Or,
)


def sub_formulas(f: Formula) -> tuple[Formula, ...]:
    match f:
        case Not(op):
            return (op,)
        case (
            And(left, right)
            | Or(left, right)
            | Implies(left, right)
            | Equivalent(left, right)
        ):
            return (left, right)
        case ForAll(_, body) | Exists(_, body):
            return (body,)
        case _:
            return ()


def map_over_subformulas(f: Formula, mapping_fn: Callable[[Formula], Formula]) -> Formula:
    match f:
        case Not(operand):
            return Not(mapping_fn(operand))
        case And(left, right):
            return And(mapping_fn(left), mapping_fn(right))
        case Or(left, right):
            return Or(mapping_fn(left), mapping_fn(right))
        case Implies(left, right):
            return Implies(mapping_fn(left), mapping_fn(right))
        case Equivalent(left, right):
            return Equivalent(mapping_fn(left), mapping_fn(right))
        case ForAll(var, body):
            return ForAll(var, mapping_fn(body))
        case Exists(var, body):
            return Exists(var, mapping_fn(body))
        case _:
            return f
