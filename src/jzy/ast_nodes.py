"""JZY 的运行时数据表示与 AST 节点。

每个节点自带 eval/interp 方法，解释器只负责调度与作用域管理。
"""

from .errors import (
    JzyRuntimeError, ReturnSignal, BreakSignal, ContinueSignal,
)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def type_name(v):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "str"
    if isinstance(v, list):
        return "arr"
    if isinstance(v, JzyStruct):
        return v.type_name
    if isinstance(v, StructType):
        return "struct-type"
    if isinstance(v, JzyFunction):
        return "fn"
    if isinstance(v, Builtin):
        return "builtin"
    if isinstance(v, JzyRange):
        return "range"
    return "unknown"


def to_display(v):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, str):
        return v
    return to_repr(v)


def to_repr(v):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(v, list):
        return "[" + ", ".join(to_repr(x) for x in v) + "]"
    if isinstance(v, JzyStruct):
        inner = ", ".join(f"{k}: {to_repr(x)}" for k, x in v.fields.items())
        return f"{v.type_name}{{{inner}}}"
    if isinstance(v, JzyRange):
        return f"{v.start}..{'=' if v.inclusive else ''}{v.stop}"
    if isinstance(v, JzyFunction):
        return f"<fn {v.name}>"
    if isinstance(v, Builtin):
        return f"<builtin {v.name}>"
    return str(v)


def truthy(v):
    if v is None or v is False:
        return False
    if v is True:
        return True
    if is_num(v):
        return v != 0
    if isinstance(v, str):
        return len(v) > 0
    if isinstance(v, list):
        return len(v) > 0
    return True


def jzy_equal(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if is_num(a) and is_num(b):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(jzy_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, JzyStruct) and isinstance(b, JzyStruct):
        if a.type_name != b.type_name or list(a.fields) != list(b.fields):
            return False
        return all(jzy_equal(a.fields[k], b.fields[k]) for k in a.fields)
    return a is b


class JzyStruct:
    __slots__ = ("type_name", "fields")

    def __init__(self, type_name, fields):
        self.type_name = type_name
        self.fields = fields


class StructType:
    __slots__ = ("name", "fields")

    def __init__(self, name, fields):
        self.name = name
        self.fields = list(fields)


class JzyRange:
    __slots__ = ("start", "stop", "inclusive")

    def __init__(self, start, stop, inclusive):
        self.start = start
        self.stop = stop
        self.inclusive = inclusive

    def values(self):
        if not is_num(self.start) or not is_num(self.stop):
            raise TypeError("range")
        end = self.stop + (1 if self.inclusive else 0)
        return range(int(self.start), int(end))


class JzyFunction:
    __slots__ = ("name", "params", "body", "closure", "ret_type", "line")

    def __init__(self, name, params, body, closure, ret_type=None, line=0):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure
        self.ret_type = ret_type
        self.line = line


class Builtin:
    __slots__ = ("name", "fn", "min_args", "max_args")

    def __init__(self, name, fn, min_args=0, max_args=None):
        self.name = name
        self.fn = fn
        self.min_args = min_args
        self.max_args = max_args

    def call(self, args, it, line):
        if len(args) < self.min_args or (self.max_args is not None and len(args) > self.max_args):
            it.rt_error(f"内置函数 {self.name} 的参数个数不正确（收到 {len(args)} 个）", line)
        return self.fn(args, it, line)


class Env:
    __slots__ = ("vars", "parent", "consts")

    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent
        self.consts = set()

    def define(self, name, value, const=False):
        self.vars[name] = value
        if const:
            self.consts.add(name)
        else:
            self.consts.discard(name)

    def lookup(self, name, line, it):
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        it.rt_error(f"未定义的变量 '{name}'", line)

    def assign(self, name, value, line, it):
        env = self
        while env is not None:
            if name in env.vars:
                if name in env.consts:
                    it.rt_error(f"'{name}' 是常量，不能重新赋值", line)
                env.vars[name] = value
                return
            env = env.parent
        it.rt_error(f"未定义的变量 '{name}'，请先用 let 声明", line)


class Node:
    line = 0


class Program(Node):
    def __init__(self, statements, filename="<script>"):
        self.statements = statements
        self.filename = filename


class LetStmt(Node):
    def __init__(self, name, expr, const, line):
        self.name = name
        self.expr = expr
        self.const = const
        self.line = line


class AssignStmt(Node):
    def __init__(self, target, op, expr, line):
        self.target = target
        self.op = op
        self.expr = expr
        self.line = line


class ExprStmt(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line


class IfStmt(Node):
    def __init__(self, branches, else_body, line):
        self.branches = branches
        self.else_body = else_body
        self.line = line


class WhileStmt(Node):
    def __init__(self, cond, body, line):
        self.cond = cond
        self.body = body
        self.line = line


class ForStmt(Node):
    def __init__(self, var, iterable, body, line):
        self.var = var
        self.iterable = iterable
        self.body = body
        self.line = line


class LoopStmt(Node):
    def __init__(self, body, line):
        self.body = body
        self.line = line


class LoopExpr(Node):
    def __init__(self, body, line):
        self.body = body
        self.line = line


class BreakStmt(Node):
    def __init__(self, value, line):
        self.value = value
        self.line = line


class ContinueStmt(Node):
    def __init__(self, line):
        self.line = line


class ReturnStmt(Node):
    def __init__(self, value, line):
        self.value = value
        self.line = line


class FnDecl(Node):
    def __init__(self, name, params, ret_type, body, line):
        self.name = name
        self.params = params
        self.ret_type = ret_type
        self.body = body
        self.line = line


class StructDecl(Node):
    def __init__(self, name, fields, line):
        self.name = name
        self.fields = fields
        self.line = line


class TryStmt(Node):
    def __init__(self, try_body, err_name, catch_body, line):
        self.try_body = try_body
        self.err_name = err_name
        self.catch_body = catch_body
        self.line = line


class ThrowStmt(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line


class Block:
    def __init__(self, statements):
        self.statements = statements


class IntLit(Node):
    def __init__(self, value, line):
        self.value = value
        self.line = line


class FloatLit(Node):
    def __init__(self, value, line):
        self.value = value
        self.line = line


class StrLit(Node):
    def __init__(self, parts, line):
        self.parts = parts
        self.line = line


class BoolLit(Node):
    def __init__(self, value, line):
        self.value = value
        self.line = line


class NilLit(Node):
    def __init__(self, line):
        self.line = line


class Ident(Node):
    def __init__(self, name, line):
        self.name = name
        self.line = line


class ArrayLit(Node):
    def __init__(self, items, line):
        self.items = items
        self.line = line


class StructLit(Node):
    def __init__(self, type_name, fields, line):
        self.type_name = type_name
        self.fields = fields
        self.line = line


class IndexExpr(Node):
    def __init__(self, obj, index, line):
        self.obj = obj
        self.index = index
        self.line = line


class FieldExpr(Node):
    def __init__(self, obj, name, line):
        self.obj = obj
        self.name = name
        self.line = line


class CallExpr(Node):
    def __init__(self, callee, args, line):
        self.callee = callee
        self.args = args
        self.line = line


class UnaryExpr(Node):
    def __init__(self, op, operand, line):
        self.op = op
        self.operand = operand
        self.line = line


class BinaryExpr(Node):
    def __init__(self, op, left, right, line):
        self.op = op
        self.left = left
        self.right = right
        self.line = line


class RangeExpr(Node):
    def __init__(self, start, stop, inclusive, line):
        self.start = start
        self.stop = stop
        self.inclusive = inclusive
        self.line = line


class WhenExpr(Node):
    def __init__(self, subject, arms, line):
        self.subject = subject
        self.arms = arms
        self.line = line


class WildPattern(Node):
    def __init__(self, line):
        self.line = line


class LitPattern(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line


class RangePattern(Node):
    def __init__(self, lo, hi, inclusive, line):
        self.lo = lo
        self.hi = hi
        self.inclusive = inclusive
        self.line = line
