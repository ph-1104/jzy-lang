# JZY 语言语法规则（v1.0）

JZY 是一门为教学与脚本编写设计的解释型通用语言，作者金子一（Jin Zi Yi）。
它吸收了几门成熟语言中好用的部分，同时在一些细节上刻意做出了不同选择，
因此与任何现存语言都不完全相同。

阅读顺序建议：先看「1. 快速印象」，再看「2～9」的正式规则，最后看「10. 与其它语言的差异」。

---

## 1. 快速印象

```jzy
# 计算斐波那契数列，并按成绩分级
struct Pair { first, second }

fn fib(n) {
    if (n < 2) { return n; }
    return fib(n - 1) + fib(n - 2);
}

fn grade(score) {
    return when (score) {
        90..=100 => "A",
        80..90   => "B",
        60..80   => "C",
        _        => "D"
    };
}

let n = 10;
say("fib(#{n}) = #{fib(n)}");
say("95 分属于 #{grade(95)} 档");
say([fib(5), fib(6), fib(7)] |> join(", "));
```

输出：

```
fib(10) = 55
95 分属于 A 档
5, 8, 13
```

---

## 2. 词法规则

### 2.1 源文件与编码

- 源文件扩展名约定为 `.jzy`，使用 UTF-8 编码。
- 语句之间以换行或空格分隔均可，**每条简单语句必须以 `;` 结束**。
- 代码块使用花括号 `{ }`。

### 2.2 注释

```jzy
# 这是行注释，直到行尾（JZY 用 # 而不是 //）

/* 这是块注释，
   可以跨行 */
```

之所以用 `#` 作行注释，是因为 `//` 在 JZY 中表示整数除法。

### 2.3 标识符与关键字

标识符由字母、数字、下划线组成，不能以数字开头，区分大小写。

关键字（不可作为变量名或参数名）：

```
let const fn struct if elif else while for in break continue return
loop when try catch throw include true false nil and or not
```

### 2.4 字面量

| 类型 | 写法 | 说明 |
| --- | --- | --- |
| 整数 | `0` `42` `-7` | 十进制，负号是一元运算符 |
| 浮点 | `3.14` `1.0` `2e3` | 必须带小数点或指数 |
| 字符串 | `"你好"` `"a\tb"` | 双引号，支持转义 |
| 布尔 | `true` `false` | |
| 空值 | `nil` | |
| 数组 | `[1, 2, 3]` `[]` | 元素类型可混合 |
| 区间 | `0..10` `0..=10` | 见 4.4 |

字符串转义序列：`\n` `\t` `\r` `\\` `\"` `\0` `\{`。

### 2.5 字符串插值

双引号字符串内可用 `#{表达式}` 插入任意表达式的值（按 `str()` 规则转成文本），
可以嵌套：

```jzy
let name = "JZY";
say("hello #{name}, 1+1=#{1 + 1}");
say("外层 #{"内层 #{2 * 3}"}");
```

插值中的换行与缩进会被保留，空白敏感的场景建议先算好再拼接。

---

## 3. 类型系统

JZY 是**动态类型**语言，值有类型，变量没有固定类型；同时允许在函数签名上写
**可选的类型标注**，在运行时校验。

| 类型名 | 说明 | 示例 |
| --- | --- | --- |
| `int` | 整数（任意精度） | `42` |
| `float` | 双精度浮点 | `3.14` |
| `str` | 字符串（不可变） | `"abc"` |
| `bool` | 布尔 | `true` |
| `nil` | 空值，只有一个值 `nil` | `nil` |
| `arr` | 数组（可变、引用语义） | `[1, 2]` |
| `range` | 区间迭代对象 | `0..5` |
| `fn` / `builtin` | 函数值 | `fib`、`len` |
| 结构体名 | 用户定义的结构体 | `Point` |

`type_of(x)` 返回上述类型名；结构体返回其结构体名。

### 3.1 真值规则

以下值为假，其余为真：

- `false`、`nil`
- 数字 `0`、`0.0`
- 空字符串 `""`
- 空数组 `[]`

### 3.2 相等规则

- 数字之间按数值比较，`1 == 1.0` 为 `true`；布尔与数字**不**相等（`1 == true` 为 `false`）。
- 字符串按内容比较。
- 数组、结构体按**结构**递归比较（深度相等）。
- `nil` 只与 `nil` 相等。

---

## 4. 表达式

### 4.1 运算符优先级（由低到高）

| 优先级 | 运算符 | 结合性 | 说明 |
| --- | --- | --- | --- |
| 1 | `\|>` | 左 | 管道，把左侧值作为右侧函数的第一个实参 |
| 2 | `or` | 左 | 逻辑或，短路，返回第一个真值 |
| 3 | `and` | 左 | 逻辑与，短路，返回第一个假值 |
| 4 | `not` | 右 | 逻辑非 |
| 5 | `==` `!=` `<` `<=` `>` `>=` | 左 | 比较 |
| 6 | `..` `..=` | 无 | 构造区间 |
| 7 | `+` `-` | 左 | 加、减；`+` 也用于字符串与数组拼接 |
| 8 | `*` `/` `//` `%` | 左 | 乘、真除、整除、取余 |
| 9 | `-`（一元） | 右 | 取负 |
| 10 | `()` `[]` `.` | 左 | 调用、下标、字段 |

`not a == b` 等价于 `not (a == b)`；`1 + 2 |> f` 等价于 `f(1 + 2)`。

### 4.2 算术运算

- `+ - *`：两个数字；`+` 额外支持 `str + str`、`arr + arr`。
- `/`：**总是**返回浮点，`4 / 2` 得 `2.0`。
- `//`：向下取整的整除，`-7 // 2` 得 `-4`。
- `%`：取余，符号跟随除数，`-7 % 2` 得 `1`。
- 除数为 0 时抛出运行时错误（可被 `try` 捕获）。

不同类型之间不做隐式转换：`"a" + 1` 是错误，需要写成 `"a" + str(1)`。

### 4.3 逻辑运算

`and` / `or` 短路求值并返回**操作数本身**，便于写默认值：

```jzy
let name = user_input or "匿名";
let ok = count > 0 and total / count > 10;
```

### 4.4 区间与切片

`a..b` 是左闭右开区间，`a..=b` 是闭区间。区间主要用于：

```jzy
for (i in 0..10) { }        # 0..9
for (i in 0..=10) { }       # 0..10
let mid = arr[1..3];         # 切片，等价于取下标 1、2
let tail = arr[2..len(arr)];
say(len(0..=3));             # 4
```

字符串同样支持区间切片与负下标：`s[-1]` 是最后一个字符。

### 4.5 管道 `|>`

`x |> f` 等价于 `f(x)`；`x |> f(a)` 等价于 `f(x, a)`。可以链式书写：

```jzy
let text = "  Hello World  " |> trim |> lower |> split(" ") |> join("-");
# "hello-world"
```

### 4.6 `when` 表达式

`when` 是表达式而非语句，可以直接参与赋值、返回、拼接。分支按顺序匹配，
模式有三种：字面量、区间、通配符 `_`。**没有命中任何分支会抛运行时错误**。

```jzy
let label = when (code) {
    200 => "OK",
    400..500 => "客户端错误",
    500..=599 => "服务端错误",
    _ => "未知"
};
```

### 4.7 `loop` 表达式

`loop { ... }` 是无条件循环，`break 值` 可以把值带出来：

```jzy
let n = 0;
let first_square_over_100 = loop {
    n += 1;
    if (n * n > 100) { break n; }
};
```

`while` / `for` 中的 `break 值` 也合法，但值会被丢弃（只有 `loop` 会使用它）。

---

## 5. 语句

### 5.1 变量与常量

```jzy
let count = 0;          # 可变绑定
const MAX = 100;        # 常量，重新赋值会报错
count = count + 1;      # 合法
count += 1;             # 复合赋值：+= -= *= /=
```

- 声明必须给初值。
- 内层代码块的同名 `let` 会**遮蔽**外层变量，离开代码块后外层变量恢复。
- 允许遮蔽内置函数名（如 `let sum = 0;`），此时该名字在内层指向新值。

### 5.2 分支

```jzy
if (score >= 90) {
    say("A");
} elif (score >= 60) {
    say("及格");
} else {
    say("不及格");
}
```

条件必须写圆括号，这一规定消除了「`if x {` 中 `x {` 是结构体字面量还是代码块」的歧义。

### 5.3 循环

```jzy
while (i < 10) { i += 1; }              # 条件循环
for (v in [1, 2, 3]) { }                 # 遍历数组
for (c in "abc") { }                     # 遍历字符串（逐字符）
for (i in 0..10) { }                     # 遍历区间
loop { ... }                             # 无限循环，靠 break 退出
```

`for` 循环变量每次迭代都会被赋成当前元素，循环结束后该变量不可见。
`break` 跳出最内层循环，`continue` 跳过本次迭代。

> 实现说明：为了性能，同一个循环体在多次迭代之间复用同一个作用域，
> 因此循环体内创建的闭包捕获的是该变量的**最终值**。

### 5.4 函数

```jzy
fn add(a, b) { return a + b; }

fn typed(a: int, b: int) -> int { return a + b; }   # 可选类型标注

fn greet(name) {
    if (name == nil) { return "你好，陌生人"; }
    return "你好，" + name;
}
```

- 无 `return` 的函数返回 `nil`。
- 参数个数必须严格匹配，否则报错。
- 参数按值传递；数组与结构体是引用类型，函数内修改会影响调用方。
- 类型标注在调用时校验：`int`、`float`（接受 int）、`str`、`bool`、`arr`、`any`。
- **顶层的 `fn` 与 `struct` 声明会被提升**，可以先调用后定义；函数体内嵌套定义的函数不提升。
- 同名函数后定义覆盖前定义。
- 函数是一等值：可以赋给变量、作为参数、作为返回值，从而支持闭包与高阶函数。

### 5.5 结构体

```jzy
struct Point { x, y }

let p = Point { x: 1, y: 2 };
say(p.x);          # 1
p.x = 10;          # 字段可写
say(p);            # Point{x: 10, y: 2}
```

- 字段名与顺序由 `struct` 声明固定；构造时必须给出**全部**字段、不能多也不能少。
- 结构体是引用类型，赋值不复制；需要副本时用 `copy(p)`。
- `fields(p)` 返回字段名数组，`has(p, "x")` 判断字段是否存在。

### 5.6 异常处理

```jzy
try {
    let v = 10 / 0;
} catch err {
    say("出错：" + str(err));
}
```

- `throw 表达式;` 抛出任意值；`catch` 绑定抛出的原值（字符串、数字、结构体都可以）。
- 内置函数与解释器自身的错误（除零、越界、类型不匹配……）以**错误信息字符串**的形式被捕获。
- 未被捕获的异常会让进程以退出码 1 结束，并向 stderr 打印错误位置与调用栈。
- `try` 里的 `return` / `break` / `continue` 行为与不在 `try` 中一致。

### 5.7 模块（include）

```jzy
include "lib/utils.jzy";
include "../lib/mathx.jzy";
```

- 路径**相对于当前文件所在目录**解析，也可以用绝对路径。
- 被包含文件的内容在**解析阶段**原地展开，与主文件共享同一个全局作用域。
- 同一个文件被包含两次会展开两次（函数会被重新定义，后者覆盖前者）。
- 检测循环引用，出现时报告语法错误。

---

## 6. 输入输出

JZY 没有 `print` 关键字，用内置函数 `say`：

```jzy
say("hello");
say("x =", 10, true);       # 多个参数以空格分隔
say();                       # 空行
```

输入用 `ask`（返回一行文本，输入结束返回 `nil`）：

```jzy
let name = ask("你的名字: ");
let age = int(ask("你的年龄: "));   # ask 返回字符串，需要显式转换
```

`eprint(...)` 输出到标准错误，便于把日志与正常输出分开。

---

## 7. 内置函数（标准库）

数组类函数**原地修改并返回数组本身**，因此可以直接用于管道。

| 分类 | 函数 |
| --- | --- |
| 输入输出 | `say(...)` `eprint(...)` `ask([提示])` |
| 类型与转换 | `type_of(v)` `str(v)` `int(v)` `float(v)` `bool(v)` |
| 长度与容器 | `len(v)` `push(arr, v)` `pop(arr)` `insert(arr, i, v)` `remove(arr, i)` `copy(v)` `slice(v, start, end)` `sum(arr)` `contains(coll, v)` `index_of(coll, v)` `sort(arr)` `reverse(arr)` |
| 结构体 | `fields(s)` `has(s, name)` |
| 字符串 | `upper(s)` `lower(s)` `trim(s)` `split(s, sep)` `join(arr, sep)` `substr(s, start [, len])` `find(s, sub)` `replace(s, a, b)` `repeat(s, n)` `ord(s)` `chr(n)` `starts_with(s, p)` `ends_with(s, p)` |
| 数学 | `abs(x)` `min(a, b)` `max(a, b)` `sqrt(x)` `pow(a, b)` `floor(x)` `ceil(x)` |
| 随机与时间 | `rand()` `rand_int(a, b)` `time_ms()` |
| 文件 | `read_file(path)` `write_file(path, text)` `append_file(path, text)` `file_exists(path)` |
| 程序控制 | `argv()` `exit([code])` `assert(cond [, msg])` `fail(msg)` |

`assert` / `fail` 属于测试辅助函数：失败时向 stderr 打印信息并以退出码 1 结束进程。

---

## 8. 完整文法（EBNF）

```ebnf
program        ::= statement*
statement      ::= letStmt | assignStmt | exprStmt | ifStmt | whileStmt
                 | forStmt | loopStmt | fnDecl | structDecl | tryStmt
                 | throwStmt | returnStmt | breakStmt | continueStmt | includeStmt

letStmt        ::= ("let" | "const") IDENT "=" expr ";"
assignStmt     ::= lvalue ("=" | "+=" | "-=" | "*=" | "/=") expr ";"
lvalue         ::= IDENT | postfix "[" expr "]" | postfix "." IDENT
exprStmt       ::= expr ";"
ifStmt         ::= "if" "(" expr ")" block ("elif" "(" expr ")" block)* ("else" block)?
whileStmt      ::= "while" "(" expr ")" block
forStmt        ::= "for" "(" IDENT "in" expr ")" block
loopStmt       ::= "loop" block
fnDecl         ::= "fn" IDENT "(" [param ("," param)*] ")" ["->" type] block
param          ::= IDENT [":" type]
structDecl     ::= "struct" IDENT "{" IDENT ("," IDENT)* [","] "}"
tryStmt        ::= "try" block "catch" IDENT block
throwStmt      ::= "throw" expr ";"
returnStmt     ::= "return" [expr] ";"
breakStmt      ::= "break" [expr] ";"
continueStmt   ::= "continue" ";"
includeStmt    ::= "include" STRING ";"
block          ::= "{" statement* "}"

expr           ::= pipe
pipe           ::= orExpr ("|>" postfix)*
orExpr         ::= andExpr ("or" andExpr)*
andExpr        ::= notExpr ("and" notExpr)*
notExpr        ::= "not" notExpr | comparison
comparison     ::= rangeExpr (("==" | "!=" | "<" | "<=" | ">" | ">=") rangeExpr)*
rangeExpr      ::= additive ((".." | "..=") additive)?
additive       ::= multiplicative (("+" | "-") multiplicative)*
multiplicative ::= unary (("*" | "/" | "//" | "%") unary)*
unary          ::= "-" unary | postfix
postfix        ::= primary ("(" [args] ")" | "[" expr "]" | "." IDENT)*
primary        ::= INT | FLOAT | STRING | "true" | "false" | "nil"
                 | IDENT | IDENT "{" fieldInit ("," fieldInit)* "}"
                 | "(" expr ")" | "[" [expr ("," expr)*] "]"
                 | whenExpr | "loop" block
fieldInit      ::= IDENT ":" expr
args           ::= expr ("," expr)*
whenExpr       ::= "when" "(" expr ")" "{" arm ("," arm)* [","] "}"
arm            ::= pattern "=>" expr
pattern        ::= "_" | literal | literal (".." | "..=") literal
```

---

## 9. 运行与退出码

```
python jzy.py run script.jzy [参数...]   # 运行，参数可用 argv() 取得
python jzy.py check script.jzy           # 只检查语法
python jzy.py repl                       # 交互式解释器
```

| 退出码 | 含义 |
| --- | --- |
| 0 | 正常结束 |
| 1 | 运行时错误或未捕获异常（含 `exit(1)`） |
| 2 | 语法错误、include 错误、命令行用法错误 |

错误信息格式：

```
[JZY 运行时错误] 第 12 行: 除数为 0
  调用栈（由内向外）:
    在 divide 中，第 2 行
    在 main 中，第 12 行
```

---

## 10. 与其它语言的差异（设计取舍）

| 方面 | JZY 的选择 | 与谁不同 |
| --- | --- | --- |
| 输出 | `say(...)` 而非 `print` | Python/Ruby 用 `print`/`puts` |
| 行注释 | `#`，块注释 `/* */`；`//` 是整除 | C 系语言 `//` 是注释 |
| 语句结束 | 必须写 `;` | Python/JS(ASI) 不需要 |
| 条件 | `if (...)` 强制圆括号 | Rust/Swift 不写圆括号 |
| 多分支 | `when (x) { 1 => ..., 0..9 => ..., _ => ... }` 是**表达式** | switch/case 多为语句 |
| 区间 | `..` 左闭右开，`..=` 闭区间，可用于 for、切片 | Python 用 `range()`；Ruby 用 `..`/`...` |
| 管道 | `x \|> f` / `x \|> f(a)` | Elixir/F# 有，但语法与语义细节不同 |
| 循环取值 | `loop { break v; }` 作为表达式 | Rust 类似，但 JZY 的 `break` 在其它循环也可带值 |
| 类型标注 | 函数签名上可选，运行期校验，编译期不检查 | TypeScript/Python 类型注解不做运行校验 |
| 结构体 | `struct P { x, y }` + 字面量 `P { x: 1, y: 2 }`，字段名与顺序固定 | Go 结构体字面量允许省略字段 |
| 模块 | `include "file.jzy"` 文本级展开，共享全局作用域 | C 的 `#include` 类似，但没有宏与头文件保护 |
| 内置库 | 小写函数式（`upper`、`push`），容器函数原地修改并返回自身 | 大多数语言用方法调用 `s.upper()` |

这些取舍共同构成了 JZY 的风格：**语法上更"显式"（分号、括号），
语义上更"表达式化"（when、loop、管道），标准库更"函数式"。**
