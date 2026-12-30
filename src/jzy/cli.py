"""JZY 命令行入口。"""

import sys

from .errors import JzySyntaxError, JzyRuntimeError, JzyExit
from .parser import parse_file, parse_source
from .interpreter import Interpreter
from .ast_nodes import to_display, Program

VERSION = "1.0.0"

USAGE = f"""JZY 语言解释器 v{VERSION}

用法:
  python jzy.py run <文件.jzy> [参数...]   运行脚本
  python jzy.py check <文件.jzy>           只做语法检查
  python jzy.py repl                       交互式解释器
  python jzy.py version                    显示版本

示例:
  python jzy.py run tests/cases/01_basics.jzy
  python jzy.py run apps/tictactoe/main.jzy
"""


def _prepare_io():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def run_file(path, script_args):
    program = parse_file(path)
    interp = Interpreter(argv=script_args)
    interp.filename = path
    try:
        interp.run(program)
    except JzyExit as e:
        return e.code
    return 0


def check_file(path):
    parse_file(path)
    print(f"语法检查通过: {path}")
    return 0


def repl():
    interp = Interpreter()
    interp.filename = "<repl>"
    print(f"JZY 交互式解释器 v{VERSION}（输入 exit() 或 Ctrl+C 退出）")
    buf = []
    while True:
        prompt = "... " if buf else "jzy> "
        try:
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not buf and line.strip() in ("exit()", "quit", "exit"):
            return 0
        buf.append(line)
        src = "\n".join(buf)
        try:
            program = parse_source(src, "<repl>")
        except JzySyntaxError as e:
            if "没有闭合" in e.message or "文件结尾" in e.message:
                continue
            print(e.render())
            buf = []
            continue
        buf = []
        try:
            for stmt in program.statements:
                if type(stmt).__name__ == "ExprStmt":
                    print(to_display(interp.eval(stmt.expr, interp.globals)))
                else:
                    interp.exec_stmts([stmt], interp.globals)
        except JzyRuntimeError as e:
            print(e.render())
        except JzyExit as e:
            if e.code:
                return e.code


def main(argv=None):
    _prepare_io()
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(USAGE)
        return 0
    cmd = argv[0]
    if cmd in ("-h", "--help", "help"):
        print(USAGE)
        return 0
    if cmd in ("-v", "--version", "version"):
        print(f"JZY {VERSION}")
        return 0
    if cmd == "repl":
        return repl()
    if cmd == "check":
        if len(argv) < 2:
            print("用法: python jzy.py check <文件.jzy>")
            return 2
        try:
            return check_file(argv[1])
        except JzySyntaxError as e:
            print(e.render())
            return 2
    if cmd == "run":
        if len(argv) < 2:
            print("用法: python jzy.py run <文件.jzy> [参数...]")
            return 2
        path = argv[1]
        args = argv[2:]
    elif cmd.endswith(".jzy"):
        path = cmd
        args = argv[1:]
    else:
        print(f"未知命令: {cmd}\n")
        print(USAGE)
        return 2

    try:
        return run_file(path, args)
    except FileNotFoundError:
        print(f"[JZY] 找不到文件: {path}", file=sys.stderr)
        return 2
    except JzySyntaxError as e:
        print(e.render(), file=sys.stderr)
        return 2
    except JzyRuntimeError as e:
        print(e.render(), file=sys.stderr)
        return 1
    except JzyExit as e:
        return e.code
    except RecursionError:
        print("[JZY 运行时错误] 递归过深，超出解释器栈限制", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
