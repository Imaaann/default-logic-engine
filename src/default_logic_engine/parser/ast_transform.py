from lark import Token, Transformer, v_args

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
    Term,
    Truthy,
    Variable,
)


@v_args(inline=True)
class DefaultToAST(Transformer):
    def const(self, name: Token):
        return Constant(str(name))

    def var(self, name: Token):
        return Variable(str(name[1:]))

    def true(self, name: Token):
        return Truthy()

    def false(self, name: Token):
        return Falsy()

    def prop(self, name: Token):
        return Proposition(str(name))

    def pred(self, name: Token, *args: Term):
        return Predicate(str(name), tuple(args))

    def not_op(self, f: Formula):
        return Not(f)

    def and_op(self, left: Formula, right: Formula):
        return And(left, right)

    def or_op(self, left: Formula, right: Formula):
        return Or(left, right)

    def impl_op(self, left: Formula, right: Formula):
        return Implies(left, right)

    def iff_op(self, left: Formula, right: Formula):
        return Equivalent(left, right)

    def forall(self, var: Token, body: Formula):
        return ForAll(str(var)[1:], body)

    def exists(self, var: Token, body: Formula):
        return Exists(str(var)[1:], body)

    def justs(self, *formulas: Formula):
        return tuple(formulas)

    def default(
        self,
        prerequisite: Formula | None,
        justs: tuple[Formula, ...] | None,
        consequence: Formula,
    ):
        return Default(
            prerequisite if prerequisite is not None else Truthy(),
            justs if justs is not None else (),
            consequence,
        )
