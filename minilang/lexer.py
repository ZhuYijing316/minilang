"""Tokenizer for minilang."""
from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    NUMBER = auto(); STRING = auto(); IDENT = auto()
    PLUS = auto(); MINUS = auto(); STAR = auto(); SLASH = auto(); PERCENT = auto()
    EQ = auto(); NEQ = auto(); LT = auto(); GT = auto(); LE = auto(); GE = auto()
    ASSIGN = auto()
    AND = auto(); OR = auto(); NOT = auto()
    LPAREN = auto(); RPAREN = auto(); LBRACE = auto(); RBRACE = auto()
    LBRACKET = auto(); RBRACKET = auto(); COMMA = auto(); SEMI = auto()
    DOT = auto()
    IF = auto(); ELSE = auto(); WHILE = auto(); FOR = auto(); IN = auto()
    FUN = auto(); RETURN = auto(); BREAK = auto(); CONTINUE = auto()
    TRUE = auto(); FALSE = auto(); NULL = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: object
    pos: int

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r})"


KEYWORDS = {
    "if": TokenType.IF, "else": TokenType.ELSE, "while": TokenType.WHILE,
    "for": TokenType.FOR, "in": TokenType.IN, "fun": TokenType.FUN,
    "return": TokenType.RETURN, "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE, "true": TokenType.TRUE,
    "false": TokenType.FALSE, "null": TokenType.NULL,
    "and": TokenType.AND, "or": TokenType.OR, "not": TokenType.NOT,
}
TWO_CHAR = {"==": TokenType.EQ, "!=": TokenType.NEQ, "<=": TokenType.LE,
            ">=": TokenType.GE}
ONE_CHAR = {
    "+": TokenType.PLUS, "-": TokenType.MINUS, "*": TokenType.STAR,
    "/": TokenType.SLASH, "%": TokenType.PERCENT, "<": TokenType.LT,
    ">": TokenType.GT, "=": TokenType.ASSIGN, "(": TokenType.LPAREN,
    ")": TokenType.RPAREN, "{": TokenType.LBRACE, "}": TokenType.RBRACE,
    "[": TokenType.LBRACKET, "]": TokenType.RBRACKET, ",": TokenType.COMMA,
    ";": TokenType.SEMI, ".": TokenType.DOT,
}


class LexError(ValueError):
    pass


def tokenize(text):
    tokens = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c.isdigit():
            j = i + 1
            while j < n and (text[j].isdigit() or text[j] == "."):
                j += 1
            raw = text[i:j]
            value = float(raw) if "." in raw else int(raw)
            tokens.append(Token(TokenType.NUMBER, value, i))
            i = j
            continue
        if c.isalpha() or c == "_":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            ttype = KEYWORDS.get(word, TokenType.IDENT)
            tokens.append(Token(ttype, word, i))
            i = j
            continue
        if c in "\"'":
            quote = c
            j = i + 1
            buf = []
            while j < n:
                if text[j] == "\\" and j + 1 < n:
                    nxt = text[j + 1]
                    buf.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
                    j += 2
                elif text[j] == quote:
                    break
                else:
                    buf.append(text[j])
                    j += 1
            if j >= n:
                raise LexError(f"unterminated string at {i}")
            tokens.append(Token(TokenType.STRING, "".join(buf), i))
            i = j + 1
            continue
        pair = text[i:i + 2]
        if pair in TWO_CHAR:
            tokens.append(Token(TWO_CHAR[pair], pair, i))
            i += 2
            continue
        if c in ONE_CHAR:
            tokens.append(Token(ONE_CHAR[c], c, i))
            i += 1
            continue
        raise LexError(f"unexpected character {c!r} at {i}")
    tokens.append(Token(TokenType.EOF, None, n))
    return tokens
