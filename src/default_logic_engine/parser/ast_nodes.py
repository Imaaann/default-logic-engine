from dataclasses import dataclass


@dataclass(frozen=True)
class Constant:
    name: str

    def present(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.present()


@dataclass(frozen=True)
class Variable:
    name: str
    #We tried to make this seperate buuuut the code decided otherwise
    def present(self) -> str:
        return "$" + self.name

    def __str__(self) -> str:
        return "$" + self.name


Term = Constant | Variable


@dataclass(frozen=True)
class Truthy:
    def present(self) -> str:
        return "true"

    def __str__(self) -> str:
        return self.present()


@dataclass(frozen=True)
class Falsy:
    def present(self) -> str:
        return "false"

    def __str__(self) -> str:
        return self.present()


@dataclass(frozen=True)
class Proposition:
    name: str

    def present(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.present()


@dataclass(frozen=True)
class Predicate:
    name: str
    arguments: tuple[Term, ...] = ()

    def present(self) -> str:
        if not self.arguments:
            return self.name

        return f"{self.name}({','.join(arg.present() for arg in self.arguments)})"

    def __str__(self) -> str:
        if not self.arguments:
           return self.name 

        return f"{self.name}({','.join(str(arg) for arg in self.arguments)})"


type Formula = (
    Truthy
    | Falsy
    | Proposition
    | Predicate
    | Not
    | And
    | Or
    | Implies
    | Equivalent
    | ForAll
    | Exists
)


@dataclass(frozen=True)
class Not:
    operand: Formula

    def present(self) -> str:
        return "¬" + self.operand.present()

    def __str__(self) -> str:
        return f"~{self.operand}"


@dataclass(frozen=True)
class And:
    left: Formula
    right: Formula

    def present(self) -> str:
        return f"{self.left.present()} ∧ {self.right.present()}"

    def __str__(self) -> str:
        return f"({self.left}&{self.right})"


@dataclass(frozen=True)
class Or:
    left: Formula
    right: Formula

    def present(self) -> str:
        return f"{self.left.present()} ∨ {self.right.present()}"

    def __str__(self) -> str:
        return f"({self.left}|{self.right})"


@dataclass(frozen=True)
class Implies:
    left: Formula
    right: Formula

    def present(self) -> str:
        return f"{self.left.present()} → {self.right.present()}"

    def __str__(self) -> str:
        return f"({self.left} -> {self.right})"


@dataclass(frozen=True)
class Equivalent:
    left: Formula
    right: Formula

    def present(self) -> str:
        return f"{self.left.present()} ↔ {self.right.present()}"

    def __str__(self) -> str:
        return f"({self.left} <-> {self.right})"


@dataclass(frozen=True)
class ForAll:
    variable: str
    body: Formula

    def present(self) -> str:
        return f"∀{self.variable} {self.body.present()}"

    def __str__(self) -> str:
        return f"^${self.variable} ({self.body})"


@dataclass(frozen=True)
class Exists:
    variable: str
    body: Formula

    def present(self) -> str:
        return f"∃{self.variable} {self.body.present()}"

    def __str__(self) -> str:
        return f"#${self.variable} ({self.body})"


@dataclass(frozen=True)
class Default:
    prerequisite: Formula
    justifications: tuple[Formula, ...]
    consequence: Formula

    def present(self) -> str:
        prerequisite_string = (
            "" if isinstance(self.prerequisite, Truthy) else self.prerequisite.present()
        )
        return f"{prerequisite_string} : {','.join(justification.present() for justification in self.justifications)} / {self.consequence.present()}".strip()

    def __str__(self) -> str:
        prerequisite_string = (
            "" if isinstance(self.prerequisite, Truthy) else str(self.prerequisite)
        )
        return f"{prerequisite_string} : {','.join(str(justification) for justification in self.justifications)} / {self.consequence}"
