from default_logic_engine.engine.cleaning import clean_world
from default_logic_engine.engine.grounding import (
    build_domain,
    check_grounded_world,
    ground_default,
    ground_formula,
)
from default_logic_engine.parser.ast_nodes import Default, Formula
from default_logic_engine.parser.parser import (
    ParsingError,
    parse_default,
    parse_formula,
)

TESTING_TITLE = "Grounding Formulas and Defaults"


def build_theory_test(formulas: list[Formula], defaults: list[Default], domain: list[str]):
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
        print(10*"-")
        for g in grounded:
            print(f"- {g.present()}")
    for d in defaults:
        grounded = ground_default(d, sorted(full_domain))
        grounded_defaults.extend(grounded)
        print(10*"-")
        for g in grounded:
            print(f"- {g.present()}")

    print("Step 2: Cleaning")
    clean_formulas = clean_world(grounded_formulas)
    print(f"Clean Formulas ({len(clean_formulas)})")
    for cf in clean_formulas:
        print(f"cf> {cf}")

    print(f"Checking If all formulas are grounded: {check_grounded_world(clean_formulas, grounded_defaults)}")
    
    
def main():
    print(f"Currently Testing: {TESTING_TITLE}")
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


main()
