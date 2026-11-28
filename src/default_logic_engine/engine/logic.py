from collections.abc import Iterable
from dataclasses import dataclass
from functools import reduce

import sympy
from sympy.logic.boolalg import Boolean

from default_logic_engine.engine.grounding import GroundingError
from default_logic_engine.parser.ast_nodes import (
    And,
    Constant,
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


@dataclass(frozen=True)
class DefaultSymPY:
    name: str
    prerequisite: Boolean
    justifications: tuple[Boolean, ...]
    consequence: Boolean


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


def default_to_sympy(d: Default, number: int):
    default_unpacked: tuple[Formula, ...] = (
        d.prerequisite,
        *d.justifications,
        d.consequence,
    )
    default_sympy = tuple(to_sympy(component) for component in default_unpacked)
    return DefaultSymPY(
        f"d{number}", default_sympy[0], default_sympy[1:-1], default_sympy[-1]
    )


def from_sympy(f: Boolean) -> Formula:
    if f == sympy.true:
        return Truthy()
    if f == sympy.false:
        return Falsy()
    if isinstance(f, sympy.Symbol):
        name = f.name
        if "(" not in name:
            return Predicate(name) if name[0].isupper() else Proposition(name)
        pred_name, rest = name.split("(", 1)
        args = tuple(Constant(a) for a in rest.rstrip(")").split(","))
        return Predicate(pred_name, args)
    if isinstance(f, sympy.Not):
        operand = f.args[0]
        if isinstance(operand, Boolean):
            return Not(from_sympy(operand))
        else:
            raise TypeError(f"Unmatched types, expected boolean got {operand!r}")            
    if isinstance(f, sympy.And):
        return reduce(And, (from_sympy(a) for a in f.args))
    if isinstance(f, sympy.Or):
        return reduce(Or, (from_sympy(a) for a in f.args))
    if isinstance(f, sympy.Implies):
        left = f.args[0]
        right = f.args[1]
        if isinstance(left, Boolean) and isinstance(right, Boolean):
            return Implies(from_sympy(left), from_sympy(right))
        else:
            raise TypeError(f"Unmatched types, expected boolean got {left!r}")
    if isinstance(f, sympy.Equivalent):
        if len(f.args) != 2:
            raise ValueError("Only binary Equivalent is supported")
        return Equivalent(from_sympy(f.args[0]), from_sympy(f.args[1]))
    raise ValueError(f"Unsupported SymPy expression: {f!r}")


def default_from_sympy(d: DefaultSymPY) -> Default:
    return Default(
        from_sympy(d.prerequisite),
        tuple(from_sympy(j) for j in d.justifications),
        from_sympy(d.consequence),
    )


@dataclass()
class Extension:
    applied: tuple[DefaultSymPY, ...]
    extended_world: list[Boolean]
    group_id: int | None = None

    def __str__(self):
        return (
            f"\nExtension {application_names(self.applied)} | {f'g{self.group_id}' if self.group_id is not None else ''}:\n"
            f"{'\n'.join(f'- {f}' for f in self.extended_world)}\n"
        )

    def __eq__(self, value: object, /) -> bool:
        if not isinstance(value, Extension):
            return NotImplemented

        if frozenset(value.extended_world) == frozenset(self.extended_world):
            return True

        return all(
            entails(value.extended_world, f) for f in self.extended_world
        ) and all(entails(self.extended_world, f) for f in value.extended_world)


def is_consistent(formulas: Iterable[Boolean]):
    return sympy.satisfiable(sympy.And(*formulas)) is not False


def entails(formulas: list[Boolean], phi: Boolean):
    return not is_consistent(formulas + [sympy.Not(phi)])


def successful_default_application(
    applied: tuple[DefaultSymPY, ...], current_world: list[Boolean]
):
    for default in applied:
        for justification in default.justifications:
            if entails(current_world, sympy.Not(justification)):
                return False

    return True


def application_names(defaults: tuple[DefaultSymPY, ...]):
    return tuple(d.name for d in defaults)

from itertools import combinations

def is_ambiguous(results: dict[tuple[str, ...], Extension]) -> bool:
    """True if some two extensions have an inconsistent union."""

    reps: dict[int, Extension] = {}
    for ext in results.values():
        if ext.group_id is not None:
            reps.setdefault(ext.group_id, ext)

    return any(
        not is_consistent(a.extended_world + b.extended_world)
        for a, b in combinations(reps.values(), 2)
    )
def compute_extension(world: list[Boolean], defaults: list[DefaultSymPY]):
    results: dict[tuple[str, ...], Extension] = {}

    if not is_consistent(world):
        all_consequences = [d.consequence for d in defaults]  # [] if no defaults
        results[("W_INC",)] = Extension(
            (DefaultSymPY("W_INC", sympy.true, (), sympy.false),),
            world + all_consequences,
        )
        _group_extensions(results)
        return True, results

    if len(defaults) == 0:
        results[("W_NONE",)] = Extension(
            (DefaultSymPY("W_NONE", sympy.true, (), sympy.false),),
            world,
        )
        _group_extensions(results)
        return False, results

    _explore_extensions((), defaults, world, results)
    _group_extensions(results)
    return False, results


def _group_extensions(results: dict[tuple[str, ...], Extension]):
    groups: list[tuple[Extension, list[tuple[str, ...]]]] = []
    for name, ext in results.items():
        for group in groups:
            if group[0] == ext:
                group[1].append(name)
                break
        else:
            groups.append((ext, [name]))

    for i, group in enumerate(groups):
        for name in group[1]:
            results[name].group_id = i


def _explore_extensions(
    applied: tuple[DefaultSymPY, ...],
    defaults: list[DefaultSymPY],
    current_world: list[Boolean],
    results: dict[tuple[str, ...], Extension],
):
    if not successful_default_application(applied, current_world):
        return

    candidates: list[DefaultSymPY] = []
    applied_set = {a.name for a in applied}
    for default in defaults:
        if (
            default.name not in applied_set
            and entails(current_world, default.prerequisite)
            and all(
                is_consistent(current_world + [justification])
                for justification in default.justifications
            )
        ):
            candidates.append(default)

    if len(candidates) == 0:
        results[application_names(applied)] = Extension(applied, current_world)
        return

    for default in candidates:
        _explore_extensions(
            applied + (default,),
            defaults,
            current_world + [default.consequence],
            results,
        )
