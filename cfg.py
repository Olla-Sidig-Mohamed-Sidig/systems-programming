from typing import Dict, List

START_SYMBOL: str = "Program"

NON_TERMINALS: List[str] = [
    "Program",
    "StmtList",
    "Stmt",
    "DeclStmt",
    "Type",
    "InitOpt",
    "AssignStmt",
    "ForStmt",
    "ForInit",
    "ForUpdate",
    "IfStmt",
    "ElseOpt",
    "RelExpr",
    "RelOp",
    "Expr",
    "ExprPrime",
    "Term",
    "TermPrime",
    "Factor",
]

TERMINALS: List[str] = [
    "int",
    "float",
    "for",
    "if",
    "else",
    "ID",
    "NUM",
    "=",
    "++",
    "<",
    ">",
    "<=",
    ">=",
    "==",
    "!=",
    "+",
    "-",
    "*",
    "/",
    "%",
    ";",
    "(",
    ")",
    "{",
    "}",
    "ε",
]

CFG_PRODUCTIONS: Dict[str, List[List[str]]] = {
    "Program": [["StmtList"]],
    "StmtList": [["Stmt", "StmtList"], ["ε"]],
    "Stmt": [["DeclStmt"], ["AssignStmt"], ["ForStmt"], ["IfStmt"]],
    "DeclStmt": [["Type", "ID", "InitOpt", ";"]],
    "Type": [["int"], ["float"]],
    "InitOpt": [["=", "Expr"], ["ε"]],
    "AssignStmt": [["ID", "=", "Expr", ";"]],
    "ForStmt": [["for", "(", "ForInit", ";", "RelExpr", ";", "ForUpdate", ")", "{", "StmtList", "}"]],
    "ForInit": [["Type", "ID", "=", "Expr"], ["ID", "=", "Expr"], ["ε"]],
    "ForUpdate": [["ID", "++"], ["ID", "=", "Expr"], ["ε"]],
    "IfStmt": [["if", "(", "RelExpr", ")", "{", "StmtList", "}", "ElseOpt"]],
    "ElseOpt": [["else", "{", "StmtList", "}"], ["ε"]],
    "RelExpr": [["Expr", "RelOp", "Expr"]],
    "RelOp": [["<"], [">"], ["<="], [">="], ["=="], ["!="]],
    "Expr": [["Term", "ExprPrime"]],
    "ExprPrime": [["+", "Term", "ExprPrime"], ["-", "Term", "ExprPrime"], ["ε"]],
    "Term": [["Factor", "TermPrime"]],
    "TermPrime": [["*", "Factor", "TermPrime"], ["/", "Factor", "TermPrime"], ["%", "Factor", "TermPrime"], ["ε"]],
    "Factor": [["(", "Expr", ")"], ["ID"], ["NUM"]],
}

def format_cfg() -> str:
    lines = [f"Start Symbol: {START_SYMBOL}", ""]
    for lhs, rhs_list in CFG_PRODUCTIONS.items():
        rhs_formatted = " | ".join(" ".join(prod) for prod in rhs_list)
        lines.append(f"{lhs:<12} -> {rhs_formatted}")
    return "\n".join(lines)