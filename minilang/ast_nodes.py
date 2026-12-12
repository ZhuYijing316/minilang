"""AST node dataclasses."""
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Node:
    pass


@dataclass
class Number(Node):
    value: Any


@dataclass
class String(Node):
    value: str


@dataclass
class Bool(Node):
    value: bool


@dataclass
class Null(Node):
    pass


@dataclass
class Var(Node):
    name: str


@dataclass
class Unary(Node):
    op: str
    operand: Node


@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node


@dataclass
class Assign(Node):
    name: str
    value: Node


@dataclass
class Call(Node):
    callee: Node
    args: list = field(default_factory=list)


@dataclass
class Index(Node):
    target: Node
    index: Node


@dataclass
class ArrayLit(Node):
    items: list = field(default_factory=list)


@dataclass
class ExprStmt(Node):
    expr: Node


@dataclass
class VarDecl(Node):
    name: str
    value: Optional[Node] = None


@dataclass
class Block(Node):
    statements: list = field(default_factory=list)


@dataclass
class If(Node):
    condition: Node
    then_branch: Node
    else_branch: Optional[Node] = None


@dataclass
class While(Node):
    condition: Node
    body: Node


@dataclass
class For(Node):
    var: str
    iterable: Node
    body: Node


@dataclass
class FunDecl(Node):
    name: str
    params: list
    body: Block


@dataclass
class Return(Node):
    value: Optional[Node] = None


@dataclass
class Break(Node):
    pass


@dataclass
class Continue(Node):
    pass
