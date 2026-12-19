import sys
from cfg import format_cfg
from scanner import tokenize, LexicalError
from parser import Parser, SyntaxErrorCompiler
from lmd import generate_lmd, LMDError
from ll import trace_ll, LLError
from semantic_analyzer import SemanticAnalyzer
from ir_generator import IRGenerator
from optimizer import optimize_tac

CHOSEN_FUNCTION = """int x = 0 ;
for ( int i = 0 ; i < 5 ; i ++ ) {
    if ( i > 2 ) {
        x = x + 1;
    }
    else {
        x = x + 2;
    }
}"""


def run_pipeline(source_code: str, filename: str = "chosen_function.c"):
    """Run the full compiler front-end, analysis, and IR/optimization pipeline on source_code."""
    print("=== CONTEXT-FREE GRAMMAR (CFG) ===")
    print(format_cfg())

    print(f"\n=== SOURCE PROGRAM ({filename}) ===")
    print(source_code)

    # Phase 1: Lexical Analysis (convert source text into tokens)
    try:
        tokens = tokenize(source_code)
    except LexicalError as e:
        print(f"\n[PHASE 1 FAILURE] {e}")
        return

    print("\n=== PHASE 1: TOKEN STREAM ===")
    for t in tokens:
        print(f"Line {t.line}, Col {t.column:<2} | {t.type:<10} | {t.lexeme}")

    # Phase 2: Syntax Analysis (build AST/parse tree + standalone LMD and LL trace)
    parser = Parser(tokens)

    try:
        ast = parser.parse()
        lmd_steps = generate_lmd(tokens)
        ll_rows = trace_ll(tokens)
    except (SyntaxErrorCompiler, LMDError, LLError) as e:
        print(f"\n[PHASE 2 FAILURE] {e}")
        return

    print("\n=== PHASE 2A: LEFT-MOST DERIVATION (LMD) ===")
    print("Result: Syntactically Valid!")
    for idx, step in enumerate(lmd_steps):
        print(f"{idx:02d}: {step}")

    print("\n=== PHASE 2B: LL PARSER TRACE ===")
    print(f"{'Step':<4} | {'Stack':<42} | {'Input String':<36} | {'Parser Action'}")
    print("-" * 125)
    for idx, row in enumerate(ll_rows):
        print(f"{idx:02d}   | {row.stack:<42} | {row.input_string:<36} | {row.action}")

    print("\n=== PHASE 2C: CONCRETE PARSE TREE ===")
    if parser.parse_tree:
        print(parser.parse_tree.format_tree())

    # Phase 3: Semantic Analysis (populate symbol table and check declarations/types/scopes)
    semantic = SemanticAnalyzer()
    semantic.analyze(ast)

    print("\n=== SYMBOL TABLE ===")
    for name, attrs in semantic.symbol_table.items():
        print(
            f"Identifier: {name:<5} | Type: {attrs['type']:<6} | "
            f"Scope: {attrs['scope']:<10} | Declared Line: {attrs['line']}"
        )

    print("\n=== PHASE 3: SEMANTIC ANALYSIS ===")
    if semantic.errors:
        for err in semantic.errors:
            print(err)
        # Stop before generating/optimizing IR when semantic errors exist
        print("Halting pipeline before back-end code generation due to semantic errors.")
        return
    print("Result: Semantically Valid! (0 errors)")

    # Bonus Phase 4: Intermediate Code Generation (lower AST to Three-Address Code)
    ir_gen = IRGenerator()
    tac = ir_gen.generate(ast)

    print("\n=== BONUS PHASE 4: INTERMEDIATE CODE (3AC) ===")
    for idx, instr in enumerate(tac, start=1):
        print(f"{idx:02d}: {instr}")

    # Bonus Phase 5: Intermediate-Code Optimization (simplify and clean up 3AC)
    opt_tac, opt_notes = optimize_tac(tac)

    print("\n=== BONUS PHASE 5: OPTIMIZED INTERMEDIATE CODE (3AC) ===")
    for idx, instr in enumerate(opt_tac, start=1):
        print(f"{idx:02d}: {instr}")

    print("\n=== OPTIMIZATIONS APPLIED ===")
    for note in (opt_notes or ["None applicable."]):
        print(f"- {note}")


if __name__ == "__main__":
    # Read source from CLI argument if supplied; otherwise run built-in sample
    if len(sys.argv) > 1:
        path = sys.argv[1]
        with open(path, "r", encoding="utf-8") as f:
            run_pipeline(f.read(), filename=path)
    else:
        run_pipeline(CHOSEN_FUNCTION)