import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from minilang import Interpreter, MiniRuntimeError
from minilang.lexer import tokenize, LexError
from minilang.parser import parse, ParseError


def run(src, output=None):
    i = Interpreter(output=output)
    i.run(src)
    return i


class LexerTests(unittest.TestCase):
    def test_tokens(self):
        toks = tokenize("let x = 1 + 2; // comment")
        types = [t.type.name for t in toks]
        self.assertIn("IDENT", types)
        self.assertIn("PLUS", types)
        self.assertEqual(types[-1], "EOF")

    def test_string_escape(self):
        toks = tokenize('"a\\nb"')
        self.assertEqual(toks[0].value, "a\nb")

    def test_unterminated(self):
        with self.assertRaises(LexError):
            tokenize('"abc')


class ParserTests(unittest.TestCase):
    def test_parse_if(self):
        ast = parse("if (true) { print(1); } else { print(2); }")
        self.assertEqual(ast.statements[0].__class__.__name__, "If")

    def test_parse_fun(self):
        ast = parse("fun add(a, b) { return a + b; }")
        self.assertEqual(ast.statements[0].__class__.__name__, "FunDecl")

    def test_parse_error(self):
        with self.assertRaises(ParseError):
            parse("if (true { }")


class InterpreterTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(run("print(1 + 2 * 3);").last_value, 7)
        self.assertEqual(run("print((1 + 2) * 3);").last_value, 9)
        self.assertEqual(run("print(10 % 3);").last_value, 1)
        self.assertEqual(run("print(7 / 2);").last_value, 3.5)

    def test_variables(self):
        i = run("let x = 5; x = x + 3; print(x);")
        self.assertEqual(i.last_value, 8)

    def test_comparison_logic(self):
        self.assertTrue(run("print(1 < 2 and 3 > 2);").last_value)
        self.assertFalse(run("print(1 > 2 or false);").last_value)
        self.assertTrue(run("print(not false);").last_value)

    def test_if_else(self):
        out = []
        run("if (true) { print('yes'); } else { print('no'); }", out.append)
        self.assertEqual(out, ["yes"])

    def test_while(self):
        i = run("let n = 0; while (n < 5) { n = n + 1; } print(n);")
        self.assertEqual(i.last_value, 5)

    def test_for(self):
        i = run("let s = 0; for (x in range(1, 5)) { s = s + x; } print(s);")
        self.assertEqual(i.last_value, 10)

    def test_function_call(self):
        i = run("fun add(a, b) { return a + b; } print(add(3, 4));")
        self.assertEqual(i.last_value, 7)

    def test_recursion_fibonacci(self):
        i = run("""
            fun fib(n) { if (n < 2) { return n; } return fib(n-1) + fib(n-2); }
            print(fib(10));
        """)
        self.assertEqual(i.last_value, 55)

    def test_closure(self):
        i = run("""
            fun makeCounter() {
                let count = 0;
                fun inc() { count = count + 1; return count; }
                return inc;
            }
            let c = makeCounter();
            print(c()); print(c());
        """)
        self.assertEqual(i.last_value, 2)

    def test_arrays(self):
        i = run("let a = [1, 2, 3]; push(a, 4); print(len(a)); print(a[2]);")
        self.assertEqual(i.last_value, 3)  # last print: a[2] = 3

    def test_index_string(self):
        i = run("print('hello'[1]);")
        self.assertEqual(i.last_value, "e")

    def test_break_continue(self):
        i = run("""
            let n = 0;
            while (true) { n = n + 1; if (n >= 3) { break; } }
            print(n);
        """)
        self.assertEqual(i.last_value, 3)

    def test_builtins(self):
        i = run("print(type(42));")
        self.assertEqual(i.last_value, "number")
        i = run("print(int('12'));")
        self.assertEqual(i.last_value, 12)
        i = run("print(str(5));")
        self.assertEqual(i.last_value, "5")

    def test_eval_expression(self):
        i = Interpreter()
        self.assertEqual(i.eval("2 + 3 * 4"), 14)

    def test_undefined_var_error(self):
        with self.assertRaises(MiniRuntimeError):
            run("print(nope);")

    def test_division_by_zero(self):
        with self.assertRaises(MiniRuntimeError):
            run("print(1 / 0);")

    def test_wrong_arg_count(self):
        with self.assertRaises(MiniRuntimeError):
            run("fun f(a) { return a; } print(f(1, 2));")

    def test_output_capture(self):
        out = []
        run("print('a'); print('b');", out.append)
        self.assertEqual(out, ["a", "b"])

    def test_comments(self):
        i = run("""
            // this is a comment
            let x = 1; // inline
            print(x);
        """)
        self.assertEqual(i.last_value, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
