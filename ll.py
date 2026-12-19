from dataclasses import dataclass
from typing import List
from cfg import CFG_PRODUCTIONS, START_SYMBOL
from scanner import Token


class LLError(Exception):
    """Raised when an LL parser trace cannot be successfully constructed for the input tokens."""
    pass


@dataclass
class LLTraceRow:
    """Represents a single row in the LL parser trace table."""
    stack: str         
    input_string: str  
    action: str        


def _matches_terminal(symbol: str, tok: Token) -> bool:
    """Check whether a grammar terminal symbol matches the current scanner token."""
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


def _starts_stmt(tok: Token) -> bool:
    """Return True if tok can begin a statement (declaration, loop, if, or assignment)."""
    return (tok.type == "KEYWORD" and tok.lexeme in ("int", "float", "for", "if")) or tok.type == "ID"


def _predict_prod(non_term: str, tok: Token, nxt: Token) -> List[str] | None:
    """Predict a CFG right-hand side for non_term using 1-token (and occasionally 2-token) lookahead."""
    if non_term == "Program":
        return ["StmtList"]
    if non_term == "StmtList":
        return ["Stmt", "StmtList"] if _starts_stmt(tok) else ["ε"]
    if non_term == "Stmt":
        if tok.type == "KEYWORD" and tok.lexeme in ("int", "float"):
            return ["DeclStmt"]
        if tok.type == "ID":
            return ["AssignStmt"]
        if tok.type == "KEYWORD" and tok.lexeme == "for":
            return ["ForStmt"]
        if tok.type == "KEYWORD" and tok.lexeme == "if":
            return ["IfStmt"]
        return None
    if non_term == "DeclStmt":
        return ["Type", "ID", "InitOpt", ";"]
    if non_term == "Type":
        return [tok.lexeme] if (tok.type == "KEYWORD" and tok.lexeme in ("int", "float")) else None
    if non_term == "InitOpt":
        return ["=", "Expr"] if tok.type == "ASSIGN" else ["ε"]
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
            return ["ID", "++"] if nxt.type == "INC" else ["ID", "=", "Expr"]
        return ["ε"]
    if non_term == "IfStmt":
        return ["if", "(", "RelExpr", ")", "{", "StmtList", "}", "ElseOpt"]
    if non_term == "ElseOpt":
        return ["else", "{", "StmtList", "}"] if (tok.type == "KEYWORD" and tok.lexeme == "else") else ["ε"]
    if non_term == "RelExpr":
        return ["Expr", "RelOp", "Expr"]
    if non_term == "RelOp":
        return [tok.lexeme] if tok.type == "REL_OP" else None
    if non_term == "Expr":
        return ["Term", "ExprPrime"]
    if non_term == "ExprPrime":
        return [tok.lexeme, "Term", "ExprPrime"] if (tok.type == "ARITH_OP" and tok.lexeme in ("+", "-")) else ["ε"]
    if non_term == "Term":
        return ["Factor", "TermPrime"]
    if non_term == "TermPrime":
        return [tok.lexeme, "Factor", "TermPrime"] if (tok.type == "ARITH_OP" and tok.lexeme in ("*", "/", "%")) else ["ε"]
    if non_term == "Factor":
        if tok.type == "LPAREN":
            return ["(", "Expr", ")"]
        if tok.type == "ID":
            return ["ID"]
        if tok.type in ("INT_LIT", "FLOAT_LIT"):
            return ["NUM"]
        return None
    return None


def _candidate_ll_productions(non_term: str, tok: Token, nxt: Token) -> List[List[str]]:
    """Order productions for non_term so the best lookahead guess is tried first with fallbacks kept."""
    all_prods = CFG_PRODUCTIONS[non_term]
    predicted = _predict_prod(non_term, tok, nxt)

    if predicted in all_prods:
        return [predicted] + [p for p in all_prods if p != predicted]
    if ["ε"] in all_prods:
        return [["ε"]] + [p for p in all_prods if p != ["ε"]]
    return list(all_prods)


def _format_input_remaining(tokens: List[Token], pos: int) -> str:
    """Format unconsumed tokens starting at pos into a space-separated string ('@' for EOF)."""
    parts: List[str] = []
    for t in tokens[pos:]:
        if t.type == "EOF":
            parts.append("@")
        else:
            parts.append(t.lexeme)
    return " ".join(parts) if parts else "@"


def _format_stack(stack: List[str]) -> str:
    """Format the parser stack with index 0 (top) on the left and '$' (bottom) on the right."""
    return " ".join(stack)


def _trace_ll_rec(
    stack: List[str],
    tokens: List[Token],
    pos: int,
    rows: List[LLTraceRow],
    budget: List[int],
    depth: int = 0,
) -> bool:
    """Recursively build a valid LL trace with backtracking and step/depth guardrails."""
    if depth > 350 or budget[0] <= 0:
        return False
    budget[0] -= 1

    inp_str = _format_input_remaining(tokens, pos)
    cur_tok = tokens[pos] if pos < len(tokens) else Token("EOF", "", 0)
    nxt_tok = tokens[pos + 1] if pos + 1 < len(tokens) else cur_tok

    if not stack:
        return False

    top = stack[0]

    if top == "$" and cur_tok.type == "EOF":
        rows.append(LLTraceRow(_format_stack(stack), inp_str, "Accept"))
        return True

    if top == "$":
        return False

    if top in CFG_PRODUCTIONS:
        if cur_tok.type == "EOF":
            candidates = [["ε"]] if ["ε"] in CFG_PRODUCTIONS[top] else []
        else:
            candidates = _candidate_ll_productions(top, cur_tok, nxt_tok)

        for prod in candidates:
            rhs_label = " ".join(prod)
            rows.append(LLTraceRow(_format_stack(stack), inp_str, f"predict : {top} -> {rhs_label}"))

            expansion = [] if prod == ["ε"] else list(prod)
            next_stack = expansion + stack[1:]
            prev_len = len(rows)

            if _trace_ll_rec(next_stack, tokens, pos, rows, budget, depth + 1):
                return True

            del rows[prev_len:]
        return False

    if cur_tok.type != "EOF" and _matches_terminal(top, cur_tok):
        if top in ("ID", "NUM"):
            rows.append(
                LLTraceRow(
                    _format_stack(stack),
                    inp_str,
                    f"predict : {top} -> {cur_tok.lexeme}",
                )
            )
            match_stack_str = _format_stack([cur_tok.lexeme] + stack[1:])
            match_label = f"{top} ({cur_tok.lexeme})"
        else:
            match_stack_str = _format_stack(stack)
            match_label = top

        rows.append(LLTraceRow(match_stack_str, inp_str, f"Match : {match_label}"))
        return _trace_ll_rec(stack[1:], tokens, pos + 1, rows, budget, depth + 1)

    return False


def trace_ll(tokens: List[Token]) -> List[LLTraceRow]:
    """Generate a stack / remaining-input / parser-action trace from a token stream."""
    rows: List[LLTraceRow] = []
    budget = [3000]
    ok = _trace_ll_rec([START_SYMBOL, "$"], tokens, 0, rows, budget)
    if not ok:
        raise LLError("Unable to construct an LL parser trace from token stream.")
    return rows