#!/usr/bin/env python3
"""井字棋应用的自动化冒烟测试：脚本化输入，检查关键输出与退出码。"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = Path(__file__).resolve().parent / "main.jzy"

CASES = [
    {
        "name": "人机对战一局后退出",
        "stdin": "1\n5\n1\n9\n7\n0\n",
        "expect": ["主菜单", "电脑思考中", "战绩", "再见"],
    },
    {
        "name": "查看战绩后退出",
        "stdin": "4\n\n0\n",
        "expect": ["战绩", "再见"],
    },
    {
        "name": "切换难度",
        "stdin": "3\n1\n0\n",
        "expect": ["可选难度", "当前 easy", "再见"],
    },
    {
        "name": "非法菜单项",
        "stdin": "9\n0\n",
        "expect": ["无法识别的选项", "再见"],
    },
    {
        "name": "AI 自我对弈",
        "stdin": "2\n0\n",
        "expect": ["方难度", "落子于第", "any:方获胜|平局"],
    },
]


def run(case):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "jzy.py"), "run", str(APP)],
        cwd=str(ROOT), input=case["stdin"], capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    problems = []
    if proc.returncode != 0:
        problems.append(f"退出码 {proc.returncode}")
    for text in case["expect"]:
        if text.startswith("any:"):
            options = text[4:].split("|")
            if not any(opt in proc.stdout for opt in options):
                problems.append(f"输出缺少 {' 或 '.join(repr(o) for o in options)}")
        elif text not in proc.stdout:
            problems.append(f"输出缺少 {text!r}")
    return problems, proc


def main():
    failures = 0
    for case in CASES:
        problems, proc = run(case)
        if problems:
            failures += 1
            print(f"[FAIL] {case['name']}: {'; '.join(problems)}")
            print(proc.stdout[-800:])
            print(proc.stderr[-400:])
        else:
            print(f"[PASS] {case['name']}")
    print(f"\n共 {len(CASES)} 个场景，失败 {failures} 个")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
