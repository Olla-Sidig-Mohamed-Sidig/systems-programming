from dataclasses import dataclass, field
# shortcut instead of writing alot of methods 
from typing import List, Optional, Union
# its a type hint it explains to us what type this var or function expects 
# list --> list of values , optional --> the value can be none , union --> can have multiple types 
from cfg import CFG_PRODUCTIONS, START_SYMBOL
from scanner import Token

# =========================
# CONCRETE PARSE TREE (CPT)
# =========================
# Custom exception used whenever the input does not follow the grammar.
class SyntaxErrorCompiler(Exception):
    pass # used whenever it finds something that doesnt follow the grammer 

# Represents one node in the Concrete Parse Tree (CPT).
@dataclass
# Represents one node in the Concrete Parse Tree (CPT).
class ParseTreeNode: # the structure that will actually display the tree
    symbol: str # names or values of the node 
    is_terminal: bool = False # indecates if its terminal of not 
    children: List['ParseTreeNode'] = field(default_factory=list)
    # stores the child nodes of that node 
    # Add a child node to the current node and return self so multiple children can be chained.
    def add(self, child: 'ParseTreeNode') -> 'ParseTreeNode': # adds a child noode to the current node 
        self.children.append(child) 
        return self # self allows us to add multiple childern to 1 node 

    # Convert the parse tree into a readable tree structure using branches and indentation.
    def format_tree(self, prefix: str = "", is_last: bool = True, is_root: bool = True) -> str:
        if is_root: # generates or actual tree like its structure 
            lines = [self.symbol]
        else:
            connector = "└── " if is_last else "├── "
            lines = [f"{prefix}{connector}{self.symbol}"]
            prefix += "    " if is_last else "│   "

        for i, child in enumerate(self.children):
            lines.append(
                child.format_tree(
                    prefix,
                    i == len(self.children) - 1,
                    is_root=False
                )
            )

        return "\n".join(lines)

# =========================
# ABSTRACT SYNTAX TREE (AST)
# =========================
# unlike in cpt the ast only concentrates of the meaningful parts of the program 
# AST node used to store a numeric literal and its data type.
@dataclass
# AST node used to store a numeric literal and its data type.
class NumNode: # reprsents numerical values 
    value: str
    lit_type: str
    line: int


@dataclass # represents variable identifier 
# AST node used to represent a variable identifier.
class IdNode:
    name: str
    line: int
    col: int


@dataclass # reprsents binary operations ( operations that has 2 operands ) 
# AST node used to represent a binary operation with a left operand, operator, and right operand.
class BinOpNode:
    op: str
    left: 'ExprNode'
    right: 'ExprNode'
    line: int

# an expression can be identified by these 3 nodes onlyyy
# An expression in the AST can be a number, identifier, or binary operation.
ExprNode = Union[NumNode, IdNode, BinOpNode]



@dataclass
# AST node representing a variable declaration, with an optional initial expression.
class DeclNode: # declares a new var 
    var_type: str
    name: str
    init_expr: Optional[ExprNode]
    line: int
    col: int


@dataclass
# AST node representing assignment of an expression to an existing variable.
class AssignNode: # assigns a value to an exsiting variable
    name: str
    expr: ExprNode
    line: int
    col: int


@dataclass
# AST node representing the increment operation, such as x++.
class IncNode: # x++
    name: str
    line: int
    col: int


@dataclass
# AST node representing a relational comparison between two expressions.
class RelExprNode: # RE stmt ( comparsion stmt ( x < 10))
    op: str
    left: ExprNode
    right: ExprNode
    line: int


@dataclass
# AST node representing a for loop, including initialization, condition, update, and body.
class ForNode: # for loops statments 
    init: Optional[Union[DeclNode, AssignNode]]
    cond: RelExprNode
    update: Optional[Union[IncNode, AssignNode]]
    body: List['StmtNode']
    line: int


@dataclass
# AST node representing an if statement and its optional else body.
class IfNode: # if/else statments 
    cond: RelExprNode
    then_body: List['StmtNode']
    else_body: List['StmtNode']
    line: int

# a statement can only be identifies by these nodes 
# A statement in the AST can be a declaration, assignment, for loop, or if statement.
StmtNode = Union[DeclNode, AssignNode, ForNode, IfNode]

# =========================
# PARSER
# =========================

# Parser reads scanner tokens, checks them against the grammar, and builds both the CPT and AST.
class Parser: # it reads the tokens and checks them against the grammer and implemnets the actual CPT 
    # Store the tokens and grammar information, and initialize the current token position.
    def __init__(self, tokens: List[Token]): # this runs everytime and object is created 
        self.tokens = tokens
        self.pos = 0 # lets the parser start reading the tokens from the left to right
        self.productions = CFG_PRODUCTIONS
        self.start_symbol = START_SYMBOL
        self.parse_tree: Optional[ParseTreeNode] = None

    @property # allows us to use the methods like an attribute 
    # Return the token currently being examined without consuming it.
    def current(self) -> Token: # returns the token currently being examed 
        return self.tokens[self.pos]


    def match( # IMPORTANT : checks if the currently examed token matches the grammer of nor 
        self,
        expected_type: str,
        expected_lexeme: Optional[str] = None
    ) -> tuple[Token, ParseTreeNode]:

        tok = self.current

        if tok.type == expected_type and (
            expected_lexeme is None or tok.lexeme == expected_lexeme
        ):
            self.pos += 1
            leaf = ParseTreeNode(tok.lexeme, is_terminal=True)
            return tok, leaf

        expected = expected_lexeme if expected_lexeme else expected_type

        raise SyntaxErrorCompiler(
            f"Syntax Error at Line {tok.line}, Col {tok.column}: "
            f"Expected '{expected}', found '{tok.lexeme}' ({tok.type})"
        )

    # Main entry point: parse the program, check EOF, save the CPT, and return the AST.
    def parse(self) -> List[StmtNode]: # the main method that starts the parse process
        ast, tree = self.program()

        if self.current.type != 'EOF': # checks if it reached the end of the program or not so it wont read unexpected or extra inputs 
            raise SyntaxErrorCompiler(
                f"Syntax Error at Line {self.current.line}: "
                f"Unexpected trailing token '{self.current.lexeme}'"
            )

        self.parse_tree = tree
        return ast

   # program -> StmtList. Create the root node using the grammar start symbol.
    def program(self) -> tuple[List[StmtNode], ParseTreeNode]: # represents the entire program 
        node = ParseTreeNode(self.start_symbol)

        stmts, child_tree = self.stmt_list()
        node.add(child_tree)

        return stmts, node

   # handles multiple stmt and checks if the stmt start with avalid synatx or not 
    def stmt_list(self) -> tuple[List[StmtNode], ParseTreeNode]: 
        node = ParseTreeNode("StmtList")

        if (
            self.current.lexeme in ('int', 'float', 'for', 'if')
            or self.current.type == 'ID'
        ):
            first, first_tree = self.stmt() # if yes it parses the first statment
            rest, rest_tree = self.stmt_list() # then calls its self again to implemnets the rest of the nodes 

            node.add(first_tree).add(rest_tree) # combines all the ASTs generated 

            return [first] + rest, node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True)) # if their is no more stmt left return ε
            return [], node

    # Select the correct statement rule based on the current token.
    def stmt(self) -> tuple[StmtNode, ParseTreeNode]: # identifies which type of stmt the parse is currntly reading 
        node = ParseTreeNode("Stmt")

        if self.current.lexeme in ('int', 'float'):
            ast_node, child_tree = self.decl_stmt()
# An identifier at the start of a statement means it is an assignment.
        elif self.current.type == 'ID':
            ast_node, child_tree = self.assign_stmt()

        elif self.current.lexeme == 'for':
            ast_node, child_tree = self.for_stmt()

        elif self.current.lexeme == 'if':
            ast_node, child_tree = self.if_stmt()

        else:
            raise SyntaxErrorCompiler(
                f"Syntax Error at Line {self.current.line}, "
                f"Col {self.current.column}: "
                f"Unexpected token '{self.current.lexeme}'"
            )

        node.add(child_tree)
        return ast_node, node

    # Parse a variable declaration, including its type, identifier, optional value, and semicolon.
    def decl_stmt(self) -> tuple[DeclNode, ParseTreeNode]: # parses var decl
        node = ParseTreeNode("DeclStmt")

        var_type, type_tree = self.type_rule() # checks datatype 
        id_tok, id_leaf = self.match('ID') # checks that the next token is an identifer
        init_expr, init_tree = self.init_opt() # checks if the var has an initial value 
        _, semi_leaf = self.match('SEMI', ';') # checks if the stmt ends with : or ;

        node.add(type_tree).add(id_leaf).add(init_tree).add(semi_leaf)

        return DeclNode( # creates an AST decl node and returns it withe parse tree node 
            var_type,
            id_tok.lexeme,
            init_expr,
            id_tok.line,
            id_tok.column
        ), node

     # reponsible for recognizing the the decl var data types ( int and float)
    def type_rule(self) -> tuple[str, ParseTreeNode]: # checks var datatype 
        node = ParseTreeNode("Type")
        tok = self.current

        if tok.lexeme in ('int', 'float'):
            self.pos += 1
            node.add(ParseTreeNode(tok.lexeme, is_terminal=True))
            return tok.lexeme, node

        raise SyntaxErrorCompiler(
            f"Syntax Error at Line {tok.line}: Expected type 'int' or 'float'"
        )

     # checks wether the decl var has an assigned value or not if yes it parses it if not it adds an epsilon to that var as its value  
    def init_opt(self) -> tuple[Optional[ExprNode], ParseTreeNode]:
        node = ParseTreeNode("InitOpt")

        if self.current.type == 'ASSIGN':
            _, eq_leaf = self.match('ASSIGN', '=')
            expr_ast, expr_tree = self.expr()

            node.add(eq_leaf).add(expr_tree)
            return expr_ast, node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True))
            return None, node

    # Parse an assignment statement: identifier = expression ;
    def assign_stmt(self) -> tuple[AssignNode, ParseTreeNode]:
        node = ParseTreeNode("AssignStmt")

        id_tok, id_leaf = self.match('ID')
        _, eq_leaf = self.match('ASSIGN', '=')
        expr_ast, expr_tree = self.expr()
        _, semi_leaf = self.match('SEMI', ';')

        node.add(id_leaf).add(eq_leaf).add(expr_tree).add(semi_leaf)

        return AssignNode(
            id_tok.lexeme,
            expr_ast,
            id_tok.line,
            id_tok.column
        ), node

    # Parse the complete for-loop structure, including its header and statement body.
    def for_stmt(self) -> tuple[ForNode, ParseTreeNode]:
        node = ParseTreeNode("ForStmt")

        for_tok, for_leaf = self.match('KEYWORD', 'for')
        _, lp_leaf = self.match('LPAREN', '(')
        init_ast, init_tree = self.for_init()
        _, semi1_leaf = self.match('SEMI', ';')
        cond_ast, cond_tree = self.rel_expr()
        _, semi2_leaf = self.match('SEMI', ';')
        upd_ast, upd_tree = self.for_update()
        _, rp_leaf = self.match('RPAREN', ')')
        _, lb_leaf = self.match('LBRACE', '{')
        body_ast, body_tree = self.stmt_list()
        _, rb_leaf = self.match('RBRACE', '}')

        (  # Add everything together to actually implement the cpt fot the for stmt
            node.add(for_leaf)
            .add(lp_leaf)
            .add(init_tree)
            .add(semi1_leaf)
            .add(cond_tree)
            .add(semi2_leaf)
            .add(upd_tree)
            .add(rp_leaf)
            .add(lb_leaf)
            .add(body_tree)
            .add(rb_leaf)
        )

        return ForNode(
            init_ast,
            cond_ast,
            upd_ast,
            body_ast,
            for_tok.line
        ), node

   # Parse the optional for-loop initialization if its (declaration or assignment or empty).
    def for_init(self) -> tuple[
        Optional[Union[DeclNode, AssignNode]],
        ParseTreeNode
    ]:
        node = ParseTreeNode("ForInit")

        if self.current.lexeme in ('int', 'float'):
            var_type, type_tree = self.type_rule()
            id_tok, id_leaf = self.match('ID')
            _, eq_leaf = self.match('ASSIGN', '=')
            expr_ast, expr_tree = self.expr()

            node.add(type_tree).add(id_leaf).add(eq_leaf).add(expr_tree)

            return DeclNode(
                var_type,
                id_tok.lexeme,
                expr_ast,
                id_tok.line,
                id_tok.column
            ), node

        elif self.current.type == 'ID':
            id_tok, id_leaf = self.match('ID')
            _, eq_leaf = self.match('ASSIGN', '=')
            expr_ast, expr_tree = self.expr()

            node.add(id_leaf).add(eq_leaf).add(expr_tree)

            return AssignNode(
                id_tok.lexeme,
                expr_ast,
                id_tok.line,
                id_tok.column
            ), node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True))
            return None, node

    # Parse the loop updated parts : identifier++, assignment, or epsilon.
    def for_update(self) -> tuple[
        Optional[Union[IncNode, AssignNode]],
        ParseTreeNode
    ]:
        node = ParseTreeNode("ForUpdate")

        if self.current.type == 'ID':
            id_tok, id_leaf = self.match('ID')

            if self.current.type == 'INC':
                _, inc_leaf = self.match('INC', '++')
                node.add(id_leaf).add(inc_leaf)

                return IncNode(
                    id_tok.lexeme,
                    id_tok.line,
                    id_tok.column
                ), node

            else:
                _, eq_leaf = self.match('ASSIGN', '=')
                expr_ast, expr_tree = self.expr()

                node.add(id_leaf).add(eq_leaf).add(expr_tree)

                return AssignNode(
                    id_tok.lexeme,
                    expr_ast,
                    id_tok.line,
                    id_tok.column
                ), node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True))
            return None, node

    # Parse an if statement, including its condition, then-body, and optional else part.
    # checks also if it actually follows the path 
    def if_stmt(self) -> tuple[IfNode, ParseTreeNode]:
        node = ParseTreeNode("IfStmt")

        if_tok, if_leaf = self.match('KEYWORD', 'if')
        _, lp_leaf = self.match('LPAREN', '(')
        cond_ast, cond_tree = self.rel_expr()
        _, rp_leaf = self.match('RPAREN', ')')
        _, lb_leaf = self.match('LBRACE', '{')
        then_ast, then_tree = self.stmt_list()
        _, rb_leaf = self.match('RBRACE', '}')
        else_ast, else_tree = self.else_opt()

        (
            node.add(if_leaf)
            .add(lp_leaf)
            .add(cond_tree)
            .add(rp_leaf)
            .add(lb_leaf)
            .add(then_tree)
            .add(rb_leaf)
            .add(else_tree)
        )

        return IfNode(
            cond_ast,
            then_ast,
            else_ast,
            if_tok.line
        ), node

    # Parse the else block when present; otherwise add an epsilon node.
    def else_opt(self) -> tuple[List[StmtNode], ParseTreeNode]:
        node = ParseTreeNode("ElseOpt")

        if self.current.lexeme == 'else':
            _, else_leaf = self.match('KEYWORD', 'else')
            _, lb_leaf = self.match('LBRACE', '{')
            stmts, body_tree = self.stmt_list()
            _, rb_leaf = self.match('RBRACE', '}')

            node.add(else_leaf).add(lb_leaf).add(body_tree).add(rb_leaf)

            return stmts, node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True))
            return [], node

    # Parse a regular expression: left expression, relational operator, and right expression.
    def rel_expr(self) -> tuple[RelExprNode, ParseTreeNode]:
        node = ParseTreeNode("RelExpr")

        left_ast, left_tree = self.expr()
        rel_tok, rel_leaf = self.match('REL_OP')
        rel_op_node = ParseTreeNode("RelOp").add(rel_leaf)
        right_ast, right_tree = self.expr()

        node.add(left_tree).add(rel_op_node).add(right_tree)

        return RelExprNode(
            rel_tok.lexeme,
            left_ast,
            right_ast,
            rel_tok.line
        ), node

    # Parse an arithmetic expression using a Term followed by ExprPrime.
    def expr(self) -> tuple[ExprNode, ParseTreeNode]:
        node = ParseTreeNode("Expr")

        left_ast, term_tree = self.term()
        full_ast, prime_tree = self.expr_prime(left_ast)

        node.add(term_tree).add(prime_tree)

        return full_ast, node

    # Handle repeated addition or subtraction; epsilon ends the expression continuation.
    def expr_prime(self, left: ExprNode) -> tuple[ExprNode, ParseTreeNode]:
        node = ParseTreeNode("ExprPrime")

        if self.current.lexeme in ('+', '-'):
            op_tok, op_leaf = self.match('ARITH_OP', self.current.lexeme)
            right_ast, term_tree = self.term()

            full_ast, prime_tree = self.expr_prime(
                BinOpNode(op_tok.lexeme, left, right_ast, op_tok.line)
            )

            node.add(op_leaf).add(term_tree).add(prime_tree)

            return full_ast, node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True))
            return left, node

    # Parse a term using a Factor followed by TermPrime.
    def term(self) -> tuple[ExprNode, ParseTreeNode]:
        node = ParseTreeNode("Term")

        left_ast, factor_tree = self.factor()
        full_ast, prime_tree = self.term_prime(left_ast)

        node.add(factor_tree).add(prime_tree)

        return full_ast, node

    # Handle repeated multiplication, division, or modulo operations; epsilon ends the term.
    def term_prime(self, left: ExprNode) -> tuple[ExprNode, ParseTreeNode]:
        node = ParseTreeNode("TermPrime")

        if self.current.lexeme in ('*', '/', '%'):
            op_tok, op_leaf = self.match('ARITH_OP', self.current.lexeme)
            right_ast, factor_tree = self.factor()

            full_ast, prime_tree = self.term_prime(
                BinOpNode(op_tok.lexeme, left, right_ast, op_tok.line)
            )

            node.add(op_leaf).add(factor_tree).add(prime_tree)

            return full_ast, node

        else:
            node.add(ParseTreeNode("ε", is_terminal=True))
            return left, node

    # Parse a basic expression unit: between parenthesized , identifier, integer, or float.
    def factor(self) -> tuple[ExprNode, ParseTreeNode]:
        node = ParseTreeNode("Factor")

        if self.current.type == 'LPAREN':
            _, lp_leaf = self.match('LPAREN', '(')
            expr_ast, expr_tree = self.expr()
            _, rp_leaf = self.match('RPAREN', ')')

            node.add(lp_leaf).add(expr_tree).add(rp_leaf)

            return expr_ast, node

        elif self.current.type == 'ID':
            tok, id_leaf = self.match('ID')
            node.add(id_leaf)

            return IdNode(tok.lexeme, tok.line, tok.column), node

        elif self.current.type == 'INT_LIT':
            tok, num_leaf = self.match('INT_LIT')
            node.add(num_leaf)

            return NumNode(tok.lexeme, 'int', tok.line), node

        elif self.current.type == 'FLOAT_LIT':
            tok, num_leaf = self.match('FLOAT_LIT')
            node.add(num_leaf)

            return NumNode(tok.lexeme, 'float', tok.line), node

        else:
            raise SyntaxErrorCompiler(
                f"Syntax Error at Line {self.current.line}, "
                f"Col {self.current.column}: "
                f"Expected operand, found '{self.current.lexeme}'"
            )