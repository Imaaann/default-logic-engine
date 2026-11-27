from collections.abc import Iterable
from dataclasses import dataclass

import sympy
from sympy.logic.boolalg import Boolean

from default_logic_engine.engine.grounding import GroundingError
from default_logic_engine.parser.ast_nodes import (
    And,
    Default,
    Equivalent,
    Exists,
    Falsy,
    ForAll,
    Formula,
    Implies,
    Not,
    Or,
    Predicate,
    Proposition,
    Truthy,
    Variable,
)


def to_sympy(f: Formula) -> Boolean:
    match f:
        case Truthy():
            return sympy.true
        case Falsy():
            return sympy.false
        case Not(operand):
            return sympy.Not(to_sympy(operand))
        case And(left, right):
            return sympy.And(to_sympy(left), to_sympy(right))
        case Or(left, right):
            return sympy.Or(to_sympy(left), to_sympy(right))
        case Implies(left, right):
            return sympy.Implies(to_sympy(left), to_sympy(right))
        case Equivalent(left, right):
            return sympy.Equivalent(to_sympy(left), to_sympy(right))
        case Predicate(name, args):
            if len(args) == 0:
                return sympy.Symbol(name)
            return sympy.Symbol(f"{name}({','.join(arg.name for arg in args)})")
        case Proposition(name):
            return sympy.Symbol(name)
        case Variable(_) | ForAll(_, _) | Exists(_, _):
            raise GroundingError("Formula Has not been grounded")


@dataclass(frozen=True)
class DefaultSymPY:
    prerequisite: Boolean
    justifications: tuple[Boolean, ...]
    consequence: Boolean


def default_to_sympy(d: Default):
    default_unpacked: tuple[Formula, ...] = (
        d.prerequisite,
        *d.justifications,
        d.consequence,
    )
    default_sympy = tuple(to_sympy(component) for component in default_unpacked)
    return DefaultSymPY(default_sympy[0], default_sympy[1:-1], default_sympy[-1])


def is_consistent(formulas: Iterable[Boolean]):
    return sympy.satisfiable(sympy.And(*formulas)) is not False


def entails(formulas: list[Boolean], phi: Boolean):
    return not is_consistent(formulas + [sympy.Not(phi)])
