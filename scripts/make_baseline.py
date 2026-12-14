#!/usr/bin/env python3
"""从优化后的解释器还原出"第 4 天"的朴素版本，用于构造真实的性能优化提交。

用法：
    python scripts/make_baseline.py <优化版 interpreter.py> <输出文件>
"""

import sys

IDENT_FAST = '''@_expr(A.Ident)
def _ident(self, node, env):
    name = node.name
    while env is not None:
        values = env.vars
        if name in values:
            return values[name]
        env = env.parent
    self.rt_error(f"未定义的变量 '{name}'", node.line)'''

IDENT_SLOW = '''@_expr(A.Ident)
def _ident(self, node, env):
    return env.lookup(node.name, node.line, self)'''

BINARY_FAST = '''    left = ev(node.left, env)
    right = ev(node.right, env)
    # 整数运算快路径：避免通用类型分派的开销
    if type(left) is int and type(right) is int:
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        if op == ">=":
            return left >= right
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if right == 0:
            self.rt_error("除数为 0", node.line)
        if op == "//":
            return left // right
        if op == "%":
            return left % right
        if op == "/":
            return left / right
    return binary_op(self, op, left, right, node.line)'''

BINARY_SLOW = '''    left = self.eval(node.left, env)
    right = self.eval(node.right, env)
    return binary_op(self, op, left, right, node.line)'''

ASSIGN_FAST = '''    if isinstance(target, A.Ident):
        name = target.name
        scope = env
        while scope is not None:
            values = scope.vars
            if name in values:
                if name in scope.consts:
                    self.rt_error(f"'{name}' 是常量，不能重新赋值", stmt.line)
                values[name] = value
                return
            scope = scope.parent
        self.rt_error(f"未定义的变量 '{name}'，请先用 let 声明", stmt.line)'''

ASSIGN_SLOW = '''    if isinstance(target, A.Ident):
        env.assign(target.name, value, stmt.line, self)'''

LET_FAST = '''    value = self.eval(stmt.expr, env)
    env.vars[stmt.name] = value
    if stmt.const:
        env.consts.add(stmt.name)
    else:
        env.consts.discard(stmt.name)'''

LET_SLOW = '''    value = self.eval(stmt.expr, env)
    env.define(stmt.name, value, stmt.const)'''

PAIRS = [
    (IDENT_FAST, IDENT_SLOW, "Ident 内联查找"),
    (BINARY_FAST, BINARY_SLOW, "整数运算快路径"),
    (ASSIGN_FAST, ASSIGN_SLOW, "赋值内联"),
    (LET_FAST, LET_SLOW, "let 内联"),
    ('    for cond, body in stmt.branches:\n        if self.eval(cond, env):',
     '    for cond, body in stmt.branches:\n        if truthy(self.eval(cond, env)):', "if 真值判断"),
    ('    evaluate = self.eval\n    while evaluate(cond, env):',
     '    while truthy(self.eval(cond, env)):', "while 真值判断"),
    ('    if node.op == "not":\n        return not value',
     '    if node.op == "not":\n        return not truthy(value)', "not 真值判断"),
]


def main():
    src_path, out_path = sys.argv[1], sys.argv[2]
    with open(src_path, "r", encoding="utf-8") as f:
        text = f.read()
    for fast, slow, name in PAIRS:
        if fast not in text:
            raise SystemExit(f"无法还原：{name} 的代码片段没有找到")
        text = text.replace(fast, slow)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"已生成朴素版本: {out_path}")


if __name__ == "__main__":
    main()
