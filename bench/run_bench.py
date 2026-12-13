#!/usr/bin/env python3
"""JZY 性能基准测试运行器。

对每个基准，分别用 JZY 解释器与 CPython 运行"同一算法"的实现，
取 3 次运行的最小值作为结果，并校验两边计算出的 CHECKSUM 一致，
以保证比较的是等价的工作量。

用法:
    python bench/run_bench.py            # 运行全部基准
    python bench/run_bench.py -n 5       # 每个基准重复 5 次
    python bench/run_bench.py -k fib     # 只跑名字含 fib 的基准
"""

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = Path(__file__).resolve().parent

BENCHES = [
    {
        "name": "fib(25)",
        "jzy": "fib.jzy",
        "py": "fib.py",
        "args": ["25"],
        "unit": "242785 次函数调用",
        "desc": "递归斐波那契，考察函数调用与整数运算",
    },
    {
        "name": "loop_sum(1e6)",
        "jzy": "loop_sum.jzy",
        "py": "loop_sum.py",
        "args": ["1000000"],
        "unit": "100 万次 while 迭代",
        "desc": "while 循环 + 取模 + 累加，考察语句分派开销",
    },
    {
        "name": "array_ops(1e5)",
        "jzy": "array_ops.jzy",
        "py": "array_ops.py",
        "args": ["100000"],
        "unit": "10 万元素构建 + 遍历 + 排序 2000 元素",
        "desc": "数组 push/遍历/内置 sort",
    },
    {
        "name": "string_ops(5e3)",
        "jzy": "string_ops.jzy",
        "py": "string_ops.py",
        "args": ["5000"],
        "unit": "5000 轮拼接 + 切分/替换/查找",
        "desc": "字符串拼接与标准库函数",
    },
    {
        "name": "sieve(1e5)",
        "jzy": "sieve.jzy",
        "py": "sieve.py",
        "args": ["100000"],
        "unit": "10 万以内素数筛",
        "desc": "嵌套 while + 数组下标读写",
    },
    {
        "name": "struct_ops(5e4)",
        "jzy": "struct_ops.jzy",
        "py": "struct_ops.py",
        "args": ["50000"],
        "unit": "5 万个结构体创建 + 字段读写",
        "desc": "结构体构造与字段访问",
    },
    {
        "name": "matrix(60x60)",
        "jzy": "matrix.jzy",
        "py": "matrix.py",
        "args": ["60"],
        "unit": "21.6 万次乘加",
        "desc": "二维数组 + 三层嵌套循环",
    },
]


def run_once(kind, spec, repeat):
    args = spec["args"]
    if kind == "jzy":
        cmd = [sys.executable, str(ROOT / "jzy.py"), "run", str(BENCH / spec["jzy"])] + args
    else:
        cmd = [sys.executable, str(BENCH / spec["py"])] + args
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=600)
    wall = (time.perf_counter() - started) * 1000
    if proc.returncode != 0:
        raise RuntimeError(f"{spec['name']} 运行失败: {proc.stderr}")
    checksum = None
    inner_ms = None
    for line in proc.stdout.splitlines():
        if line.startswith("CHECKSUM="):
            checksum = line.split("=", 1)[1].strip()
        elif line.startswith("TIME_MS="):
            inner_ms = float(line.split("=", 1)[1])
    return checksum, inner_ms, wall


def bench_one(spec, repeats):
    jzy_runs = [run_once("jzy", spec, i) for i in range(repeats)]
    py_runs = [run_once("py", spec, i) for i in range(repeats)]
    checksums = {r[0] for r in jzy_runs + py_runs}
    if len(checksums) != 1:
        raise RuntimeError(f"{spec['name']} 两边结果不一致: {checksums}")
    jzy_ms = min(r[1] for r in jzy_runs)
    py_ms = min(r[1] for r in py_runs)
    jzy_wall = min(r[2] for r in jzy_runs)
    py_wall = min(r[2] for r in py_runs)
    return {
        "name": spec["name"],
        "desc": spec["desc"],
        "unit": spec["unit"],
        "checksum": checksums.pop(),
        "jzy_ms": jzy_ms,
        "py_ms": py_ms,
        "jzy_wall_ms": jzy_wall,
        "py_wall_ms": py_wall,
        "ratio": jzy_ms / py_ms if py_ms else float("inf"),
    }


def main():
    parser = argparse.ArgumentParser(description="JZY 性能基准")
    parser.add_argument("-n", "--repeats", type=int, default=3)
    parser.add_argument("-k", dest="pattern", default=None)
    parser.add_argument("--json", default=str(BENCH / "results.json"))
    args = parser.parse_args()

    specs = [s for s in BENCHES if not args.pattern or args.pattern in s["name"]]
    results = []
    print(f"JZY 性能基准（每个基准运行 {args.repeats} 次取最小值）")
    print("=" * 78)
    for spec in specs:
        r = bench_one(spec, args.repeats)
        results.append(r)
        print(f"{r['name']:<16} JZY {r['jzy_ms']:>9.1f} ms | "
              f"Python {r['py_ms']:>8.1f} ms | 慢 {r['ratio']:>5.1f}x | "
              f"checksum={r['checksum']}")

    ratios = [r["ratio"] for r in results]
    geo = math.exp(sum(math.log(x) for x in ratios) / len(ratios))
    total_jzy = sum(r["jzy_ms"] for r in results)
    total_py = sum(r["py_ms"] for r in results)
    print("-" * 78)
    print(f"总耗时  JZY {total_jzy:.1f} ms | Python {total_py:.1f} ms | "
          f"合计慢 {total_jzy / total_py:.1f}x")
    print(f"几何平均倍数: {geo:.1f}x")

    table = ["| 基准 | 工作量 | JZY (ms) | CPython (ms) | 倍数 |",
             "| --- | --- | ---: | ---: | ---: |"]
    for r in results:
        table.append(f"| {r['name']} | {r['unit']} | {r['jzy_ms']:.0f} | "
                     f"{r['py_ms']:.0f} | {r['ratio']:.1f}x |")
    table.append(f"| **几何平均** | - | - | - | **{geo:.1f}x** |")
    markdown = "\n".join(table)

    out = {"repeats": args.repeats, "results": results,
           "geometric_mean": geo, "table": markdown}
    with open(args.json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    md_path = BENCH / "results.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# JZY 性能基准结果（自动生成）\n\n")
        f.write(markdown + "\n")
    print(f"\n结果已写入 {args.json} 与 {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
