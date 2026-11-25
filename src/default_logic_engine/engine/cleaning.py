

from collections.abc import Iterable

from default_logic_engine.parser.ast_nodes import And, Formula, Truthy


def clean_duplicated(formulas: Iterable[Formula]):
   unique = list(dict.fromkeys(formulas))
   return unique

def split_conjunction(formulas: Iterable[Formula]):
    modified = False
    new_formulas: list[Formula] = []
    for f in formulas:
        if isinstance(f, And):
            new_formulas.extend((f.left, f.right))
            modified = True
        else:
            new_formulas.append(f)

    if modified:
        new_formulas = split_conjunction(new_formulas)

    return new_formulas

def clean_world(formulas: Iterable[Formula]):
    disjointed = split_conjunction(formulas)
    cleaned: list[Formula] = list(filter(lambda f: not isinstance(f, Truthy),disjointed))
    final = clean_duplicated(cleaned)
    return final
    