#!/usr/bin/env python3
"""JZY 黑盒测试集运行器。

只通过"启动解释器进程 + 比对标准输入输出/退出码"来验证语言实现，
不 import 解释器的任何内部模块，因此是严格意义上的黑盒测试。

用法:
    python tests/run_tests.py            # 运行全部用例
    python tests/run_tests.py -v         # 同时打印每个用例的输出
    python tests/run_tests.py -k loops   # 只运行文件名含 loops 的用例
    python tests/run_tests.py --list     # 列出用例
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = Path(__file__).resolve().parent / "cases"
JZY = ROOT / "jzy.py"

FEATURES = [
    ("基本类型与算术运算", ["01"]),
    ("字符串与插值", ["01", "02"]),
    ("布尔与逻辑运算", ["03"]),
    ("分支与 when 表达式", ["04"]),
    ("循环与跳转语句", ["05"]),
    ("数组与切片", ["06"]),
    ("结构体", ["07"]),
    ("函数 / 闭包 / 递归", ["08"]),
    ("管道运算符", ["09"]),
    ("异常处理", ["10", "22"]),
    ("作用域与常量", ["11"]),
    ("标准输入输出", ["12", "24"]),
    ("文件读写", ["13"]),
    ("include 模块机制", ["14", "23"]),
    ("数学与随机数", ["15", "16"]),
    ("类型系统与转换", ["17"]),
    ("综合算法（排序/查找/矩阵）", ["18"]),
    ("压力与深递归", ["19"]),
    ("错误报告与退出码", ["20", "21", "22", "23"]),
    ("输出格式稳定性", ["24"]),
]


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def parse_spec(path):
    spec = {"exit": 0, "stdout_contains": [], "stderr_contains": []}
    for raw in read_text(path).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if key == "exit":
            spec["exit"] = int(value)
        elif key in ("stdout_contains", "stderr_contains"):
            spec[key].append(value)
    return spec


def run_case(case_path):
    stem = case_path.with_suffix("")
    stdin_data = ""
    if Path(str(stem) + ".stdin").exists():
        stdin_data = read_text(str(stem) + ".stdin")
    args = []
    if Path(str(stem) + ".args").exists():
        args = read_text(str(stem) + ".args").split()

    cmd = [sys.executable, str(JZY), "run", str(case_path)] + args
    started = time.perf_counter()
    proc = subprocess.run(
        cmd, cwd=str(ROOT), input=stdin_data, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=180,
    )
    elapsed = time.perf_counter() - started

    problems = []
    fail_spec_path = Path(str(stem) + ".fail")
    if fail_spec_path.exists():
        spec = parse_spec(fail_spec_path)
        if proc.returncode != spec["exit"]:
            problems.append(f"退出码应为 {spec['exit']}，实际 {proc.returncode}")
        for text in spec["stdout_contains"]:
            if text not in proc.stdout:
                problems.append(f"stdout 中缺少 {text!r}")
        for text in spec["stderr_contains"]:
            if text not in proc.stderr:
                problems.append(f"stderr 中缺少 {text!r}")
    else:
        if proc.returncode != 0:
            problems.append(f"退出码非 0（{proc.returncode}）")
        if "__TEST_OK__" not in proc.stdout:
            problems.append("缺少成功标记 __TEST_OK__")
        expected_path = Path(str(stem) + ".expected")
        if expected_path.exists():
            expected = read_text(expected_path).replace("\r\n", "\n")
            actual = proc.stdout.replace("\r\n", "\n")
            if actual != expected:
                problems.append("stdout 与 .expected 不一致")
                problems.append(diff_snippet(expected, actual))

    asserts = 0
    for line in proc.stdout.splitlines():
        if line.startswith("# 通过断言: "):
            try:
                asserts = int(line.split(":", 1)[1].strip())
            except ValueError:
                asserts = 0
    return {
        "case": case_path.name,
        "ok": not problems,
        "problems": problems,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "elapsed": elapsed,
        "asserts": asserts,
    }


def diff_snippet(expected, actual):
    exp_lines = expected.splitlines()
    act_lines = actual.splitlines()
    for i in range(max(len(exp_lines), len(act_lines))):
        e = exp_lines[i] if i < len(exp_lines) else "<缺少该行>"
        a = act_lines[i] if i < len(act_lines) else "<缺少该行>"
        if e != a:
            return f"第 {i + 1} 行：期望 {e!r}，实际 {a!r}"
    return "内容一致但换行/空白不同"


def collect(pattern):
    cases = []
    for p in sorted(CASES.glob("[0-9][0-9]_*.jzy")):
        if pattern and pattern not in p.name:
            continue
        cases.append(p)
    return cases


def print_coverage(results):
    by_prefix = {}
    for r in results:
        by_prefix[r["case"][:2]] = r
    print("\n功能覆盖矩阵")
    print("-" * 66)
    print(f"{'功能点':<28}{'覆盖用例':<24}{'断言数':>8}")
    print("-" * 66)
    for name, prefixes in FEATURES:
        names = " ".join(p for p in prefixes if p in by_prefix)
        asserts = sum(by_prefix[p]["asserts"] for p in prefixes if p in by_prefix)
        print(f"{name:<28}{names:<24}{asserts:>8}")
    print("-" * 66)


def main():
    parser = argparse.ArgumentParser(description="JZY 黑盒测试运行器")
    parser.add_argument("-v", "--verbose", action="store_true", help="打印每个用例的输出")
    parser.add_argument("-k", dest="pattern", default=None, help="只运行文件名匹配的用例")
    parser.add_argument("--list", action="store_true", help="只列出用例名")
    args = parser.parse_args()

    cases = collect(args.pattern)
    if not cases:
        print("没有匹配的测试用例")
        return 1
    if args.list:
        for c in cases:
            print(c.name)
        return 0

    print(f"JZY 黑盒测试集：共 {len(cases)} 个用例")
    print("=" * 66)
    results = []
    for case in cases:
        result = run_case(case)
        results.append(result)
        status = "PASS" if result["ok"] else "FAIL"
        print(f"[{status}] {result['case']:<28} {result['asserts']:>3} 断言  "
              f"{result['elapsed'] * 1000:>7.1f} ms")
        if not result["ok"]:
            for problem in result["problems"]:
                print(f"       ! {problem}")
            if result["stderr"]:
                for line in result["stderr"].strip().splitlines()[-6:]:
                    print(f"       | {line}")
            if args.verbose and result["stdout"]:
                for line in result["stdout"].strip().splitlines()[-10:]:
                    print(f"       > {line}")
        elif args.verbose and result["stdout"]:
            for line in result["stdout"].strip().splitlines():
                print(f"       > {line}")

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    total_asserts = sum(r["asserts"] for r in results)
    total_time = sum(r["elapsed"] for r in results)
    print_coverage(results)
    print(f"\n用例: {passed} 通过 / {failed} 失败 / 共 {len(results)}")
    print(f"断言: {total_asserts} 个通过")
    print(f"耗时: {total_time:.2f}s")
    if failed:
        print("\n结果: 测试失败")
        return 1
    print("\n结果: 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
