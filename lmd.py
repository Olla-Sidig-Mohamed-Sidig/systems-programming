from typing import List
from cfg import CFG_PRODUCTIONS, START_SYMBOL
from scanner import Token


class LMDError(Exception):
    """Raised when a left-most derivation cannot be constructed from the token stream."""
    pass


def matches_terminal(symbol: str, tok: Token) -> bool:
    """Check whether a grammar terminal symbol matches the given scanner token."""
    if symbol == "ε":
        return False
    if symbol in ("int", "float", "for", "if", "else"):
        return tok.type == "KEYWORD" and tok.lexeme == symbol
    if symbol == "ID":
        return tok.type == "ID"
    if symbol == "NUM":
        return tok.type in ("INT_LIT", "FLOAT_LIT")
    if symbol == "++":
        return tok.type == "INC"
    if symbol in ("<", ">", "<=", ">=", "==", "!="):
        return tok.type == "REL_OP" and tok.lexeme == symbol
    if symbol == "=":
        return tok.type == "ASSIGN"
    if symbol in ("+", "-", "*", "/", "%"):
        return tok.type == "ARITH_OP" and tok.lexeme == symbol
    if symbol == ";":
        return tok.type == "SEMI"
    if symbol == "(":
        return tok.type == "LPAREN"
    if symbol == ")":
        return tok.type == "RPAREN"
    if symbol == "{":
        return tok.type == "LBRACE"
    if symbol == "}":
        return tok.type == "RBRACE"
    return tok.lexeme == symbol


def select_lmd_production(non_term: str, tokens: List[Token], pos: int) -> List[str]:
    """Choose the CFG right-hand side for non_term using current (and next) lookahead tokens."""
    tok = tokens[pos]
    nxt = tokens[pos + 1] if pos + 1 < len(tokens) else Token("EOF", "EOF", tok.line, tok.column)

    if non_term == "Program":
        return ["StmtList"]

    if non_term == "StmtList":
        if (tok.type == "KEYWORD" and tok.lexeme in ("int", "float", "for", "if")) or tok.type == "ID":
            return ["Stmt", "StmtList"]
        return ["ε"]

    if non_term == "Stmt":
        if tok.type == "KEYWORD" and tok.lexeme in ("int", "float"):
            return ["DeclStmt"]
        if tok.type == "ID":
            return ["AssignStmt"]
        if tok.type == "KEYWORD" and tok.lexeme == "for":
            return ["ForStmt"]
        if tok.type == "KEYWORD" and tok.lexeme == "if":
            return ["IfStmt"]
        raise LMDError(f"LMD error at Line {tok.line}, Col {tok.column}: unexpected '{tok.lexeme}' for Stmt")

    if non_term == "DeclStmt":
        return ["Type", "ID", "InitOpt", ";"]

    if non_term == "Type":
        if tok.type == "KEYWORD" and tok.lexeme in ("int", "float"):
            return [tok.lexeme]
        raise LMDError(f"LMD error at Line {tok.line}, Col {tok.column}: expected type, got '{tok.lexeme}'")

    if non_term == "InitOpt":
        if tok.type == "ASSIGN":
            return ["=", "Expr"]
        return ["ε"]

    if non_term == "AssignStmt":
        return ["ID", "=", "Expr", ";"]

    if non_term == "ForStmt":
        return ["for", "(", "ForInit", ";", "RelExpr", ";", "ForUpdate", ")", "{", "StmtList", "}"]

    if non_term == "ForInit":
        if tok.type == "KEYWORD" and tok.lexeme in ("int", "float"):
            return ["Type", "ID", "=", "Expr"]
        if tok.type == "ID":
            return ["ID", "=", "Expr"]
        return ["ε"]

    if non_term == "ForUpdate":
        if tok.type == "ID":
            if nxt.type == "INC":
                return ["ID", "++"]
            return ["ID", "=", "Expr"]
        return ["ε"]

    if non_term == "IfStmt":
        return ["if", "(", "RelExpr", ")", "{", "StmtList", "}", "ElseOpt"]

    if non_term == "ElseOpt":
        if tok.type == "KEYWORD" and tok.lexeme == "else":
            return ["else", "{", "StmtList", "}"]
        return ["ε"]

    if non_term == "RelExpr":
        return ["Expr", "RelOp", "Expr"]

    if non_term == "RelOp":
        if tok.type == "REL_OP":
            return [tok.lexeme]
        raise LMDError(f"LMD error at Line {tok.line}, Col {tok.column}: expected relational op, got '{tok.lexeme}'")

    if non_term == "Expr":
        return ["Term", "ExprPrime"]

    if non_term == "ExprPrime":
        if tok.type == "ARITH_OP" and tok.lexeme in ("+", "-"):
            return [tok.lexeme, "Term", "ExprPrime"]
        return ["ε"]

    if non_term == "Term":
        return ["Factor", "TermPrime"]

    if non_term == "TermPrime":
        if tok.type == "ARITH_OP" and tok.lexeme in ("*", "/", "%"):
            return [tok.lexeme, "Factor", "TermPrime"]
        return ["ε"]

    if non_term == "Factor":
        if tok.type == "LPAREN":
            return ["(", "Expr", ")"]
        if tok.type == "ID":
            return ["ID"]
        if tok.type in ("INT_LIT", "FLOAT_LIT"):
            return ["NUM"]
        raise LMDError(f"LMD error at Line {tok.line}, Col {tok.column}: expected factor, got '{tok.lexeme}'")

    raise LMDError(f"Unknown non-terminal '{non_term}' in CFG_PRODUCTIONS: {list(CFG_PRODUCTIONS)}")


def generate_lmd(tokens: List[Token]) -> List[str]:
    """Generates Left-Most Derivation steps directly from tokens and CFG productions,
    retaining matched prefix terminals and adding a concrete lexeme step after ID/NUM.
    """
    matched_prefix: List[str] = [] 
    frontier: List[str] = [START_SYMBOL]  
    steps: List[str] = [START_SYMBOL]  
    pos = 0 

    while True:
        while (
            pos < len(tokens)
            and tokens[pos].type != "EOF"
            and frontier
            and frontier[0] not in CFG_PRODUCTIONS
        ):
            tok = tokens[pos]
            sym = frontier[0]
            if matches_terminal(sym, tok):
                matched_prefix.append(sym)
                pos += 1
                frontier.pop(0)

                if sym in ("ID", "NUM"):
                    lex_prefix = matched_prefix[:-1] + [tok.lexeme]
                    lex_sentential = lex_prefix + frontier
                    steps.append(" ".join(lex_sentential) if lex_sentential else "ε")
                    matched_prefix = lex_prefix
            else:
                break

        nt_idx = next((i for i, s in enumerate(frontier) if s in CFG_PRODUCTIONS), None)
        if nt_idx is None:
            break

        non_term = frontier[nt_idx]
        prod = select_lmd_production(non_term, tokens, pos)
        expansion = [] if prod == ["ε"] else list(prod)

        frontier = frontier[:nt_idx] + expansion + frontier[nt_idx + 1 :]
        full_sentential = matched_prefix + frontier
        steps.append(" ".join(full_sentential) if full_sentential else "ε")

    return steps