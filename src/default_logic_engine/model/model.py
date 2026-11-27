from pathlib import Path

from sympy.logic.boolalg import Boolean

from default_logic_engine.engine.core import DefaultTheory
from default_logic_engine.engine.grounding import ground_formula
from default_logic_engine.engine.logic import (
    application_names,
    default_from_sympy,
    from_sympy,
    to_sympy,
)
from default_logic_engine.parser.ast_nodes import Default, Formula
from default_logic_engine.parser.parser import parse_default, parse_formula

TESTING_DIR = "logic_examples"

class ExtensionNotFoundError(ValueError):
    """Error thrown when searching for invalid Extension"""


class DefaultEngine:
    formulas: list[Formula]
    defaults: list[Default]
    domain: list[str]
    theory: DefaultTheory | None

    def __init__(self) -> None:
        self.formulas = []
        self.defaults = []
        self.domain = []
        self.theory = None

    def add_formula(self, source: str):
        formula = parse_formula(source)
        self.formulas.append(formula)

    def add_default(self, source: str):
        default = parse_default(source)
        self.defaults.append(default)

    def add_constant(self, constant: str):
        self.domain.append(constant)

    def build_theory(self):
        self.theory = DefaultTheory(self.formulas, self.defaults, self.domain)

    def find_extension(self, applied: list[str]):
        if self.theory is None:
            raise ValueError("Attempting to find extensions without building theory")

        extension = self.theory.extensions[tuple(applied)]

        if extension is None:
            raise ExtensionNotFoundError(f"Extension {applied} has not been found")

        return extension

    def _get_extension_groups(self):
        if self.theory is None:
            raise ValueError("Attempting to get grouped extensions without building theory")
        
        groups: dict[int, tuple[list[Boolean], list[tuple[str, ...]]]] = {}

        for ext in self.theory.extensions.values():
            group_id = ext.group_id

            if group_id in groups:
                groups[group_id][1].append(application_names(ext.applied)) 
            elif not group_id is None:
                groups[group_id] = (list(ext.extended_world), [application_names(ext.applied)])

        return groups

    def _prettify_group(self, num: int, element: tuple[list[Boolean], list[tuple[str, ...]]]):
        name = f"group({num})"
        value = ([from_sympy(f).present() for f in element[0]], ["->".join(applied) for applied in element[1]])
        return name, value
    
    def get_pretty_groups(self):
        groups = self._get_extension_groups()
        out: dict[str, tuple[list[str], list[str]]] = {}


        for num, element in groups.items():
            name, value = self._prettify_group(num, element)
            out[name] = value
            
        return out


    def get_group(self, num: int):
        if self.theory is None:
            raise ValueError("Attempting to get group without building theory")

        groups = self._get_extension_groups()
        group = groups[num]

        if group is None:
            raise ValueError("Group Not Found")

        return self._prettify_group(num, group)


    def save_to_file(self, file_path: str):
        if self.theory is None:
            raise ValueError("Attempting to save non existent Theory")

        self.theory.save_to_json(file_path)

    def set_theory_name(self, new_name: str):
        if self.theory is None:
            raise ValueError("Attempting to change name of non existent Theory")

        self.theory.name = new_name

    def load_theory_from_file(self, file_path: str):
        self.theory = DefaultTheory.load_from_json(file_path)
        self.formulas = self.theory.formulasSource 
        self.defaults = self.theory.defaultsSource
        self.domain = self.theory.domain

    def load_example_theory(self, number: int):
        paths = sorted(Path(TESTING_DIR).iterdir())

        example_path = paths[number]

        if example_path is None:
            raise ValueError("Attempting to access unknown example")

        self.load_theory_from_file(str(example_path))
        
        
    def get_full_theory_data(self):
        if self.theory is None:
            raise ValueError("Attempting to access internals of non existent theory")
        
        all_formulas = [from_sympy(f) for f in self.theory.formulas] 
        all_defaults = [default_from_sympy(d) for d in self.theory.defaults] 

        return all_formulas, all_defaults

    def query_theory(self, phi_source: str):
        if self.theory is None:
            raise ValueError("Querying over non existent theory")
        
        phi = parse_formula(phi_source)
        phi_instances = ground_formula(phi, self.theory.domain)
        phi_instances = [to_sympy(phi) for phi in phi_instances]
        result = self.theory.query(phi_instances)

        return result
    
    
                
