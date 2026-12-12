"""Recursive-descent parser producing AST nodes."""
from .lexer import tokenize, Token, TokenType, LexError
from . import ast_nodes as A


class ParseError(ValueError):
    pass


class Parser:
    def __init__(self, text):
        self.tokens = tokenize(text)
        self.i = 0

    def peek(self, offset=0):
        return self.tokens[min(self.i + offset, len(self.tokens) - 1)]

    def at(self, *types):
        return self.peek().type in types

    def eat(self, *types):
        t = self.peek()
        if types and t.type not in types:
            raise ParseError(f"expected {[t2.name for t2 in types]}, got {t.type.name} at {t.pos}")
        self.i += 1
        return t

    def match(self, ttype):
        if self.at(ttype):
            return self.eat(ttype)
        return None

    # ---- program --------------------------------------------------------
    def parse(self):
        stmts = []
        while not self.at(TokenType.EOF):
            stmts.append(self.statement())
        return A.Block(stmts)

    def statement(self):
        if self.at(TokenType.IF):
            return self.if_stmt()
        if self.at(TokenType.WHILE):
            return self.while_stmt()
        if self.at(TokenType.FOR):
            return self.for_stmt()
        if self.at(TokenType.FUN):
            return self.fun_decl()
        if self.at(TokenType.RETURN):
            self.eat(TokenType.RETURN)
            value = None if self.at(TokenType.SEMI) else self.expression()
            self.match(TokenType.SEMI)
            return A.Return(value)
        if self.at(TokenType.BREAK):
            self.eat(TokenType.BREAK); self.match(TokenType.SEMI)
            return A.Break()
        if self.at(TokenType.CONTINUE):
            self.eat(TokenType.CONTINUE); self.match(TokenType.SEMI)
            return A.Continue()
        if self.at(TokenType.LBRACE):
            return self.block()
        # var declaration: `let name = expr;` or `var name = expr;`
        if self.peek().type == TokenType.IDENT and self.peek().value in ("let", "var"):
            self.eat(TokenType.IDENT)
            name = self.eat(TokenType.IDENT).value
            value = None
            if self.match(TokenType.ASSIGN):
                value = self.expression()
            self.match(TokenType.SEMI)
            return A.VarDecl(name, value)
        # assignment: `name = expr;`
        if self.peek().type == TokenType.IDENT and self.peek(1).type == TokenType.ASSIGN:
            name = self.eat(TokenType.IDENT).value
            self.eat(TokenType.ASSIGN)
            value = self.expression()
            self.match(TokenType.SEMI)
            return A.Assign(name, value)
        expr = self.expression()
        self.match(TokenType.SEMI)
        return A.ExprStmt(expr)

    def block(self):
        self.eat(TokenType.LBRACE)
        stmts = []
        while not self.at(TokenType.RBRACE, TokenType.EOF):
            stmts.append(self.statement())
        self.eat(TokenType.RBRACE)
        return A.Block(stmts)

    def if_stmt(self):
        self.eat(TokenType.IF)
        self.eat(TokenType.LPAREN)
        cond = self.expression()
        self.eat(TokenType.RPAREN)
        then = self.block()
        otherwise = None
        if self.match(TokenType.ELSE):
            if self.at(TokenType.IF):
                otherwise = self.if_stmt()
            else:
                otherwise = self.block()
        return A.If(cond, then, otherwise)

    def while_stmt(self):
        self.eat(TokenType.WHILE)
        self.eat(TokenType.LPAREN)
        cond = self.expression()
        self.eat(TokenType.RPAREN)
        return A.While(cond, self.block())

    def for_stmt(self):
        self.eat(TokenType.FOR)
        self.eat(TokenType.LPAREN)
        name = self.eat(TokenType.IDENT).value
        # allow `for (let x in ...)`? keep simple: `for (x in expr)`
        self.eat(TokenType.IN)
        iterable = self.expression()
        self.eat(TokenType.RPAREN)
        return A.For(name, iterable, self.block())

    def fun_decl(self):
        self.eat(TokenType.FUN)
        name = self.eat(TokenType.IDENT).value
        self.eat(TokenType.LPAREN)
        params = []
        if not self.at(TokenType.RPAREN):
            params.append(self.eat(TokenType.IDENT).value)
            while self.match(TokenType.COMMA):
                params.append(self.eat(TokenType.IDENT).value)
        self.eat(TokenType.RPAREN)
        body = self.block()
        return A.FunDecl(name, params, body)

    # ---- expressions ----------------------------------------------------
    def expression(self):
        return self.assignment()

    def assignment(self):
        node = self.or_expr()
        return node

    def or_expr(self):
        node = self.and_expr()
        while self.match(TokenType.OR):
            node = A.Binary("or", node, self.and_expr())
        return node

    def and_expr(self):
        node = self.equality()
        while self.match(TokenType.AND):
            node = A.Binary("and", node, self.equality())
        return node

    def equality(self):
        node = self.comparison()
        while self.at(TokenType.EQ, TokenType.NEQ):
            op = self.eat().value
            node = A.Binary(op, node, self.comparison())
        return node

    def comparison(self):
        node = self.additive()
        while self.at(TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE):
            op = self.eat().value
            node = A.Binary(op, node, self.additive())
        return node

    def additive(self):
        node = self.multiplicative()
        while self.at(TokenType.PLUS, TokenType.MINUS):
            op = self.eat().value
            node = A.Binary(op, node, self.multiplicative())
        return node

    def multiplicative(self):
        node = self.unary()
        while self.at(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self.eat().value
            node = A.Binary(op, node, self.unary())
        return node

    def unary(self):
        if self.at(TokenType.NOT, TokenType.MINUS):
            op = self.eat().value
            return A.Unary(op, self.unary())
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while True:
            if self.match(TokenType.DOT):
                name = self.eat(TokenType.IDENT).value
                node = A.Index(node, A.String(name))
            elif self.at(TokenType.LPAREN):
                self.eat(TokenType.LPAREN)
                args = []
                if not self.at(TokenType.RPAREN):
                    args.append(self.expression())
                    while self.match(TokenType.COMMA):
                        args.append(self.expression())
                self.eat(TokenType.RPAREN)
                node = A.Call(node, args)
            elif self.at(TokenType.LBRACKET):
                self.eat(TokenType.LBRACKET)
                idx = self.expression()
                self.eat(TokenType.RBRACKET)
                node = A.Index(node, idx)
            else:
                break
        return node

    def primary(self):
        t = self.peek()
        if t.type == TokenType.NUMBER:
            self.eat(TokenType.NUMBER); return A.Number(t.value)
        if t.type == TokenType.STRING:
            self.eat(TokenType.STRING); return A.String(t.value)
        if t.type == TokenType.TRUE:
            self.eat(TokenType.TRUE); return A.Bool(True)
        if t.type == TokenType.FALSE:
            self.eat(TokenType.FALSE); return A.Bool(False)
        if t.type == TokenType.NULL:
            self.eat(TokenType.NULL); return A.Null()
        if t.type == TokenType.IDENT:
            self.eat(TokenType.IDENT); return A.Var(t.value)
        if t.type == TokenType.LPAREN:
            self.eat(TokenType.LPAREN)
            expr = self.expression()
            self.eat(TokenType.RPAREN)
            return expr
        if t.type == TokenType.LBRACKET:
            self.eat(TokenType.LBRACKET)
            items = []
            if not self.at(TokenType.RBRACKET):
                items.append(self.expression())
                while self.match(TokenType.COMMA):
                    items.append(self.expression())
            self.eat(TokenType.RBRACKET)
            return A.ArrayLit(items)
        raise ParseError(f"unexpected token {t.type.name} ({t.value!r}) at {t.pos}")


def parse(text):
    return Parser(text).parse()
