"""Command-line interface for minilang.

Usage:
    python -m minilang.cli run  <file.ml>       execute a source file
    python -m minilang.cli repl                 interactive REPL
    python -m minilang.cli ast   <file.ml>       pretty-print the AST
    python -m minilang.cli demo                  run bundled demo programs
    python -m minilang.cli examples              list bundled examples

The interpreter can also be embedded directly:

    from minilang import Interpreter
    Interpreter().run("print(1 + 2);")
"""
import argparse
import os
import sys

from .interpreter import Interpreter, RuntimeError as MiniRuntimeError
from .parser import parse, ParseError
from .lexer import LexError


BANNER = "minilang 0.1.0 — type 'exit' to quit, 'help' for help"


def _format_value(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def _ast_dump(node, indent=0):
    """Render an AST node as an indented tree."""
    pad = "  " * indent
    name = node.__class__.__name__
    fields = []
    for key, value in vars(node).items():
        if isinstance(value, list):
            if value and hasattr(value[0], "__class__") and hasattr(value[0], "__dict__"):
                continue
            fields.append(f"{key}={value!r}")
        elif hasattr(value, "__dict__"):
            continue
        else:
            fields.append(f"{key}={value!r}")
    line = pad + name + ("(" + ", ".join(fields) + ")" if fields else "")
    out = [line]
    for value in vars(node).values():
        items = value if isinstance(value, list) else [value]
        for item in items:
            if hasattr(item, "__dict__"):
                out.extend(_ast_dump(item, indent + 1))
    return out


def cmd_run(args):
    path = args.file
    if not os.path.isfile(path):
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2
    with open(path, "r", encoding="utf-8") as fh:
        source = fh.read()
    interp = Interpreter()
    try:
        interp.run(source)
    except (RuntimeError, ParseError, LexError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_ast(args):
    path = args.file
    if not os.path.isfile(path):
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2
    with open(path, "r", encoding="utf-8") as fh:
        source = fh.read()
    try:
        tree = parse(source)
    except (ParseError, LexError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("\n".join(_ast_dump(tree)))
    return 0


def cmd_repl(args):
    print(BANNER)
    interp = Interpreter()
    while True:
        try:
            line = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line in ("exit", "quit"):
            break
        if line == "help":
            print("variables: let x = 1;   functions: fun f(a) { return a * 2; }")
            print("control:   if / while / for (x in range(10))   arrays: [1, 2, 3]")
            print("builtins:  print, len, range, push, pop, type, str, int, float, abs")
            continue
        try:
            # A single expression without a trailing semicolon is echoed.
            if not line.endswith(";"):
                try:
                    from .parser import Parser
                    p = Parser(line)
                    expr = p.expression()
                    if p.peek().type.name == "EOF":
                        print(_format_value(interp.eval_expr(expr, interp.global_env)))
                        continue
                except (ParseError, LexError):
                    pass
            interp.run(line)
        except (RuntimeError, ParseError, LexError) as exc:
            print(f"error: {exc}")
    return 0


DEMOS = {
    "fibonacci": """
        fun fib(n) {
            if (n < 2) { return n; }
            return fib(n - 1) + fib(n - 2);
        }
        for (i in range(10)) { print(fib(i)); }
    """,
    "closure": """
        fun makeCounter() {
            let count = 0;
            fun inc() { count = count + 1; return count; }
            return inc;
        }
        let c = makeCounter();
        print(c()); print(c()); print(c());
    """,
    "fizzbuzz": """
        for (n in range(1, 16)) {
            if (n % 15 == 0) { print("FizzBuzz"); }
            else { if (n % 3 == 0) { print("Fizz"); }
                   else { if (n % 5 == 0) { print("Buzz"); }
                          else { print(n); } } }
        }
    """,
    "array": """
        let xs = [1, 2, 3];
        push(xs, 4); push(xs, 5);
        print(len(xs));
        for (x in xs) { print(x * x); }
    """,
}


def cmd_demo(args):
    name = args.name
    if name and name not in DEMOS:
        print(f"error: unknown demo {name!r}. Available: {', '.join(DEMOS)}", file=sys.stderr)
        return 2
    names = [name] if name else list(DEMOS)
    for demo in names:
        print(f"--- {demo} ---")
        Interpreter().run(DEMOS[demo])
    return 0


def cmd_examples(args):
    for name, source in DEMOS.items():
        first = source.strip().splitlines()[0].strip()
        print(f"{name:12} {first}")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="minilang", description="A tiny language built from scratch")
    sub = p.add_subparsers(dest="command")
    run_p = sub.add_parser("run", help="execute a source file")
    run_p.add_argument("file")
    run_p.set_defaults(func=cmd_run)
    ast_p = sub.add_parser("ast", help="pretty-print the AST of a source file")
    ast_p.add_argument("file")
    ast_p.set_defaults(func=cmd_ast)
    repl_p = sub.add_parser("repl", help="start the interactive REPL")
    repl_p.set_defaults(func=cmd_repl)
    demo_p = sub.add_parser("demo", help="run a bundled demo")
    demo_p.add_argument("name", nargs="?", help="demo name (omit to run all)")
    demo_p.set_defaults(func=cmd_demo)
    ex_p = sub.add_parser("examples", help="list bundled demos")
    ex_p.set_defaults(func=cmd_examples)
    return p


def main(argv=None):
    p = build_parser()
    args = p.parse_args(argv)
    if not hasattr(args, "func"):
        p.print_help()
        return 0
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
