"""
This is the public facing API of the Default Logic Engine
"""

import json
from dataclasses import dataclass

from sympy.logic.boolalg import Boolean

from default_logic_engine.engine.cleaning import clean_world
from default_logic_engine.engine.grounding import (
    GroundingError,
    build_domain,
    check_grounded_world,
    ground_default,
    ground_formula,
)
from default_logic_engine.engine.logic import (
    DefaultSymPY,
    Extension,
    compute_extension,
    default_to_sympy,
    entails,
    to_sympy,
)
from default_logic_engine.parser.ast_nodes import Default, Formula
from default_logic_engine.parser.parser import parse_default, parse_formula


@dataclass(frozen=True)
class DefaultTheoryQuery:
    evaluations: dict[int, bool]
    credulous: bool
    skeptical: bool

    def __str__(self) -> str:
        out = "\n".join(f"g{group}- {ev}" for group,ev in self.evaluations.items())
        return (
            f"Credulous: {self.credulous}\n"
            f"Skeptical: {self.skeptical}\n"
            f"{out}"
        )


class DefaultTheory:
    name: str
    version: str = "v1.0"
    formulasSource: list[Formula]
    defaultsSource: list[Default]

    formulas: list[Boolean]
    defaults: list[DefaultSymPY]

    domain: list[str]
    auto_detected: list[str]

    is_inconsistent_world: bool = False
    extensions: dict[tuple[str, ...], Extension]

    def __init__(
        self,
        formulas: list[Formula],
        defaults: list[Default],
        domain: list[str],
        name="DefaultTheory",
    ) -> None:
        self.formulasSource = formulas
        self.defaultsSource = defaults
        self.domain = domain
        self.name = name
        self.extensions = {}
        self._build()

    def _build(self):
        full_domain, auto_domain = build_domain(set(self.domain), self.formulasSource)
        self.domain = sorted(full_domain)
        self.auto_detected = sorted(auto_domain)

        grounded_formulas: list[Formula] = []
        grounded_defaults: list[Default] = []

        for f in self.formulasSource:
            grounded_formula = ground_formula(f, self.domain)
            grounded_formulas.extend(grounded_formula)

        for d in self.defaultsSource:
            grounded_default = ground_default(d, self.domain)
            grounded_defaults.extend(grounded_default)

        clean_formulas = clean_world(grounded_formulas)

        if not check_grounded_world(clean_formulas, grounded_defaults):
            raise GroundingError(
                f"{self.name} | Grounding Has failed whilst building theory"
            )

        self.formulas = [to_sympy(cf) for cf in clean_formulas]
        self.defaults = [
            default_to_sympy(d, i) for i, d in enumerate(grounded_defaults)
        ]

        self._create_extensions()
        

    def _create_extensions(self):
        self.is_inconsistent_world, self.extensions = compute_extension(
            self.formulas, self.defaults
        )

    def query(self, phi: list[Boolean]):
        seen_groups: set[int] = set()
        evaluations: dict[int, bool] = {}
        for ext in self.extensions.values():
            if ext.group_id is None:
                continue
            
            if ext.group_id in seen_groups:
                continue

            evaluation = all(entails(ext.extended_world, p) for p in phi)
            evaluations[ext.group_id] = evaluation
            seen_groups.add(ext.group_id)

        return DefaultTheoryQuery(
            evaluations,
            any(ev for ev in evaluations.values()),
            all(ev for ev in evaluations.values()),
        )

    def save_to_json(self, file_path: str | None = None):
        data: dict[str, list[str] | str] = {
            "name": self.name,
            "version": self.version,
            "formulas": [str(fs) for fs in self.formulasSource],
            "defaults": [str(ds) for ds in self.defaultsSource],
            "domain": self.domain,
        }

        if file_path is None:
            file_path = f"{self.name}_default_theory.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        return file_path

    def __str__(self) -> str:
        out = (
            f"Default Theory: {self.name} | Version: {self.version}\n"
            f"\nFormulas:\n\n{'\n'.join(f'> {f.present()}' for f in self.formulasSource)}\n"
            f"\nDefaults:\n\n{'\n'.join(f'> {d.present()}' for d in self.defaultsSource)}\n"
            f"\nDomain:\n\n{'\n'.join(f'> {const}' for const in self.domain)}"
            f"\n  Auto Detected:\n{'\n'.join(f'     > {const}' for const in self.auto_detected)}"
            f"\n\n\n---Extensions---\n\n\n"
            f"Is World Inconsistent? {self.is_inconsistent_world}"
            f"{'\n'.join(str(ext) for _, ext in self.extensions.items())}"
            f"\n\n\n---Internal Formulas---\n\n\n"
            f"{'\n'.join(f'- {f}' for f in self.formulas)}\n"
            f"{'\n'.join(f'- {f}' for f in self.defaults)}"
        )
        return out

    @staticmethod
    def load_from_json(file_path: str):
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        required_keys = {"formulas", "defaults", "domain", "name"}
        missing_keys = required_keys - data.keys()
        if missing_keys:
            raise ValueError(f"Missing Required Keys: {', '.join(missing_keys)}")

        formulas = [
            parse_formula(formula_source) for formula_source in data["formulas"]
        ]
        defaults = [
            parse_default(default_source) for default_source in data["defaults"]
        ]
        domain = data["domain"]
        name = data["name"]

        return DefaultTheory(formulas, defaults, domain, name)
