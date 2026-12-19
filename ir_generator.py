from typing import List
from parser import ( StmtNode, ExprNode, DeclNode, AssignNode, IncNode, ForNode, IfNode, RelExprNode, NumNode, IdNode, BinOpNode )


class IRGenerator:
    """Lowers an AST of statements and expressions into Three-Address Code (3AC)."""

    def __init__(self):
        self.tac: List[str] = []
        self.temp_count = 0
        self.label_count = 0

    def _new_temp(self) -> str:
        """Allocate and return the next temporary variable name."""
        self.temp_count += 1
        return f"t{self.temp_count}"

    def _new_label(self) -> str:
        """Allocate and return the next jump label name."""
        self.label_count += 1
        return f"L{self.label_count}"

    def generate(self, ast: List[StmtNode]) -> List[str]:
        """Generate 3AC instructions for all statements in the AST."""
        for stmt in ast:
            self._gen_stmt(stmt)
        return self.tac

    def _gen_stmt(self, node: StmtNode):
        """Lower a single statement AST node into 3AC."""
        if isinstance(node, DeclNode):
            if node.init_expr is not None:
                place = self._gen_expr(node.init_expr)
                self.tac.append(f"{node.name} = {place}")

        elif isinstance(node, AssignNode):
            place = self._gen_expr(node.expr)
            self.tac.append(f"{node.name} = {place}")

        elif isinstance(node, IncNode):
            temp = self._new_temp()
            self.tac.append(f"{temp} = {node.name} + 1")
            self.tac.append(f"{node.name} = {temp}")

        elif isinstance(node, ForNode):
            if node.init is not None:
                self._gen_stmt(node.init)

            cond_label = self._new_label()
            end_label = self._new_label()
            self.tac.append(f"{cond_label}:")
            cond_place = self._gen_rel(node.cond)
            self.tac.append(f"ifFalse {cond_place} goto {end_label}")

            for s in node.body:
                self._gen_stmt(s)
            if node.update is not None:
                self._gen_stmt(node.update)

            self.tac.append(f"goto {cond_label}")
            self.tac.append(f"{end_label}:")

        elif isinstance(node, IfNode):
            cond_place = self._gen_rel(node.cond)
            else_label = self._new_label()
            end_label = self._new_label()
            self.tac.append(f"ifFalse {cond_place} goto {else_label}")

            for s in node.then_body:
                self._gen_stmt(s)

            if node.else_body:
                self.tac.append(f"goto {end_label}")
                self.tac.append(f"{else_label}:")
                for s in node.else_body:
                    self._gen_stmt(s)
                self.tac.append(f"{end_label}:")
            else:
                self.tac.append(f"{else_label}:")

    def _gen_rel(self, node: RelExprNode) -> str:
        """Lower a relational comparison into 3AC and return the temp holding its result."""
        left_place = self._gen_expr(node.left)
        right_place = self._gen_expr(node.right)
        temp = self._new_temp()
        self.tac.append(f"{temp} = {left_place} {node.op} {right_place}")
        return temp

    def _gen_expr(self, node: ExprNode) -> str:
        """Lower an expression node into 3AC and return a string ('place') naming its value."""
        if isinstance(node, NumNode):
            return node.value
        elif isinstance(node, IdNode):
            return node.name
        elif isinstance(node, BinOpNode):
            left_place = self._gen_expr(node.left)
            right_place = self._gen_expr(node.right)
            temp = self._new_temp()
            self.tac.append(f"{temp} = {left_place} {node.op} {right_place}")
            return temp
        return ""