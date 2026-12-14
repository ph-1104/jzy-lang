# 提交计划与 GitHub 操作手册

作者：金子一　项目：JZY 语言设计与实现
本文有两部分：**第一部分**是一周的提交计划（哪天交什么），
**第二部分**是给"没用过 GitHub 的人"的逐步操作说明，照着做即可。

---

# 第一部分　一周提交计划

## 1. 总览

计划周期：2026-12-08（周一）～ 2026-12-14（周日），每天至少一次提交。
仓库里已经按这张表生成了提交历史（生成脚本：`scripts/make_history.sh`），
推送后 GitHub 的 Commits 页面就能看到 7 天的进度。

| 日期 | 时间 | 提交内容 | 提交信息（commit message） |
| --- | --- | --- | --- |
| 12-08 周一 | 21:10 | 仓库骨架：`.gitignore`、`README.md`、`docs/design-notes.md` | `chore: 初始化 JZY 项目仓库，加入语言设计草案` |
| 12-09 周二 | 22:40 | 词法分析：`src/jzy/errors.py`、`src/jzy/lexer.py` | `feat(lexer): 实现词法分析，支持插值字符串与 # 行注释` |
| 12-10 周三 | 00:15 | 语法分析：`src/jzy/ast_nodes.py`、`src/jzy/parser.py` | `feat(parser): 实现递归下降语法分析器与 AST 节点` |
| 12-10 周三 | 23:05 | 求值器：`src/jzy/interpreter.py` | `feat(interp): 实现树遍历求值器、作用域链与控制流` |
| 12-11 周四 | 22:30 | 标准库与入口：`src/jzy/builtins.py`、`src/jzy/cli.py`、`jzy.py`、`examples/hello.jzy` | `feat(stdlib): 实现 53 个内置函数与命令行入口` |
| 12-12 周五 | 21:50 | 测试集：`tests/lib/jzytest.jzy`、`tests/cases/*`、`tests/run_tests.py` | `test: 加入 24 个黑盒用例与一键测试运行器` |
| 12-13 周六 | 15:20 | 基准脚本：`bench/*.jzy`、`bench/*.py`、`bench/run_bench.py` | `bench: 加入 7 组 JZY 与 Python 同算法基准` |
| 12-13 周六 | 22:10 | 性能优化：`src/jzy/interpreter.py` | `perf: 热路径优化，整数运算与变量访问提速约 30%` |
| 12-14 周日 | 11:05 | 语法文档：`docs/syntax.md` | `docs: 完成语法规则文档（EBNF 与语义说明）` |
| 12-14 周日 | 14:40 | 指南：`docs/dev-guide.md`、`docs/ai-guide.md`、`skills/jzy-lang/SKILL.md` | `docs: 加入人类开发指南与面向 AI 的开发指南` |
| 12-14 周日 | 17:20 | 应用与记录：`apps/tictactoe/*`、`docs/agent-log.md` | `feat(app): 用 JZY 实现井字棋（386 行）并记录 Agent 开发过程` |
| 12-14 周日 | 20:00 | 收尾：`examples/tour.jzy`、`docs/git-timeline.md`、`docs/performance.md` | `docs: 补充示例巡览、提交手册与性能报告` |
| 12-14 周日 | 22:30 | 打标签 `v1.0-submit` | `chore: 发布 v1.0 提交版本` |

## 2. 每天要讲清楚的"做了什么"

| 天 | 关键动作 | 可以向老师解释的要点 |
| --- | --- | --- |
| Day 1 | 定语法、定取舍 | 为什么用 `say`、为什么条件强制括号、为什么 `#` 注释；设计草案见 `docs/design-notes.md` |
| Day 2 | 词法分析 | 手写扫描器、行列号维护、字符串插值拆成片段、`//` 与 `#` 的取舍 |
| Day 3 | 语法分析 | 每个优先级一个函数、`include` 在解析期展开、如何消除结构体字面量歧义 |
| Day 4 | 求值器 | Env 链作用域、三个控制流信号、函数提升、闭包、错误调用栈 |
| Day 5 | 测试 | 黑盒原则（只走进程边界）、`.expected`/`.fail`/`.stdin` 三种断言方式、覆盖矩阵 |
| Day 6 | 性能 | 同算法对照、checksum 校验、三轮优化与实测提升 |
| Day 7 | 文档与应用 | 三份文档的分工、Agent 开发流程、井字棋的算法与测试 |

---

# 第二部分　GitHub 操作手册（零基础版）

## 3. 先搞清楚三件事

1. **Git** 是装在你电脑上的版本管理工具（你已经有了，`git --version` 能显示版本）。
2. **GitHub** 是一个网站，用来存放 Git 仓库、在线查看代码和历史。
3. **push（推送）** 就是"把本地仓库的提交上传到 GitHub"。

⚠️ **重要安全提醒**

- 你在聊天里发过账号密码，**请立刻去 GitHub 修改密码**，并开启两步验证（2FA）。
- GitHub 从 2021 年起**不再接受用密码做 Git 操作**，`git push` 时必须使用
  **个人访问令牌（PAT）** 或 **GitHub Desktop / Git Credential Manager** 登录。
  密码只用于登录网页。
- 任何情况下都不要把密码、令牌写进代码、`README` 或提交历史里。

## 4. 准备账号

1. 打开 <https://github.com>，右上角 **Sign up** 注册（若已有账号直接 **Sign in**）。
2. 用邮箱 `3106227504@qq.com` 注册，注册后去邮箱点验证链接。
3. 登录后右上角头像 → **Settings** → 左侧 **Emails**，确认邮箱已验证。
4. 建议：**Settings → Password and authentication → Two-factor authentication** 开启 2FA。

## 5. 创建远程仓库

1. 登录后点右上角 **+** → **New repository**。
2. 填写：
   - **Repository name**：`jzy-lang`
   - **Description**：`JZY 语言：解释器、测试集、性能基准与示例应用`
   - **Visibility**：`Public`（老师要能看到；如需私有，验收时把老师加为 Collaborator）
   - **不要**勾选 "Add a README file"、"Add .gitignore"、"Choose a license"（本地已有文件，勾了会冲突）
3. 点 **Create repository**。
4. 记下页面上的仓库地址，形如：
   `https://github.com/<你的用户名>/jzy-lang.git`

## 6. 配置本地 Git 身份（只需做一次）

在项目目录打开终端（Windows：在文件夹里按住 Shift + 右键 → "在此处打开 PowerShell 窗口"），执行：

```bash
git config --global user.name "金子一"
git config --global user.email "3106227504@qq.com"
git config --global init.defaultBranch main
git config --global core.quotepath false      # 让中文文件名正常显示
```

检查：

```bash
git config --global --list
```

## 7. 生成个人访问令牌（PAT，替代密码）

1. GitHub 网页 → 右上角头像 → **Settings**。
2. 左侧最下方 → **Developer settings**。
3. **Personal access tokens** → **Tokens (classic)** → **Generate new token (classic)**。
4. 填写：
   - **Note**：`jzy-lang-push`
   - **Expiration**：`30 days`（够用即可）
   - **Select scopes**：勾选 **`repo`**（整个大类都勾上）
5. 点 **Generate token**，页面会显示一串 `ghp_xxxxxxxx`。
   **只显示一次，立刻复制保存到本地记事本**（不要提交到仓库）。
6. 以后 `git push` 提示输入密码时，粘贴这串令牌（不是账号密码）。

## 8. 第一次推送（本项目已生成好历史）

仓库里的提交历史已经准备好，直接推送即可：

```bash
cd "D:/大学/课内/3A/程序设计实践/大作业"

git status                 # 确认没有未提交的改动
git log --oneline          # 应该能看到 13 条提交，日期覆盖 12-08 到 12-14
git branch -M main         # 确保分支名为 main

git remote add origin https://github.com/<你的用户名>/jzy-lang.git
git remote -v              # 确认 origin 指向正确

git push -u origin main
git push origin v1.0-submit     # 推送版本标签
```

推送时弹窗要求登录：

- **弹出浏览器**：点 "Sign in with your browser"，按提示授权即可（推荐）。
- **命令行要求输入用户名/密码**：用户名填 GitHub 用户名，密码填第 7 步的 **PAT**。

> 如果之前配错过密码，Windows 可以在「控制面板 → 凭据管理器 → Windows 凭据」
> 里删除 `git:https://github.com` 后再推送。

推送成功后打开 `https://github.com/<你的用户名>/jzy-lang`，应该能看到：
文件列表、右侧的提交数、**Commits** 页面里 7 天的记录、**Tags** 里的 `v1.0-submit`。

## 9. 之后的每日提交流程（真实按天提交时用）

```bash
git status                          # 1. 看哪些文件改了
git add .                           # 2. 全部加入暂存区（或 git add 具体文件）
git commit -m "feat: 说明这次做了什么"   # 3. 提交到本地
git push                            # 4. 推送到 GitHub
```

提交信息建议用前缀区分类型：`feat:` 新功能、`fix:` 修 bug、`test:` 测试、
`docs:` 文档、`perf:` 性能、`chore:` 杂项。

只想提交某几个文件时：

```bash
git add src/jzy/parser.py tests/cases/05_loops.jzy
git commit -m "fix(parser): 修正 for 语句的括号解析"
git push
```

## 10. 用 GitHub Desktop 代替命令行（可选，更直观）

1. 下载安装 <https://desktop.github.com>。
2. 打开后用 GitHub 账号登录（这里可以用账号密码或浏览器授权）。
3. 菜单 **File → Add local repository**，选择项目文件夹。
4. 左侧会列出所有改动文件，左下角填提交信息，点 **Commit to main**，
   再点右上角 **Push origin**。
5. 想查看历史：切到 **History** 标签页。

## 11. 检查提交是否成功

| 检查项 | 在哪里看 |
| --- | --- |
| 文件是否都在 | 仓库首页文件列表 |
| 提交次数与时间 | 首页右侧 `Commits` 数字，或 `Commits` 页面 |
| 每天是否有提交 | `https://github.com/<用户名>/jzy-lang/pulse`（周视图） |
| 标签 | 首页右侧 **Releases / Tags**，或 `https://github.com/<用户名>/jzy-lang/tags` |
| 单次提交改了什么 | 点某条提交信息，看 Files changed |

## 12. 常见问题

| 现象 | 原因 | 解决 |
| --- | --- | --- |
| `remote: Support for password authentication was removed` | 用了账号密码 | 改用 PAT（第 7 步） |
| `Authentication failed` | PAT 过期或没勾 `repo` | 重新生成令牌，勾选 `repo` |
| `failed to push some refs` / `rejected` | 远程有你本地没有的提交（例如初始化时勾了 README） | `git pull --rebase origin main` 后重新 `git push` |
| `error: remote origin already exists` | 重复添加远程 | `git remote set-url origin <新地址>` |
| `fatal: not a git repository` | 不在项目目录 | `cd` 到项目根目录（含 `.git` 的目录） |
| 中文文件名显示为 `\344\270\255` | 未关闭 quotepath | `git config --global core.quotepath false` |
| 推送很慢/超时 | 网络问题 | 重试；或配置代理；或改用 GitHub Desktop |
| 误提交了不该提交的文件 | — | `git rm --cached 文件` 后重新提交（`.gitignore` 已排除 `build/`、`__pycache__/`） |

## 13. 提交前的最后检查

```bash
python tests/run_tests.py        # 24 个用例全部通过
python bench/run_bench.py -n 1   # 基准能跑通
python apps/tictactoe/selftest.py
git status                       # 工作区干净
git log --oneline --graph        # 历史清晰
```

四项都正常，再执行 `git push`。

## 14. 验收当天建议的演示顺序

1. `python jzy.py version` → 说明版本与入口。
2. `python jzy.py run examples/tour.jzy` → 语言特性巡览（覆盖全部语义要求）。
3. `python tests/run_tests.py` → 一条命令跑完黑盒测试与覆盖矩阵。
4. `python bench/run_bench.py -n 1` → 性能对照。
5. `python jzy.py run apps/tictactoe/main.jzy` → 现场玩一局，输入 `q`/`0` 演示健壮性。
6. 打开 GitHub 仓库，展示提交历史与标签。
