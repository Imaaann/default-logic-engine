from default_logic_engine.parser.parser import (
    ParsingError,
    parse_default,
    parse_formula,
)

TESTING_TITLE = "Parsing Formulas or defaults"


def main():
    print(f"Currently Testing: {TESTING_TITLE}")

    while True:
        type = input("Default or Formula (f/d/x): ")
        if type not in ["f", "d", "x"]:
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
                case "d":
                    default = parse_default(text)
                    print(f"Default: {default.present()}")
        except ParsingError as err:
            print(str(err))
            continue

main()