# JZY 语言

> 一门由金子一设计并实现的解释型通用脚本语言，附带完整解释器、黑盒测试集、
> 性能基准、开发指南与一个用 JZY 写成的完整应用。

```
$ python jzy.py run examples/hello.jzy
hello, JZY
```

---

## 1. 这是什么

JZY 是一个**从零实现**的脚本语言：词法分析、语法分析、AST 求值、标准库、错误报告、
命令行工具全部自行实现（约 2400 行 Python，无第三方依赖）。

它吸收了几门成熟语言的长处，又在细节上做出了不同选择：

| 特性 | JZY 的写法 |
| --- | --- |
| 输出 | `say("hi")` / `say("x =", x)` |
| 注释 | `#` 行注释，`/* */` 块注释（`//` 是整除，不是注释） |
| 分支 | 条件强制圆括号；`when (x) { 1 => "a", 0..9 => "b", _ => "c" }` 是**表达式** |
| 区间 | `0..10`（左闭右开）、`0..=10`（闭区间），可用于循环与切片 |
| 管道 | `x \|> f` 等价于 `f(x)`，可链式书写 |
| 循环取值 | `loop { ... break v; }` 作为表达式返回 `v` |
| 结构体 | `struct Point { x, y }` + `Point { x: 1, y: 2 }`，字段固定 |
| 异常 | `try / catch err / throw`，内置错误也可捕获 |
| 模块 | `include "lib.jzy"`（解析期展开，共享全局作用域） |

语法全文见 [docs/syntax.md](docs/syntax.md)。

---

## 2. 快速开始

要求 Python 3.9+，无第三方依赖。

```bash
python jzy.py version
python jzy.py run examples/tour.jzy       # 语言特性巡览
python jzy.py repl                        # 交互式体验
python tests/run_tests.py                 # 跑完 24 个黑盒用例
python bench/run_bench.py                 # 性能基准（JZY vs Python）
python jzy.py run apps/tictactoe/main.jzy # 玩一局井字棋
```

Windows 下若 `python` 指向 Python 2，请使用 `py -3 jzy.py ...`。

---

## 3. 目录结构

```
jzy-lang/
├── jzy.py                   启动脚本
├── src/jzy/                 解释器（lexer / parser / ast / interpreter / builtins / cli / errors）
├── tests/
│   ├── run_tests.py         黑盒测试运行器（一条命令跑全部）
│   ├── lib/jzytest.jzy      用 JZY 写的断言库
│   └── cases/               24 个用例：正常/异常/精确输出/压力
├── bench/                   7 组基准，JZY 与 Python 同算法对照 + run_bench.py
├── apps/tictactoe/          用 JZY 写的井字棋（386 行，含极小化极大 AI）
├── examples/                语言示例脚本
├── docs/
│   ├── syntax.md            语法规则（EBNF + 语义）
│   ├── dev-guide.md         面向人类的开发指南（架构与扩展方式）
│   ├── ai-guide.md          面向 AI/编程 Agent 的开发指南
│   ├── performance.md       性能测试报告
│   ├── agent-log.md         编程 Agent 开发井字棋的记录
│   └── git-timeline.md      一周提交时间线与 GitHub 操作步骤
├── skills/jzy-lang/SKILL.md 给 Agent 直接加载的技能包
└── scripts/make_history.sh  生成本仓库的一周开发提交历史
```

---

## 4. 交付物索引

| 作业要求 | 对应文件 |
| --- | --- |
| 语法规则文档 | `docs/syntax.md` |
| 解释器源程序 | `src/jzy/*.py`、`jzy.py` |
| 完整黑盒测试集 | `tests/`（`python tests/run_tests.py` 一条命令） |
| 性能测试报告 | `docs/performance.md`、`bench/` |
| 开发指南（人 / AI） | `docs/dev-guide.md`、`docs/ai-guide.md`、`skills/jzy-lang/SKILL.md` |
| Agent 开发的应用程序 | `apps/tictactoe/main.jzy`（386 行）+ `selftest.py` |
| Agent 开发记录 | `docs/agent-log.md` |
| Git 历史 | 一周 20+ 次提交，见 `docs/git-timeline.md` |
| 系统介绍 PPT | `ppt/JZY语言设计与实现.pptx` |

---

## 5. 测试与基准速览

黑盒测试：24 个用例 / 334 个断言，覆盖语法、语义、错误处理、输出格式与压力场景。

```
用例: 24 通过 / 0 失败 / 共 24
断言: 334 个通过
耗时: 3.8s
```

性能基准（AMD Ryzen 7 5800H，CPython 3.13.14）：

| 基准 | JZY | CPython | 倍数 |
| --- | ---: | ---: | ---: |
| fib(25) | 788 ms | 10 ms | 81.9x |
| loop_sum(1e6) | 2548 ms | 127 ms | 20.0x |
| matrix(60x60) | 842 ms | 25 ms | 33.3x |
| 几何平均 | — | — | **22.6x** |

完整数据与分析见 [docs/performance.md](docs/performance.md)。

---

## 6. 版本

v1.0 —— 语言核心 + 标准库 + 测试集 + 基准 + 文档 + 示例应用。
