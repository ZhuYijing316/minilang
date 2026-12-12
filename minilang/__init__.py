"""minilang — a small interpreted language built from scratch in Python.

Pipeline: source -> Lexer -> tokens -> Parser -> AST -> Interpreter.

The language supports variables, arithmetic/comparison/logic, if/else,
while/for, functions with closures, arrays, strings, and a small standard
library (print, len, range, push, type, str, int).

    from minilang import Interpreter
    Interpreter().run('''
        fun fib(n) { if n < 2 { return n; } return fib(n-1) + fib(n-2); }
        print(fib(10));
    ''')
"""
from .lexer import tokenize, Token, TokenType, LexError
from .parser import parse, ParseError
from .ast_nodes import *
from .interpreter import Interpreter, RuntimeError as MiniRuntimeError, Environment, Function, ReturnSignal, BreakSignal, ContinueSignal

__all__ = ["tokenize", "Token", "TokenType", "LexError", "parse", "ParseError",
           "Interpreter", "MiniRuntimeError", "Environment", "Function",
           "ReturnSignal", "BreakSignal", "ContinueSignal"]
__version__ = "0.1.0"
