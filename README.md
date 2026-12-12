# minilang

> A tiny programming language built from scratch in pure Python — lexer, recursive-descent parser, AST and a tree-walking interpreter with closures.

`minilang` 是一个**从零实现的玩具解释器**。它不依赖任何第三方库，完整实现了「源码 → 词法分析 → 语法分析 → AST → 解释执行」这条编译前端流水线。它既是一个能真正跑起来（支持递归、闭包、循环）的语言，也是学习解释器原理的绝佳教学项目——每一层都可以单独导入、测试、打印。

## 特性

- **词法分析器**：手写 Tokenizer，支持数字、字符串（含转义）、标识符、关键字、双字符运算符、行注释。
- **递归下降解析器**：运算符优先级完整（赋值 → or → and → 比较 → 加减 → 乘除 → 一元 → 后缀调用/索引）。
- **AST**：每个语法节点都是 `dataclass`，可 `ast` 命令打印成树。
- **树遍历解释器**：词法作用域（Environment 链）、闭包、递归、循环控制（break/continue）、返回值信号。
- **数组与内置函数**：`print / len / range / push / pop / type / str / int / float / abs`。
- **工具链**：`run` 执行文件、`repl` 交互式、`ast` 打印语法树、`demo` 运行示例。

## 语言速览

```js
// 变量
let x = 10;
var name = "minilang";

// 算术与逻辑
print(1 + 2 * 3);          // 7
print(10 % 3);             // 1
print(1 < 2 and 3 > 2);    // true

// 条件
if (x > 5) { print("big"); } else { print("small"); }

// 循环
let sum = 0;
for (i in range(1, 5)) { sum = sum + i; }   // 1+2+3+4
while (x > 0) { x = x - 1; }

// 函数与递归
fun fib(n) {
    if (n < 2) { return n; }
    return fib(n - 1) + fib(n - 2);
}
print(fib(10));            // 55

// 闭包
fun makeCounter() {
    let count = 0;
    fun inc() { count = count + 1; return count; }
    return inc;
}
let c = makeCounter();
print(c()); print(c());    // 1 2

// 数组
let a = [1, 2, 3];
push(a, 4);
print(len(a));             // 4
print(a[2]);               // 3
```

## 快速开始

```bash
# 直接运行示例
python -m minilang.cli demo fibonacci
python -m minilang.cli demo fizzbuzz

# 查看所有内置示例
python -m minilang.cli examples

# 执行自己的源文件
python -m minilang.cli run program.ml

# 打印某段代码的 AST
python -m minilang.cli ast program.ml

# 交互式 REPL
python -m minilang.cli repl
```

也可以作为库嵌入：

```python
from minilang import Interpreter

interp = Interpreter()
interp.run("let x = 5; print(x * 2);")   # 10
interp.eval("2 + 3 * 4")                 # 14
```

捕获输出：

```python
out = []
interp = Interpreter(output=out.append)
interp.run("print('a'); print('b');")
assert out == ["a", "b"]
```

## 架构

```
source
  │
  ▼
lexer.py      tokenize(text) -> [Token(TokenType, value, pos)]
  │
  ▼
parser.py     Parser(text).parse() -> Block (AST)
  │           递归下降，逐级下降：or → and → equality → comparison
  │           → additive → multiplicative → unary → postfix → primary
  ▼
ast_nodes.py  Number / String / Binary / Call / If / While / FunDecl ...
  │
  ▼
interpreter.py  Interpreter.run() -> 执行 AST
               Environment 链提供词法作用域与闭包
               ReturnSignal / BreakSignal / ContinueSignal 控制流
```

关键设计点：

- **控制流用异常信号实现**：`return` / `break` / `continue` 分别抛出专用异常，在合适的调用层捕获，避免层层返回状态标记。
- **闭包捕获定义环境**：函数对象保存定义时的 `Environment`，调用时以其为父创建新作用域，因此内部函数能访问并修改外层变量（见 `makeCounter`）。
- **`print` 返回值**：为了让 `print(expr)` 可用在表达式位置，builtin 会返回其参数值。

## 测试

```bash
python -m unittest discover -s tests
```

25 项测试覆盖词法、语法、解释器各层：运算优先级、变量、比较逻辑、if/while/for、函数、递归、闭包、数组、字符串索引、break/continue、内置函数、错误处理和输出捕获。

## 为什么做这个项目

解释器是计算机科学里最能体现「把抽象语法变成可执行语义」的练手项目：它同时考察数据结构（AST、作用域链）、控制流（异常信号、调用栈）和语言设计（优先级、闭包）。这个项目从词法分析到闭包实现都是手写的，面试时可以逐层展开讲清楚每一行代码的作用。

## License

MIT
