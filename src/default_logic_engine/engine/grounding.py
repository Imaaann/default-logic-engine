from collections.abc import Iterable
from copy import copy
from itertools import product

from default_logic_engine.engine.utils import map_over_subformulas, sub_formulas
from default_logic_engine.parser.ast_nodes import (
    And,
    Constant,
    Default,
    Exists,
    Falsy,
    ForAll,
    Formula,
    Or,
    Predicate,
    Truthy,
    Variable,
)


class GroundingError(ValueError):
    """Class for Grounding Errors"""


def collect_constants(f: Formula):
    if isinstance(f, Predicate):
        return {term.name for term in f.arguments if isinstance(term, Constant)}

    constants: set[str] = set()

    for sub_formula in sub_formulas(f):
        consts = collect_constants(sub_formula)
        constants = constants | consts

    return constants


def build_domain(user_domain: set[str], formulas: Iterable[Formula]):
    auto_constants: set[str] = set()

    for f in formulas:
        auto_constants |= collect_constants(f)

    return (user_domain | auto_constants, auto_constants)


def free_variables(f: Formula, bound_variables: set[str]) -> set[str]:
    if isinstance(f, Predicate):
        return {
            term.name
            for term in f.arguments
            if isinstance(term, Variable) and term.name not in bound_variables
        }
    elif isinstance(f, ForAll | Exists):
        return free_variables(f.body, bound_variables | {f.variable})
    else:
        sub_forms = sub_formulas(f)
        free_vars: set[str] = set()

        for sub_f in sub_forms:
            free_vars |= free_variables(sub_f, bound_variables)

        return free_vars


def and_all(formulas: Iterable[Formula]):
    result: Formula = Truthy()
    for f in formulas:
        result = And(result, f)
    return result


def or_all(formulas: Iterable[Formula]):
    result: Formula = Falsy()
    for f in formulas:
        result = Or(result, f)
    return result


def ground_quantifier(f: Formula, domain: list[str]):
    match f:
        case ForAll(name, body):
            clean_body = ground_quantifier(body, domain)

            if len(domain) == 0:
                raise GroundingError(
                    f"Grounding Quantifier (ForAll) without constants in domain. {f.present()}"
                )

            result = and_all(
                [substitute_var(clean_body, {name: constant}) for constant in domain]
            )
            return result
        case Exists(name, body):
            clean_body = ground_quantifier(body, domain)
            if len(domain) == 0:
                raise GroundingError(
                    f"Grounding Quantifier (Exists) without constants in domain. {f.present()}"
                )

            result = or_all(
                [substitute_var(clean_body, {name: constant}) for constant in domain]
            )
            return result
        case _:
            return map_over_subformulas(f, lambda form: ground_quantifier(form, domain))


def ground_free_vars(f: Formula, domain: list[str]) -> list[Formula]:
    free_vars = sorted(free_variables(f, set()))
    if len(free_vars) == 0:
        return [f]
    grounded_formulas: list[Formula] = []

    if len(domain) == 0:
        raise GroundingError(
            f"Grounding Formula with free variables without a domain: {f.present()}"
        )

    for combo in product(domain, repeat=len(free_vars)):
        mapping = dict(zip(free_vars, combo))
        formula = substitute_var(f, mapping)
        grounded_formulas.append(formula)

    return grounded_formulas


def ground_formula(f: Formula, domain: list[str]):
    no_quantifier_formula = ground_quantifier(f, domain)
    grounded_formulas = ground_free_vars(no_quantifier_formula, domain)

    return grounded_formulas


def ground_default(d: Default, domain: list[str]):
    default_spread: tuple[Formula, ...] = (
        d.prerequisite,
        *d.justifications,
        d.consequence,
    )
    default_spread = tuple(
        ground_quantifier(component, domain) for component in default_spread
    )
    free_vars = set()
    for component in default_spread:
        free_vars |= free_variables(component, set())

    free_vars = sorted(free_vars)
    if len(free_vars) == 0:
        return [Default(default_spread[0], default_spread[1:-1], default_spread[-1])]

    if len(domain) == 0:
        raise GroundingError(
            f"Grounding Default with free variables without a domain: {d.present()}"
        )

    defaults: list[Default] = []
    for combo in product(domain, repeat=len(free_vars)):
        mapping = dict(zip(free_vars, combo))
        grounded_default = tuple(
            substitute_var(component, mapping) for component in default_spread
        )
        defaults.append(
            Default(grounded_default[0], grounded_default[1:-1], grounded_default[-1])
        )

    return defaults


def substitute_var(f: Formula, mapping: dict[str, str]) -> Formula:
    mapping_new: dict[str, str] = {}
    match f:
        case Predicate(n, args):
            sub_args = tuple(
                Constant(mapping[v.name])
                if isinstance(v, Variable) and v.name in mapping
                else Variable(v.name)
                if isinstance(v, Variable)
                else Constant(v.name)
                for v in args
            )
            return Predicate(n, sub_args)
        case ForAll(name, body):
            mapping_new = copy(mapping)
            mapping_new.pop(name, None)
            return ForAll(name, substitute_var(body, mapping_new))
        case Exists(name, body):
            mapping_new = copy(mapping)
            mapping_new.pop(name, None)
            return Exists(name, substitute_var(body, mapping_new))
        case _:
            return map_over_subformulas(f, lambda form: substitute_var(form, mapping))

def check_grounded(f: Formula):
    match f:
        case ForAll(_, _) | Exists(_, _) | Variable(_):
            return False
        case _:
            return all(check_grounded(sub_f) for sub_f in sub_formulas(f))

def check_grounded_world(formulas: list[Formula], defaults: list[Default]):
    to_check = list(formulas)
    for d in defaults:
        default_unpacked: tuple[Formula, ...] = (d.prerequisite, *d.justifications, d.consequence)
        to_check.extend(default_unpacked)

    return all(check_grounded(f) for f in formulas)
        
