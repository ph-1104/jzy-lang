---
name: jzy-lang
description: 使用 JZY 语言（作者自研的解释型脚本语言）编写、修改、调试程序。当任务要求产出 .jzy 文件、阅读 JZY 源码、或在本仓库内用 JZY 实现功能（脚本、游戏、工具、算法、测试）时使用。包含语法速查、内置函数表、常见陷阱与验证命令。
version: 1.0.0
tags: [language, interpreter, scripting, jzy]
---

# JZY 语言开发技能

JZY 是一门动态类型的解释型脚本语言，扩展名 `.jzy`，由本仓库的 Python 解释器执行。
它在语法上**与 Python / JavaScript / C 都不同**，必须按本技能规则书写，不要凭相似性猜测。

完整语法：`docs/syntax.md`；更详细的中文指南：`docs/ai-guide.md`。

## 一、五条铁律

1. 每条简单语句以 `;` 结尾。
2. `if` / `elif` / `while` / `for` / `when` 的条件必须写圆括号：`if (x > 0) { }`。
3. 注释用 `#`（`//` 是整除运算），块注释 `/* */`。
4. 不做隐式类型转换：字符串拼数字必须 `str(n)`；`/` 总是返回 float，整除用 `//`。
5. 写完必须验证：`python jzy.py check <file>`，再 `python jzy.py run <file>`，退出码 0 才算通过。

## 二、语法骨架

```jzy
struct Item { name, price }          # 结构体
const TAX = 0.1;                     # 常量
let items = [];                      # 变量（数组）

fn total(list) {                     # 函数
    let sum_price = 0.0;
    for (it in list) { sum_price += it.price; }
    return sum_price;
}

fn label(price) {                     # when 是表达式
    return when (price) {
        0 => "免费",
        0..10 => "便宜",
        10..=100 => "适中",
        _ => "昂贵"
    };
}

fn main() {
    let a = Item { name: "书", price: 30 };   # 字面量必须给全部字段
    push(items, a);
    say("合计: #{total(items)}");             # 字符串插值
    say("分类: #{label(a.price)}");           # 管道也可用: a.price |> label
}

main();
```

## 三、内置函数（全量）

```
say eprint ask | type_of str int float bool copy
len push pop insert remove sort reverse slice sum contains index_of
fields has | upper lower trim split join substr find replace repeat ord chr
starts_with ends_with | abs min max sqrt pow floor ceil | rand rand_int time_ms
read_file write_file append_file file_exists | argv exit assert fail
```

- `push/pop/insert/remove/sort/reverse` 原地修改并返回数组本身，可用于管道。
- `ask()` 在输入结束时返回 `nil`，必须先判断再使用。
- `len` 支持 str / arr / range；`sort` 要求元素同为数字或同为字符串。

## 四、控制流

```jzy
if (n > 0) { } elif (n == 0) { } else { }
while (i < n) { i += 1; }
for (i in 0..n) { }        # 左闭右开
for (i in 0..=n) { }       # 闭区间
for (v in arr) { }         # 遍历元素
for (c in "abc") { }       # 遍历字符
let v = loop { i += 1; if (i > 9) { break i; } };   # loop 可带出值
break; continue;
```

## 五、异常

```jzy
try {
    let n = int(text);
} catch err {                 # err 为错误信息字符串；throw 的原值也可
    say("失败: " + str(err));
}
throw "自定义错误";
```

## 六、必避的坑

| 错误 | 正确 |
| --- | --- |
| `if x { }` | `if (x) { }` |
| `let a = 1` | `let a = 1;` |
| `// 注释` | `# 注释` |
| `"n=" + n` | `"n=" + str(n)` |
| `fn f(fn, x)` | 参数不能用关键字：`fn f(cb, x)` |
| `Point { x: 1 }`（少字段） | 给全部字段 |
| 把 `[]` 当字典 | 用 `struct` |
| `when` 无 `_` | 补 `_` 兜底 |
| 循环内 `s += "x"` 上万次 | 数组 `push` + `join` |
| `a2 = a1` 后改 `a2` | 需要副本用 `copy(a1)` |
| `n / 2` 期望整除 | `n // 2` |
| 三目 `a ? b : c` | 用 `when (cond) { true => b, _ => c }` 或 `if` 语句 |

## 七、验证流程（必须执行）

```bash
python jzy.py check path/to/app.jzy     # 1. 语法
python jzy.py run path/to/app.jzy       # 2. 运行
python jzy.py run path/to/app.jzy < input.txt   # 3. 交互程序用重定向喂输入
python tests/run_tests.py               # 4. 改动解释器后跑全量回归
```

判断标准：语法检查输出「语法检查通过」，运行退出码 0；
出现 `[JZY 运行时错误]` 时按行号与调用栈定位。

## 八、写作规范

- 用 `struct` 建模实体，用数组 + 结构体表达集合。
- 所有输入都通过统一的 `prompt()` 包装（`trim` + `nil` 判断）。
- `main()` 只编排流程，业务拆成 ≤40 行的小函数。
- 常量全大写，函数名小写下划线，结构体名大驼峰。
- 只在必要处写注释（段落级"为什么"），不写逐行解释。
