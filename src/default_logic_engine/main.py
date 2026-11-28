from pathlib import Path

from default_logic_engine.gui.main_window import run_gui
from sympy import Implies, Not, Symbol, false

from default_logic_engine.engine.cleaning import clean_world
from default_logic_engine.engine.core import DefaultTheory
from default_logic_engine.engine.grounding import (
    build_domain,
    check_grounded_world,
    ground_default,
    ground_formula,
)
from default_logic_engine.engine.logic import entails, is_consistent, to_sympy
from default_logic_engine.model.model import TESTING_DIR, DefaultEngine
from default_logic_engine.parser.ast_nodes import Default, Formula
from default_logic_engine.parser.parser import (
    ParsingError,
    parse_default,
    parse_formula,
)

TESTING_TITLE = "UI And integration"


def sympy_logic_test():
    print("SYMPY Tests")
    p, q, r = Symbol("p"), Symbol("q"), Symbol("r")
    print(f"[p -> q, p] => q: {entails([Implies(p, q), p], q)}")
    print(f"[p] => q:  {entails([p], q)}")
    print(f"consistent [p, ~p]: {is_consistent([Not(p), p])}")
    print(f"consistent empty: {is_consistent([])}")
    print(f"[false] => r (anything): {entails([false], r)}")


def build_theory_test(
    formulas: list[Formula], defaults: list[Default], domain: list[str]
):
    full_domain, _ = build_domain(set(domain), formulas)
    print("Building Theory: ")
    print(f"Domain: {full_domain}")

    # Grounding Formulas and Defaults
    print("Step 1: Grounding")
    grounded_formulas = []
    grounded_defaults = []
    for f in formulas:
        grounded = ground_formula(f, sorted(full_domain))
        grounded_formulas.extend(grounded)
        print(10 * "-")
        for g in grounded:
            print(f"- {g.present()}")
    for d in defaults:
        grounded = ground_default(d, sorted(full_domain))
        grounded_defaults.extend(grounded)
        print(10 * "-")
        for g in grounded:
            print(f"- {g.present()}")

    print("Step 2: Cleaning")
    clean_formulas = clean_world(grounded_formulas)
    print(f"Clean Formulas ({len(clean_formulas)})")
    for cf in clean_formulas:
        print(f"cf> {cf}")

    print(
        f"Checking If all formulas are grounded: {check_grounded_world(clean_formulas, grounded_defaults)}"
    )

    print("Step 3: Turning into SymPY")
    sympy_formulas = [to_sympy(cf) for cf in clean_formulas]
    for sf in sympy_formulas:
        print(f"sf> {sf}")

    print("Actual Class")
    theory = DefaultTheory(formulas, defaults, domain, name="testing_theory")
    theory.save_to_json()


def build_theory_class(path: str):
    theory = DefaultTheory.load_from_json(path)
    print("Loaded Theory")
    print(theory)
    return theory


def REPL_test_env():
    formulas: list[Formula] = []
    domain: list[str] = []
    defaults: list[Default] = []

    while True:
        type = input("Enter (f/d/c/b/x): ")
        if type not in ["f", "d", "x", "c", "b"]:
            print("Try again")
            continue

        if type == "x":
            break

        text = input("> ")

        try:
            match type:
                case "f":
                    formula = parse_formula(text)
                    print(f"Formula: {formula.present()}")
                    formulas.append(formula)
                case "d":
                    default = parse_default(text)
                    print(f"Default: {default.present()}")
                    defaults.append(default)
                case "c":
                    domain.append(text)
                case "b":
                    build_theory_test(formulas, defaults, domain)

        except ParsingError as err:
            print(str(err))
            continue


def test_select_example():
    paths = sorted(Path(TESTING_DIR).iterdir())

    for i, path in enumerate(paths):
        print(f"{i}. {path}")

    num = int(input("Load Example number: "))
    theory = build_theory_class(str(paths[num]))

    while True:
        phi = input("Query Phi: ")
        try:
            phi = parse_formula(phi)
            phi_instances = ground_formula(phi, theory.domain)
            phi_instances = [to_sympy(phi) for phi in phi_instances]
            result = theory.query(phi_instances)
            print(result)
        except ParsingError as err:
            print(str(err))
            continue


def main():
    print(f"Currently doing {TESTING_TITLE}")
    model = DefaultEngine()
    run_gui(model)
main()
