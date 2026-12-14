# JZY 开发指南（面向人类开发者）

本文档说明 JZY 解释器的内部结构、如何扩展它、以及如何用 JZY 写可靠的脚本。
纯语言语法请见 [syntax.md](syntax.md)；给 AI/编程 Agent 的精简版请见
[ai-guide.md](ai-guide.md) 与 [../skills/jzy-lang/SKILL.md](../skills/jzy-lang/SKILL.md)。

---

## 1. 环境与快速开始

要求：Python 3.9 及以上（开发与测试使用 3.13），无第三方依赖。

```bash
git clone <repo-url> jzy-lang
cd jzy-lang

python jzy.py version                       # 查看版本
python jzy.py run tests/cases/01_basics.jzy # 运行一个脚本
python jzy.py repl                          # 交互式实验
python tests/run_tests.py                   # 一条命令跑完所有黑盒测试
python bench/run_bench.py                   # 性能基准
python apps/tictactoe/selftest.py           # 应用自测
```

Windows 用户如果 `python` 不是 3.x，请改用 `py -3 jzy.py ...`。

---

## 2. 目录结构

```
.
├── jzy.py                   # 启动脚本（把 src 加入 sys.path 后调用 jzy.cli.main）
├── src/jzy/                 # 解释器实现（约 1900 行 Python）
│   ├── lexer.py             # 词法分析：源码 -> Token 流
│   ├── parser.py            # 语法分析：Token -> AST（含 include 展开）
│   ├── ast_nodes.py         # AST 节点定义 + 运行时值（结构体/环境/函数/真值/相等）
│   ├── interpreter.py       # 树遍历求值器 + 控制流信号
│   ├── builtins.py          # 内置函数（标准库）
│   ├── errors.py            # 错误类型与错误信息渲染
│   └── cli.py               # 命令行入口（run/check/repl/version）
├── tests/
│   ├── run_tests.py         # 黑盒测试运行器
│   ├── lib/jzytest.jzy      # 用 JZY 写的断言库
│   └── cases/*.jzy          # 24 个测试用例（含 .stdin/.expected/.fail）
├── bench/                   # 7 组基准：JZY 与 Python 同算法对照
├── apps/tictactoe/          # 用 JZY 写的井字棋（380 行）
├── docs/                    # 语法、开发指南、AI 指南、性能报告、Agent 记录
├── skills/jzy-lang/         # 给 Agent 使用的技能包
└── scripts/make_history.sh  # 生成一周开发历史的 Git 脚本
```

---

## 3. 解释器架构

```
源码 .jzy
   │  lexer.py    字符扫描，处理注释/字符串插值/数字
   ▼
Token 流
   │  parser.py   递归下降 + 优先级爬升，include 在解析期展开
   ▼
AST（ast_nodes.py 里的节点对象）
   │  interpreter.py  按节点类型查表分派，用 Env 链管理作用域
   ▼
执行结果 / 异常 / 退出码
```

### 3.1 词法分析（lexer.py）

- 手写字符扫描器，逐字符推进并维护 `line`/`col`，所有 Token 都带位置信息。
- 字符串被扫描成「片段列表」：`("lit", "文本")` 或 `("expr", 源码, 行, 列)`，
  插值表达式在求值阶段才解析（带缓存），因此插值里可以写任意表达式。
- `#` 行注释在跳空白阶段处理；`//` 因被整数除法占用，不参与注释。

### 3.2 语法分析（parser.py）

- 每个优先级一个函数（`or_expr` → `and_expr` → ... → `primary`），
  自下而上返回 AST，代码与文法一一对应，便于对照 [syntax.md](syntax.md) 的 EBNF。
- 语句解析中识别 `include`，交给 `Loader` 读文件、递归解析并**原地拼接语句列表**；
  `Loader.stack` 负责循环引用检测。
- 条件统一要求圆括号，使得 `Point { x: 1 }` 这种结构体字面量不会与代码块冲突。

### 3.3 求值（interpreter.py）

- 用「类型 → 处理函数」的字典分派（`_EXPR_DISPATCH` / `_STMT_DISPATCH`），
  比长串 `isinstance` 更快，也更容易扩展。
- 作用域是 `Env` 链：`vars` 字典 + `consts` 集合 + `parent`。
  查找/赋值都是沿链走，命中即返回。
- 控制流用三个内部异常实现：`ReturnSignal`、`BreakSignal`、`ContinueSignal`，
  它们不是错误，不会被 `try/catch` 捕获。
- 用户级异常统一是 `JzyRuntimeError`，其中 `payload` 保存 `throw` 的原始值；
  `catch` 绑定 `payload`（解释器错误则绑定错误信息字符串）。
- 打印与读取分别走 `it.out` / `it.inp`，便于测试时注入内存流。

### 3.4 关键语义决定

| 问题 | 决定 | 原因 |
| --- | --- | --- |
| 数组/结构体传参 | 引用语义 | 与 Python/JS 一致，便于原地修改容器 |
| 循环体作用域 | 多次迭代复用 | 减少 `Env` 分配，是性能热点之一 |
| 顶层 fn/struct | 提升（先收集再执行） | 支持互递归与"先调用后定义" |
| `/` 的结果 | 总是 float | 避免"整除还是真除"的心智负担 |
| 整数与浮点混合 | 自动提升为 float | 常规做法 |
| 字符串 + 数字 | 报错 | 强制显式 `str()`，避免隐式转换带来的歧义 |

---

## 4. 如何扩展 JZY

### 4.1 添加一个内置函数（最常见的需求）

以新增 `clamp(x, lo, hi)` 为例，三步：

1. 在 `src/jzy/builtins.py` 里写实现，签名统一为 `(args, it, line)`：

   ```python
   def b_clamp(args, it, line):
       x = _need_num(args, 0, it, line, "clamp")
       lo = _need_num(args, 1, it, line, "clamp")
       hi = _need_num(args, 2, it, line, "clamp")
       if lo > hi:
           it.rt_error("clamp 的下界不能大于上界", line)
       return max(lo, min(hi, x))
   ```

2. 在文件末尾的 `BUILTINS` 表里登记，参数是 `(函数, 最少参数, 最多参数)`：

   ```python
   "clamp": (b_clamp, 3, 3),
   ```

3. 在 `tests/cases/` 里加断言，并在 `docs/syntax.md` 的内置函数表中补一行。

内置函数不需要注册到任何模块，`install_builtins()` 会自动遍历 `BUILTINS`。
参数检查统一用 `_need_num/_need_int/_need_str/_need_arr/_need_struct` 这五个辅助函数，
错误信息就会自动带上「第几个参数、期望什么、实际是什么」。

### 4.2 添加一条新语句或新运算符

以新增 `repeat n { ... }` 语句为例：

1. `ast_nodes.py`：定义节点类，只放数据（`__init__` 里存字段，`line` 用于报错）。
2. `lexer.py`：如果是关键字，加入 `KEYWORDS`；如果是符号，把多字符运算符放进
   `OPERATORS` 的**靠前**位置（长的必须排在短的前面，例如 `..=` 在 `..` 之前）。
3. `parser.py`：在 `statement()` 里分支解析，或在对应优先级函数里插入运算符；
   注意把左结合写成 `while`，右结合写成递归。
4. `interpreter.py`：实现 `@_stmt(XxxStmt)` 或 `@_expr(XxxExpr)` 处理函数。
5. 加测试用例，更新 `docs/syntax.md` 的文法与说明。

### 4.3 添加一个新类型

需要在 `ast_nodes.py` 的 `type_name()` / `to_display()` / `to_repr()` / `jzy_equal()` /
`truthy()` 五处登记，然后在使用它的内置函数里做类型检查。
如果新类型要参与运算，还要扩展 `binary_op()`。

---

## 5. 用 JZY 写脚本的实用建议

1. **先想数据形状**：需要固定字段就用 `struct`，需要变长就用数组。
   结构体数组是 JZY 最常用的组合（见 `apps/tictactoe/main.jzy`）。
2. **把 `when` 用在纯映射上**：状态机、成绩分级、命令分派都很适合。
3. **善用管道**：`text |> trim |> lower |> split(" ")` 比嵌套调用可读得多。
4. **循环里避免反复 `len()` 与字符串拼接**：JZY 是树遍历解释器，字符串 `+`
   每次都会复制；大文本请 `push` 到数组后 `join`。
5. **错误处理只包住可能失败的那一句**：`try` 的范围越小，`catch` 越容易写对。
6. **交互式脚本要处理 `nil`**：`ask()` 在输入结束时返回 `nil`，
   直接拼接会类型报错，先判断再转换（参考 `apps/tictactoe/main.jzy` 的 `prompt`）。
7. **写完先 `check` 再 `run`**：`python jzy.py check file.jzy` 只做语法检查，比跑一遍快。

### 5.1 代码风格约定

- 缩进 4 个空格；语句一律以 `;` 结尾。
- 常量用 `const` 且全大写（`const MAX_SIZE = 10;`）。
- 函数名用下划线小写（`best_move`），结构体名用大驼峰（`GameState`）。
- 一个函数只做一件事，超过 40 行考虑拆分。
- 注释用 `#`，写在段落上方，解释"为什么"而不是"是什么"。

---

## 6. 调试技巧

| 现象 | 排查方向 |
| --- | --- |
| `未定义的变量 'x'` | 是否漏了 `let`；是否在代码块外使用了块内变量 |
| `类型不匹配` | 函数标注与实际参数不符；`int/float` 混用 |
| `数组下标越界` | 下标从 0 开始；切片右端是开区间 |
| `when 表达式没有匹配的分支` | 补一个 `_` 兜底 |
| 递归层数超过上限 | 检查终止条件；上限 1200 层 |
| 输出乱码 | 源文件必须是 UTF-8；Windows 终端建议 `chcp 65001` |

交互式排查：

```bash
python jzy.py repl
jzy> let a = [1, 2, 3];
jzy> a |> sum
6
```

REPL 会打印每个表达式语句的值，适合边写边试。

---

## 7. 测试与性能

- **黑盒测试**：`python tests/run_tests.py`。运行器只通过子进程调用解释器，
  比对退出码、stdout（可与 `.expected` 逐字节比对）、stderr 关键字，
  因此不会因为内部重构而误报。
- 新增用例：在 `tests/cases/` 放 `NN_name.jzy`，`include "../lib/jzytest.jzy";`
  后用 `expect_eq` 等断言，末尾调用 `test_summary();`。
  需要标准输入就加同名 `.stdin`；需要精确输出就加 `.expected`；
  需要验证错误行为就用 `.fail`（写 `exit:` 与 `stderr_contains:`）。
- **性能基准**：`python bench/run_bench.py`，结果写入 `bench/results.md`。
  新增基准时，JZY 与 Python 两份脚本必须**算法完全一致**，并输出相同的 `CHECKSUM`。

---

## 8. 已知限制

1. 无编译期类型检查，类型标注只在运行时校验。
2. 无垃圾回收压力测试，深层递归受解释器栈限制（默认 1200 层）。
3. 无并发/异步；无模块命名空间，`include` 是文本级展开。
4. 树遍历实现，相比 CPython 慢约 20 倍（详见 `docs/performance.md`），
   适合教学与中小型脚本，不适合计算密集型任务。
5. 字符串不可变，大文本拼接需用数组 + `join`。
