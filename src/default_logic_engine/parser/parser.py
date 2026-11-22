from lark import Lark, UnexpectedInput

from default_logic_engine.parser.ast_nodes import Default, Formula
from default_logic_engine.parser.ast_transform import DefaultToAST

parser = Lark.open(
    "grammar.lark",
    rel_to=__file__,
    parser="lalr",
    start=["formula", "default"],
    propagate_positions=True,
)

ast_transformer = DefaultToAST()

def parse_error(err: UnexpectedInput, text: str) -> str:
    line, column = err.line, err.column
    where = f"({line}:{column})" if line and column else ""
    return f"Syntax Error at {where}:\n{err.get_context(text)}"

class ParsingError(ValueError):
    "Wrapper Value Error for Parsing Errors!"
    
def parse_formula(text: str) -> Formula:
    try:
        ast = parser.parse(text, start="formula")
    except UnexpectedInput as err: 
        raise ParsingError(parse_error(err, text)) from err
    
    return ast_transformer.transform(ast) 

def parse_default(text: str) -> Default:
    try:
        ast = parser.parse(text, start="default")
    except UnexpectedInput as err: 
        raise ParsingError(parse_error(err, text)) from err
    
    return ast_transformer.transform(ast) 
