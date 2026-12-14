# JZY 开发指南（面向 AI / 编程 Agent）

> 目标读者：需要用 JZY 写代码、但没有 JZY 训练数据的编程 Agent。
> 读完本文件应当能**一次写对** 200～500 行的 JZY 程序。
> 语法权威定义见 [syntax.md](syntax.md)，本文只保留"写代码时真正会用到的部分"。

---

## 0. 三个必须先记住的结论

1. **JZY 不是 Python，也不是 JS。** 不要凭"看起来像"去猜语法，逐条对照本文第 2 节。
2. **每条简单语句以 `;` 结尾；`if/while/for/when` 的条件必须写圆括号。**
3. **写完必须运行验证**：`python jzy.py run <文件>`，退出码 0 才算成功。

---

## 1. 30 秒骨架

```jzy
# 注释用 #（不是 //，// 是整除）

struct Player { name, hp, score }        # 结构体：字段单行声明

const MAX_HP = 100;                       # 常量

fn heal(player, amount) {                 # 函数：fn 名字(参数) { }
    player.hp += amount;
    if (player.hp > MAX_HP) { player.hp = MAX_HP; }
    return player.hp;
}

fn main() {
    let p = Player { name: "阿一", hp: 30, score: 0 };   # 字面量必须给全部字段
    let hp = heal(p, 20);
    say("HP = #{hp}");                    # 字符串插值
    say("血量等级: #{when (hp) { 90..=100 => "满", 50..90 => "中", _ => "低" }}");
}

main();
```

运行：

```bash
python jzy.py run my_script.jzy
```

---

## 2. 语法速查（写作时逐条对照）

### 2.1 声明与赋值

```jzy
let x = 1;              # 可变
const K = 10;           # 不可变，重新赋值会报错
x = 2;                  # 赋值
x += 1; x -= 1; x *= 2; x /= 2;   # 复合赋值（/= 结果是 float）
let arr = [1, 2, 3];
arr[0] = 9;             # 数组元素赋值
obj.field = 5;          # 结构体字段赋值
```

### 2.2 运算

| 写法 | 含义 | 注意 |
| --- | --- | --- |
| `+ - *` | 加减乘 | `+` 也可拼接 `str+str`、`arr+arr` |
| `/` | 真除 | **总是返回 float**：`4 / 2` → `2.0` |
| `//` | 整除 | `-7 // 2` → `-4` |
| `%` | 取余 | `-7 % 2` → `1` |
| `== != < <= > >=` | 比较 | 数组/结构体按结构比较 |
| `and or not` | 逻辑 | 短路，返回操作数本身 |
| `..` / `..=` | 区间 | 左闭右开 / 闭区间 |
| `\|>` | 管道 | `x \|> f` 等于 `f(x)`；`x \|> f(a)` 等于 `f(x, a)` |

**没有**三目运算符、`++`、`--`、`&&`、`||`、`!`。

### 2.3 控制流

```jzy
if (n > 0) { } elif (n == 0) { } else { }

while (i < 10) { i += 1; }

for (i in 0..10) { }          # 0..9
for (v in arr) { }            # 遍历数组元素
for (c in "abc") { }          # 逐字符

let found = loop {            # loop 是表达式，break 可以带值
    i += 1;
    if (i * i > 100) { break i; }
};

break;          # 跳出最内层循环
continue;       # 跳过本次迭代
```

`when` 是**表达式**，能出现在任何表达式位置：

```jzy
let text = when (code) {
    200 => "OK",
    400..500 => "客户端错误",
    500..=599 => "服务端错误",
    _ => "未知"
};
```

### 2.4 函数

```jzy
fn add(a, b) { return a + b; }                 # 无标注
fn typed(a: int, b: str) -> int { return a; }   # 可选标注，运行时校验

fn outer() {
    fn inner(x) { return x * 2; }   # 嵌套函数可以，且能形成闭包
    return inner;
}
let f = add;          # 函数是一等值
let g = outer();      # 闭包
```

- 参数个数严格匹配；无 `return` 返回 `nil`。
- **顶层 `fn` / `struct` 会被提升**（可先调用后定义）；函数体内的 `fn` 不提升。
- 没有匿名函数 / lambda，需要传函数时先定义具名函数，再传函数名。

### 2.5 结构体

```jzy
struct Vec { x, y }

let v = Vec { x: 1, y: 2 };   # 必须给全部字段，不能多不能少
say(v.x);
v.x = 3;
say(fields(v));      # ["x", "y"]
say(has(v, "y"));    # true
let w = copy(v);     # 浅拷贝（结构体/数组都是引用类型）
```

### 2.6 异常

```jzy
try {
    let v = int(input_text);
} catch err {
    say("转换失败: " + str(err));     # err 是错误信息字符串
}

throw "自定义错误";                    # 可以抛任意值（字符串/数字/结构体）
```

### 2.7 输入输出

```jzy
say("a", 1, true);        # 多参数用空格分隔，自动换行
say();                    # 空行
eprint("调试信息");        # 输出到 stderr
let line = ask("请输入: ");   # 返回一行（不含换行）；EOF 时返回 nil
```

`ask` 之后一定**先判断 nil 再使用**：

```jzy
let raw = ask("> ");
if (raw == nil) { return; }
raw = trim(raw);
```

---

## 3. 内置函数速查

```jzy
# 类型
type_of(v)  str(v)  int(v)  float(v)  bool(v)  copy(v)

# 数组（push/pop/insert/remove/sort/reverse 原地修改并返回数组本身）
len(a)  push(a, v)  pop(a)  insert(a, i, v)  remove(a, i)
sort(a)  reverse(a)  slice(a, s, e)  sum(a)  contains(a, v)  index_of(a, v)

# 结构体
fields(s)  has(s, "name")

# 字符串
upper(s)  lower(s)  trim(s)  split(s, sep)  join(arr, sep)
substr(s, start[, len])  find(s, sub)  replace(s, a, b)  repeat(s, n)
ord(s)  chr(n)  starts_with(s, p)  ends_with(s, p)

# 数学 / 随机 / 时间
abs  min  max  sqrt  pow  floor  ceil  rand()  rand_int(a, b)  time_ms()

# 文件
read_file(p)  write_file(p, text)  append_file(p, text)  file_exists(p)

# 程序控制
argv()  exit([code])  assert(cond[, msg])  fail(msg)
```

要点：

- `len` 支持 `str` / `arr` / `range`。
- `sort` 要求数组元素全为数字或全为字符串。
- `join(arr, sep)` 会自动把元素转成字符串。
- `slice(a, s, e)` 与 `a[s..e]` 等价（左闭右开）。
- `int("1e3")` 会失败，需 `int(float("1e3"))`。

---

## 4. 高频陷阱（真实踩过的坑）

| # | 错误写法 | 现象 | 正确写法 |
| --- | --- | --- | --- |
| 1 | `if x > 0 { }` | 语法错误 | `if (x > 0) { }` |
| 2 | `let x = 1` | 语法错误（缺分号） | `let x = 1;` |
| 3 | `// 注释` | 被当成整除运算符 | `# 注释` |
| 4 | `"count: " + n` | 运行时错误 | `"count: " + str(n)` |
| 5 | `fn f(fn, x)` | 语法错误（`fn` 是关键字） | `fn f(callback, x)` |
| 6 | `let p = Point { x: 1 };` | 缺少字段报错 | 给全字段 |
| 7 | 用 `[]` 当字典 | 类型错误 | 用结构体，或双数组 |
| 8 | `s[i]` 修改字符串 | 报错 | 字符串不可变，用数组 + `join` |
| 9 | `when` 漏 `_` | 无匹配时报运行时错误 | 补 `_` 兜底 |
| 10 | `ask()` 直接拼字符串 | 输入结束时 `nil` 报错 | 先判 `nil` |
| 11 | 循环里 `text += "x"` 上万次 | 极慢 | `push` 到数组后 `join` |
| 12 | `arr2 = arr1` 后修改 | 两个名字指向同一数组 | 需要副本用 `copy()` |
| 13 | `for (i in 0..n)` 之后再用 `i` | 未定义变量 | 循环前 `let i = 0;` |
| 14 | `n / 2` 当整除 | 得到 `2.5` | 用 `n // 2` |
| 15 | `1 + true` | 类型错误 | 布尔不参与算术 |
| 16 | 函数体内先调用后定义嵌套函数 | 未定义变量 | 把嵌套 `fn` 提到调用之前，或改成顶层函数 |

---

## 5. 程序骨架模板

### 5.1 交互式程序（推荐结构）

```jzy
struct State { rounds, score }

fn new_state() { return State { rounds: 0, score: 0 }; }

fn prompt(text) {
    let raw = ask(text);
    if (raw == nil) { return nil; }
    return trim(raw);
}

fn handle(state, choice) {
    if (choice == "1") {
        state.score += 10;
        say("得分 +10，当前 " + str(state.score));
    } elif (choice == "0") {
        return false;
    } else {
        say("未知选项");
    }
    return true;
}

fn main() {
    let state = new_state();
    let running = true;
    while (running) {
        say("");
        say("1) 得分  0) 退出");
        let choice = prompt("请选择: ");
        if (choice == nil) { break; }
        running = handle(state, choice);
    }
    say("结束，得分 " + str(state.score));
}

main();
```

约定：
- 用 `struct` 承载全局可变状态，显式传参，不依赖隐式全局变量。
- 所有 `ask` 都经过统一的 `prompt()` 包装，处理 `nil` 与 `trim`。
- `main()` 只负责流程，具体逻辑拆成小函数。

### 5.2 纯计算程序

```jzy
fn solve(input) { ... }

let args = argv();
let n = 10;
if (len(args) > 0) { n = int(args[0]); }   # 没有三目运算符，用 if 语句
say(str(solve(n)));
```

---

## 6. 开发流程（Agent 必须遵守）

1. **读**：先读 `skills/jzy-lang/SKILL.md` 或本文，确认语法。
2. **设计**：先确定数据结构（结构体 + 数组），再画函数清单（每个函数一句话职责）。
3. **写**：按"常量 → 结构体 → 小工具函数 → 主逻辑 → `main();`"的顺序写。
4. **语法检查**：`python jzy.py check 文件.jzy`（秒级，先解决语法错误）。
5. **运行**：`python jzy.py run 文件.jzy`，交互式程序用重定向喂输入：
   `python jzy.py run app.jzy < input.txt`。
6. **修**：看错误信息里的行号与调用栈定位；类型错误优先怀疑 `str()` 缺失。
7. **自测**：写 `selftest.py` 或 JZY 测试脚本，覆盖正常流程 + 非法输入 + 退出。

### 6.1 错误信息对照

| 错误信息 | 含义 | 处理 |
| --- | --- | --- |
| `未定义的变量 'x'` | 用了没 `let` 的名字 | 检查拼写、作用域 |
| `'x' 是常量，不能重新赋值` | 给 `const` 赋值 | 改成 `let` |
| `类型不匹配：需要 int，实际是 str` | 函数标注不符 | 转换或改标注 |
| `不能用 '+' 运算 str 和 int` | 隐式转换不存在 | `str(n)` |
| `数组下标越界` | 下标超范围 | 检查长度与切片右端 |
| `when 表达式没有匹配的分支` | 缺 `_` | 补兜底分支 |
| `递归层数超过上限 1200` | 递归没终止 | 检查终止条件 |
| `结构体 X 没有字段 'y'` | 字段名拼错 | 对照 `struct` 声明 |

---

## 7. 提交前自检清单

- [ ] `python jzy.py check <文件>` 无语法错误
- [ ] `python jzy.py run <文件>` 退出码为 0，主要流程跑通
- [ ] 所有 `ask()` 返回值都判断了 `nil`
- [ ] 所有字符串 + 数字的地方都有 `str()`
- [ ] 所有 `when` 都有 `_` 分支
- [ ] 循环体里没有大规模字符串 `+=`
- [ ] 结构体字面量字段齐全
- [ ] 交互式程序在输入提前结束（EOF）时能优雅退出
- [ ] 代码行数 ≥ 需求下限，函数职责单一
- [ ] 关键路径有注释（仅必要处）

---

## 8. 一个完整的参考实现

`apps/tictactoe/main.jzy`（386 行）覆盖了本文件的全部要点：
结构体建模、极小化极大搜索、`when` 分级、`try/catch` 处理输入、
文件持久化战绩、菜单循环、`nil` 安全处理。建议在动手写新程序前先通读一遍。
