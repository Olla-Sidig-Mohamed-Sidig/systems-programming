from typing import Dict, List, Optional
# its a type hint it explains to us what type this var or function expects 
# list --> list of values , optional --> the value can be none , union --> can have multiple types 
from parser import (
    StmtNode, ExprNode, DeclNode, AssignNode, IncNode,
    ForNode, IfNode, RelExprNode, NumNode, IdNode, BinOpNode
)
# semantic phase checks wether the program makes logical sense according to the grammer 
class SemanticAnalyzer: # checks for emantic errors using the AST
    def __init__(self): # initializes an emty symbol table and an empty list 
        self.symbol_table: Dict[str, dict] = {}
        self.errors: List[str] = []
    # loops through all the stmt inthe AST and sends each stmt to the visit_stmt()
    def analyze(self, ast: List[StmtNode]):
        for stmt in ast:
            self._visit_stmt(stmt, scope="global")
    # analyze the stmt by checking the stmt type and depending on its type it does the appropraite sematic check for it 
    def _visit_stmt(self, node: StmtNode, scope: str):
        if isinstance(node, DeclNode):
            if node.name in self.symbol_table:
                self.errors.append(
                    f"Semantic Error [Duplicate Declaration] at Line {node.line}, Col {node.col}: Variable '{node.name}' is already declared."
                )
            else:
                self.symbol_table[node.name] = {
                    "type": node.var_type,
                    "line": node.line,
                    "scope": scope
                }
            if node.init_expr is not None:
                expr_type = self._visit_expr(node.init_expr)
                if node.var_type == 'int' and expr_type == 'float':
                    self.errors.append(
                        f"Semantic Error [Type Mismatch] at Line {node.line}: Cannot initialize 'int' variable '{node.name}' with 'float'."
                    )

        elif isinstance(node, AssignNode):
            var_type = self._lookup(node.name, node.line, node.col)
            expr_type = self._visit_expr(node.expr)
            if var_type == 'int' and expr_type == 'float':
                self.errors.append(
                    f"Semantic Error [Type Mismatch] at Line {node.line}: Cannot assign 'float' to 'int' variable '{node.name}'."
                )

        elif isinstance(node, IncNode):
            self._lookup(node.name, node.line, node.col)

        elif isinstance(node, ForNode):
            if node.init is not None:
                self._visit_stmt(node.init, scope="for_header")
            self._visit_rel(node.cond)
            if node.update is not None:
                self._visit_stmt(node.update, scope="for_header")
            for s in node.body:
                self._visit_stmt(s, scope="for_block")

        elif isinstance(node, IfNode):
            self._visit_rel(node.cond)
            for s in node.then_body:
                self._visit_stmt(s, scope="if_block")
            for s in node.else_body:
                self._visit_stmt(s, scope="else_block")
    
    def _visit_rel(self, node: RelExprNode):
        self._visit_expr(node.left)
        self._visit_expr(node.right)
    # analyzes the RE and returns its datatype 
    def _visit_expr(self, node: ExprNode) -> Optional[str]:
        if isinstance(node, NumNode):
            return node.lit_type
        elif isinstance(node, IdNode):
            return self._lookup(node.name, node.line, node.col)
        elif isinstance(node, BinOpNode):
            t1 = self._visit_expr(node.left)
            t2 = self._visit_expr(node.right)
            # if node.op == '%' and (t1 == 'float' or t2 == 'float'):
            #     self.errors.append(
            #         f"Semantic Error [Invalid Operand] at Line {node.line}: Modulo '%' requires integer operands."
            #     )
            return 'float' if 'float' in (t1, t2) else 'int'
        return None
    # searches for variales in the symbol table and if it is available it raises a var error if not it returns none 
    def _lookup(self, name: str, line: int, col: int) -> Optional[str]:
        if name not in self.symbol_table:
            self.errors.append(
                f"Semantic Error [Undeclared Variable] at Line {line}, Col {col}: Variable '{name}' used before declaration."
            )
            return None
        return self.symbol_table[name]["type"]