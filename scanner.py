import re
from dataclasses import dataclass
from typing import List


@dataclass
class Token:
    """Represents a single lexical token produced by the scanner."""
    type: str      
    lexeme: str    
    line: int     
    column: int    


class LexicalError(Exception):
    """Raised when the scanner encounters an unrecognized or invalid character."""
    pass


TOKEN_SPEC = [
    ('KEYWORD',   r'\b(?:int|float|for|if|else)\b'),
    ('ID',        r'\b[a-zA-Z_][a-zA-Z0-9_]*\b'),
    ('FLOAT_LIT', r'\b\d+\.\d+\b'),
    ('INT_LIT',   r'\b\d+\b'),
    ('INC',       r'\+\+'),
    ('REL_OP',    r'(?:<=|>=|==|!=|<|>)'),
    ('ASSIGN',    r'='),
    ('ARITH_OP',  r'[+\-*/%]'),
    ('SEMI',      r';'),
    ('LPAREN',    r'\('),
    ('RPAREN',    r'\)'),
    ('LBRACE',    r'\{'),
    ('RBRACE',    r'\}'),
    ('NEWLINE',   r'\n'),
    ('SKIP',      r'[ \t\r]+'),
    ('MISMATCH',  r'.'),  
]


MASTER_REGEX = re.compile('|'.join(f'(?P<{name}>{pattern})' for name, pattern in TOKEN_SPEC))


def tokenize(source_code: str) -> List[Token]:
    """Scan source_code and return a list of Token objects ending with an EOF token."""
    tokens: List[Token] = []
    line_num = 1     
    line_start = 0  

    for match in MASTER_REGEX.finditer(source_code):
        kind = match.lastgroup
        value = match.group()
        col = match.start() - line_start + 1

        if kind == 'NEWLINE':
            line_num += 1
            line_start = match.end()
        elif kind == 'SKIP':
            continue
        elif kind == 'MISMATCH':
            raise LexicalError(f"Lexical Error at Line {line_num}, Col {col}: Invalid character '{value}'")
        else:
            tokens.append(Token(kind, value, line_num, col))


    tokens.append(Token('EOF', 'EOF', line_num, 1))
    return tokens