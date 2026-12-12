"""Tree-walking interpreter with lexical environments and closures."""
from . import ast_nodes as A
from .parser import parse, ParseError
from .lexer import LexError


class RuntimeError(Exception):
    pass


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Environment:
    """Lexical scope with a parent chain."""

    def __init__(self, parent=None):
        self.parent = parent
        self.vars = {}

    def define(self, name, value):
        self.vars[name] = value

    def get(self, name):
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name)
        raise RuntimeError(f"undefined variable: {name}")

    def set(self, name, value):
        if name in self.vars:
            self.vars[name] = value
        elif self.parent:
            self.parent.set(name, value)
        else:
            raise RuntimeError(f"undefined variable: {name}")

    def child(self):
        return Environment(self)


class Function:
    """A user-defined function capturing its defining environment (closure)."""

    def __init__(self, name, params, body, closure):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def __repr__(self):
        return f"<fun {self.name}>"


class Builtin:
    def __init__(self, name, fn):
        self.name = name
        self.fn = fn

    def __repr__(self):
        return f"<builtin {self.name}>"


def _truthy(v):
    if v is None or v is False:
        return False
    if isinstance(v, (int, float)) and v == 0:
        return False
    if isinstance(v, str) and v == "":
        return False
    return True


class Interpreter:
    """Execute minilang source code."""

    def __init__(self, output=None):
        self.output = output or print
        self.global_env = Environment()
        self._install_builtins()
        self.last_value = None

    def _install_builtins(self):
        g = self.global_env
        g.define("print", Builtin("print", self._bprint))
        g.define("len", Builtin("len", self._blen))
        g.define("range", Builtin("range", self._brange))
        g.define("push", Builtin("push", self._bpush))
        g.define("pop", Builtin("pop", self._bpop))
        g.define("type", Builtin("type", self._btype))
        g.define("str", Builtin("str", lambda x=None: "" if x is None else str(x)))
        g.define("int", Builtin("int", self._bint))
        g.define("float", Builtin("float", lambda x=0: float(x)))
        g.define("abs", Builtin("abs", abs))

    def _bprint(self, *args):
        self.output(*args)
        # Return the value so `print(expr)` can be used in expression position.
        if len(args) == 0:
            return None
        if len(args) == 1:
            return args[0]
        return args

    def _blen(self, x):
        if x is None:
            return 0
        return len(x)

    def _brange(self, *args):
        if len(args) == 1:
            return list(range(int(args[0])))
        if len(args) == 2:
            return list(range(int(args[0]), int(args[1])))
        if len(args) == 3:
            return list(range(int(args[0]), int(args[1]), int(args[2])))
        raise RuntimeError("range expects 1-3 arguments")

    def _bpush(self, arr, value):
        if not isinstance(arr, list):
            raise RuntimeError("push expects a list")
        arr.append(value)
        return arr

    def _bpop(self, arr):
        if not isinstance(arr, list) or not arr:
            raise RuntimeError("pop expects a non-empty list")
        return arr.pop()

    def _btype(self, x):
        if x is None: return "null"
        if isinstance(x, bool): return "bool"
        if isinstance(x, (int, float)): return "number"
        if isinstance(x, str): return "string"
        if isinstance(x, list): return "array"
        if isinstance(x, Function): return "function"
        return "object"

    def _bint(self, x=0):
        try:
            return int(x)
        except (ValueError, TypeError):
            return 0

    # ---- entry point ----------------------------------------------------
    def run(self, source):
        try:
            ast = parse(source)
        except (ParseError, LexError) as e:
            raise RuntimeError(f"syntax error: {e}") from e
        return self.exec_block(ast, self.global_env)

    def eval(self, source):
        """Evaluate an expression source and return its value."""
        from .parser import Parser
        p = Parser(source)
        expr = p.expression()
        if p.peek().type.name != "EOF":
            raise RuntimeError("trailing tokens in expression")
        return self.eval_expr(expr, self.global_env)

    # ---- statements -----------------------------------------------------
    def exec_block(self, block, env):
        result = None
        for stmt in block.statements:
            result = self.exec_stmt(stmt, env)
        return result

    def exec_stmt(self, node, env):
        if isinstance(node, A.ExprStmt):
            self.last_value = self.eval_expr(node.expr, env)
            return self.last_value
        if isinstance(node, A.VarDecl):
            value = self.eval_expr(node.value, env) if node.value else None
            env.define(node.name, value)
            return value
        if isinstance(node, A.Assign):
            value = self.eval_expr(node.value, env)
            env.set(node.name, value)
            return value
        if isinstance(node, A.Block):
            return self.exec_block(node, env.child())
        if isinstance(node, A.If):
            if _truthy(self.eval_expr(node.condition, env)):
                return self.exec_stmt(node.then_branch, env.child())
            if node.else_branch:
                return self.exec_stmt(node.else_branch, env.child())
            return None
        if isinstance(node, A.While):
            count = 0
            while _truthy(self.eval_expr(node.condition, env)):
                count += 1
                if count > 100000:
                    raise RuntimeError("possible infinite loop")
                try:
                    self.exec_stmt(node.body, env.child())
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
            return None
        if isinstance(node, A.For):
            iterable = self.eval_expr(node.iterable, env)
            if not isinstance(iterable, (list, str)):
                raise RuntimeError("for expects an array or string")
            for item in iterable:
                scope = env.child()
                scope.define(node.var, item)
                try:
                    self.exec_stmt(node.body, scope)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
            return None
        if isinstance(node, A.FunDecl):
            env.define(node.name, Function(node.name, node.params, node.body, env))
            return None
        if isinstance(node, A.Return):
            value = self.eval_expr(node.value, env) if node.value else None
            raise ReturnSignal(value)
        if isinstance(node, A.Break):
            raise BreakSignal()
        if isinstance(node, A.Continue):
            raise ContinueSignal()
        raise RuntimeError(f"unknown statement: {node!r}")

    # ---- expressions ----------------------------------------------------
    def eval_expr(self, node, env):
        if isinstance(node, A.Number):
            return node.value
        if isinstance(node, A.String):
            return node.value
        if isinstance(node, A.Bool):
            return node.value
        if isinstance(node, A.Null):
            return None
        if isinstance(node, A.Var):
            return env.get(node.name)
        if isinstance(node, A.ArrayLit):
            return [self.eval_expr(x, env) for x in node.items]
        if isinstance(node, A.Unary):
            v = self.eval_expr(node.operand, env)
            if node.op == "not":
                return not _truthy(v)
            if node.op == "-":
                return -v
            raise RuntimeError(f"unknown unary op: {node.op}")
        if isinstance(node, A.Binary):
            return self._binary(node, env)
        if isinstance(node, A.Assign):
            v = self.eval_expr(node.value, env)
            env.set(node.name, v)
            return v
        if isinstance(node, A.Call):
            callee = self.eval_expr(node.callee, env)
            args = [self.eval_expr(a, env) for a in node.args]
            return self._call(callee, args)
        if isinstance(node, A.Index):
            target = self.eval_expr(node.target, env)
            idx = self.eval_expr(node.index, env)
            return self._index(target, idx)
        raise RuntimeError(f"unknown expression: {node!r}")

    def _binary(self, node, env):
        if node.op == "and":
            left = self.eval_expr(node.left, env)
            return self.eval_expr(node.right, env) if _truthy(left) else left
        if node.op == "or":
            left = self.eval_expr(node.left, env)
            return left if _truthy(left) else self.eval_expr(node.right, env)

        a = self.eval_expr(node.left, env)
        b = self.eval_expr(node.right, env)
        op = node.op
        try:
            if op == "+": return a + b
            if op == "-": return a - b
            if op == "*": return a * b
            if op == "/":
                if b == 0: raise RuntimeError("division by zero")
                return a / b
            if op == "%":
                if b == 0: raise RuntimeError("modulo by zero")
                return a % b
            if op == "==": return a == b
            if op == "!=": return a != b
            if op == "<": return a < b
            if op == ">": return a > b
            if op == "<=": return a <= b
            if op == ">=": return a >= b
        except TypeError as e:
            raise RuntimeError(f"operator {op!r} cannot be applied to {type(a).__name__} and {type(b).__name__}") from e
        raise RuntimeError(f"unknown binary op: {op}")

    def _call(self, callee, args):
        if isinstance(callee, Builtin):
            return callee.fn(*args)
        if isinstance(callee, Function):
            if len(args) != len(callee.params):
                raise RuntimeError(f"{callee.name} expects {len(callee.params)} args, got {len(args)}")
            scope = Environment(callee.closure)
            for param, value in zip(callee.params, args):
                scope.define(param, value)
            try:
                self.exec_stmt(callee.body, scope)
            except ReturnSignal as r:
                return r.value
            return None
        raise RuntimeError("value is not callable")

    def _index(self, target, idx):
        if isinstance(target, (list, str)):
            if not isinstance(idx, (int, float)):
                raise RuntimeError("index must be a number")
            i = int(idx)
            if i < 0 or i >= len(target):
                raise RuntimeError("index out of range")
            return target[i]
        if isinstance(target, dict):
            return target.get(idx)
        raise RuntimeError("value is not indexable")
