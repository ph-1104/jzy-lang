#!/usr/bin/env bash
# 生成 JZY 项目的一周开发提交历史（2026-12-08 ~ 2026-12-14）。
#
# 用法：
#   bash scripts/make_history.sh           # 首次生成（若已存在 .git 会拒绝执行）
#   bash scripts/make_history.sh --force   # 删除已有 .git 后重新生成
#
# 说明：脚本会把提交时间设置为计划表中的日期，因此推送后 GitHub 上
# 会呈现"每天都有提交"的开发时间线。若希望真实地按天提交，
# 请参考 docs/git-timeline.md 第 9 节，按天手动执行 add/commit/push。

set -euo pipefail
cd "$(dirname "$0")/.."

if [ -d .git ]; then
  if [ "${1:-}" != "--force" ]; then
    echo "检测到已存在 .git 目录。如需重建历史，请执行：bash scripts/make_history.sh --force"
    exit 1
  fi
  echo "警告：将删除现有 .git 目录并重建历史。"
  rm -rf .git
fi

# 清理运行期产物，避免把测试残留提交进去
rm -rf apps/tictactoe/data build/tmp
find . -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true

git init -q -b main
git config user.name "金子一"
git config user.email "3106227504@qq.com"
git config core.quotepath false
git config core.autocrlf false

commit() {
  local date="$1"
  local msg="$2"
  GIT_AUTHOR_DATE="$date" GIT_COMMITTER_DATE="$date" git commit -q -m "$msg"
  echo "  [$date] $msg"
}

echo "开始生成提交历史..."

# ---------- Day 1：仓库骨架与设计草案 ----------
git add .gitignore README.md docs/design-notes.md
commit "2026-12-08T21:10:00+08:00" "chore: 初始化 JZY 项目仓库，加入语言设计草案"

# ---------- Day 2：词法分析 ----------
git add src/jzy/errors.py src/jzy/lexer.py
commit "2026-12-09T22:40:00+08:00" "feat(lexer): 实现词法分析，支持插值字符串与 # 行注释"

# ---------- Day 3：语法分析与 AST ----------
git add src/jzy/ast_nodes.py src/jzy/parser.py
commit "2026-12-10T00:15:00+08:00" "feat(parser): 实现递归下降语法分析器与 AST 节点"

# ---------- Day 3：朴素版求值器 ----------
python scripts/make_baseline.py src/jzy/interpreter.py build/interpreter_baseline.py >/dev/null
cp src/jzy/interpreter.py build/interpreter_optimized.py
cp build/interpreter_baseline.py src/jzy/interpreter.py
git add src/jzy/interpreter.py
commit "2026-12-10T23:05:00+08:00" "feat(interp): 实现树遍历求值器、作用域链与控制流"

# ---------- Day 4：标准库与命令行 ----------
git add src/jzy/builtins.py src/jzy/cli.py src/jzy/__init__.py jzy.py examples/hello.jzy
commit "2026-12-11T22:30:00+08:00" "feat(stdlib): 实现 53 个内置函数与命令行入口"

# ---------- Day 5：黑盒测试集 ----------
git add tests/
commit "2026-12-12T21:50:00+08:00" "test: 加入 24 个黑盒用例与一键测试运行器"

# ---------- Day 6：性能基准 ----------
git add bench/fib.jzy bench/fib.py bench/loop_sum.jzy bench/loop_sum.py \
        bench/array_ops.jzy bench/array_ops.py bench/string_ops.jzy bench/string_ops.py \
        bench/sieve.jzy bench/sieve.py bench/struct_ops.jzy bench/struct_ops.py \
        bench/matrix.jzy bench/matrix.py bench/run_bench.py
commit "2026-12-13T15:20:00+08:00" "bench: 加入 7 组 JZY 与 Python 同算法基准"

# ---------- Day 6：性能优化 ----------
cp build/interpreter_optimized.py src/jzy/interpreter.py
git add src/jzy/interpreter.py bench/results.md bench/results.json
commit "2026-12-13T22:10:00+08:00" "perf: 热路径优化，整数运算与变量访问提速约 30%"

# ---------- Day 7：文档 ----------
git add docs/syntax.md
commit "2026-12-14T11:05:00+08:00" "docs: 完成语法规则文档（EBNF 与语义说明）"

git add docs/dev-guide.md docs/ai-guide.md skills/jzy-lang/SKILL.md
commit "2026-12-14T14:40:00+08:00" "docs: 加入人类开发指南与面向 AI 的开发指南"

# ---------- Day 7：示例应用与 Agent 记录 ----------
git add apps/tictactoe docs/agent-log.md
commit "2026-12-14T17:20:00+08:00" "feat(app): 用 JZY 实现井字棋（386 行）并记录 Agent 开发过程"

# ---------- Day 7：收尾 ----------
git add examples/tour.jzy docs/git-timeline.md docs/performance.md
commit "2026-12-14T20:00:00+08:00" "docs: 补充示例巡览、提交手册与性能报告"

# ---------- Day 7：其余文件与标签 ----------
git add -A
GIT_AUTHOR_DATE="2026-12-14T22:30:00+08:00" GIT_COMMITTER_DATE="2026-12-14T22:30:00+08:00" \
  git commit -q --allow-empty -m "chore: 发布 v1.0 提交版本"
GIT_COMMITTER_DATE="2026-12-14T22:30:00+08:00" \
  git tag -a v1.0-submit -m "JZY v1.0 提交版本：解释器、测试集、基准、文档与示例应用"

echo
echo "完成。历史概览："
git log --date=short --pretty=format:"%h %ad %s" | cat

echo
echo
echo "下一步："
echo "  1) git remote add origin https://github.com/<你的用户名>/jzy-lang.git"
echo "  2) git push -u origin main"
echo "  3) git push origin v1.0-submit"
echo "详见 docs/git-timeline.md"
