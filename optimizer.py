import re
from typing import Dict, List, Tuple

BIN_RE = re.compile(r'^([a-zA-Z_]\w*)\s*=\s*([^\s]+)\s*([+\-*/%])\s*([^\s]+)$')

ASSIGN_RE = re.compile(r'^([a-zA-Z_]\w*)\s*=\s*([^\s]+)$')


def _is_number(val: str) -> bool:
    """Return True if the string represents a valid numeric literal (int or float)."""
    try:
        float(val)
        return True
    except ValueError:
        return False


def _eval_const(op1: str, operator: str, op2: str) -> str:
    """Evaluate a constant binary expression, preserving integer division for int operands."""
    a = float(op1) if '.' in op1 else int(op1)
    b = float(op2) if '.' in op2 else int(op2)

    ops = {
        '+': lambda x, y: x + y,
        '-': lambda x, y: x - y,
        '*': lambda x, y: x * y,
        '/': lambda x, y: x / y if isinstance(x, float) or isinstance(y, float) else x // y,
        '%': lambda x, y: x % y,
    }
    return str(ops[operator](a, b))


def optimize_tac(tac: List[str]) -> Tuple[List[str], List[str]]:
    """Run a two-pass 3AC optimizer and return (optimized_instructions, unique_notes)."""
    notes: List[str] = []
    constants: Dict[str, str] = {}  
    pass1: List[str] = []

    # --- Pass 1: Constant propagation, constant folding, and algebraic simplification ---
    for line in tac:
        if line.endswith(':') or line.startswith('goto ') or line.startswith('ifFalse '):
            constants.clear()
            pass1.append(line)
            continue

        # Handle binary arithmetic instructions
        m_bin = BIN_RE.match(line)
        if m_bin:
            lhs, op1, operator, op2 = m_bin.groups()

            # Substitute known constant values into operands if available
            p1 = constants.get(op1, op1)
            p2 = constants.get(op2, op2)
            if p1 != op1 or p2 != op2:
                notes.append(f"Constant Propagation: '{line}' -> '{lhs} = {p1} {operator} {p2}'")

            # Fold constant operands at compile time (guard against division/modulo by zero)
            if _is_number(p1) and _is_number(p2) and not (operator in ('/', '%') and float(p2) == 0):
                folded = _eval_const(p1, operator, p2)
                notes.append(f"Constant Folding: '{lhs} = {p1} {operator} {p2}' -> '{lhs} = {folded}'")
                constants[lhs] = folded
                pass1.append(f"{lhs} = {folded}")
                continue

            # Apply algebraic identity and zero-multiplication simplifications
            if operator == '+' and p2 == '0':
                notes.append(f"Algebraic Simplification: '{lhs} = {p1} + 0' -> '{lhs} = {p1}'")
                pass1.append(f"{lhs} = {p1}")
                continue
            if operator == '+' and p1 == '0':
                notes.append(f"Algebraic Simplification: '{lhs} = 0 + {p2}' -> '{lhs} = {p2}'")
                pass1.append(f"{lhs} = {p2}")
                continue
            if operator == '-' and p2 == '0':
                notes.append(f"Algebraic Simplification: '{lhs} = {p1} - 0' -> '{lhs} = {p1}'")
                pass1.append(f"{lhs} = {p1}")
                continue
            if operator == '*' and p2 == '1':
                notes.append(f"Algebraic Simplification: '{lhs} = {p1} * 1' -> '{lhs} = {p1}'")
                pass1.append(f"{lhs} = {p1}")
                continue
            if operator == '*' and p1 == '1':
                notes.append(f"Algebraic Simplification: '{lhs} = 1 * {p2}' -> '{lhs} = {p2}'")
                pass1.append(f"{lhs} = {p2}")
                continue
            if operator == '*' and (p1 == '0' or p2 == '0'):
                notes.append(f"Algebraic Simplification: '{lhs} = {p1} * {p2}' -> '{lhs} = 0'")
                constants[lhs] = '0'
                pass1.append(f"{lhs} = 0")
                continue

            constants.pop(lhs, None)
            pass1.append(f"{lhs} = {p1} {operator} {p2}")
            continue

        # Handle simple copy/assignment instructions
        m_assign = ASSIGN_RE.match(line)
        if m_assign:
            lhs, rhs = m_assign.groups()
            rhs_val = constants.get(rhs, rhs)
            if rhs_val != rhs:
                notes.append(f"Constant Propagation: '{line}' -> '{lhs} = {rhs_val}'")

            if _is_number(rhs_val):
                constants[lhs] = rhs_val
            else:
                constants.pop(lhs, None)

            pass1.append(f"{lhs} = {rhs_val}")
            continue

        pass1.append(line)

    # --- Pass 2: Collapse temp binary op + immediate assignment when temp is dead afterward ---
    optimized: List[str] = []
    i = 0
    while i < len(pass1):
        if i + 1 < len(pass1):
            m1 = BIN_RE.match(pass1[i])
            m2 = ASSIGN_RE.match(pass1[i + 1])
            if m1 and m2:
                t_lhs, op1, operator, op2 = m1.groups()
                v_lhs, v_rhs = m2.groups()

                if t_lhs.startswith('t') and v_rhs == t_lhs:
                    rest = "\n".join(pass1[i + 2:])
                    if not re.search(rf'\b{re.escape(t_lhs)}\b', rest):
                        collapsed = f"{v_lhs} = {op1} {operator} {op2}"
                        notes.append(
                            f"Copy Propagation & Dead-Temp Elimination: '{pass1[i]}; {pass1[i+1]}' -> '{collapsed}'"
                        )
                        optimized.append(collapsed)
                        i += 2  
                        continue

        optimized.append(pass1[i])
        i += 1

    return optimized, list(dict.fromkeys(notes))