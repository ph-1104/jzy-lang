"""JZY 树遍历解释器。"""

import sys

from .errors import (
    JzyRuntimeError, ReturnSignal, BreakSignal, ContinueSignal, JzyExit,
)
from . import ast_nodes as A
from .ast_nodes import (
    Env, JzyStruct, StructType, JzyFunction, JzyRange, Builtin,
    is_num, type_name, truthy, jzy_equal, to_display, to_repr,
)

sys.setrecursionlimit(30000)


class Interpreter:
    max_depth = 1200

    def __init__(self, out=None, inp=None, argv=None):
        self.out = out or sys.stdout
        self.inp = inp or sys.stdin
        self.argv = list(argv or [])
        self.filename = "<script>"
        self.globals = Env()
        self.depth = 0
        from .builtins import install_builtins
        install_builtins(self)

    # ---------- 错误 ----------

    def rt_error(self, msg, line=0):
        raise JzyRuntimeError(msg, line)

    def check_type(self, want, value, line):
        if want == "any":
            return
        actual = type_name(value)
        ok = actual == want or (want == "float" and actual == "int")
        if not ok:
            self.rt_error(f"类型不匹配：需要 {want}，实际是 {actual}", line)

    # ---------- 执行 ----------

    def run(self, program):
        self.hoist(program.statements, self.globals)
        self.exec_stmts(program.statements, self.globals)

    def hoist(self, statements, env):
        for stmt in statements:
            if isinstance(stmt, A.FnDecl):
                env.define(stmt.name, JzyFunction(
                    stmt.name, stmt.params, stmt.body, env, stmt.ret_type, stmt.line))
            elif isinstance(stmt, A.StructDecl):
                env.define(stmt.name, StructType(stmt.name, stmt.fields), const=True)

    def exec_stmts(self, statements, env):
        dispatch = _STMT_DISPATCH
        for stmt in statements:
            dispatch[type(stmt)](self, stmt, env)

    def exec_block(self, statements, env):
        self.exec_stmts(statements, Env(env))

    def eval(self, node, env):
        return _EXPR_DISPATCH[type(node)](self, node, env)

    # ---------- 调用 ----------

    def call_value(self, callee, args, line):
        if isinstance(callee, JzyFunction):
            return self.call_user(callee, args, line)
        if isinstance(callee, Builtin):
            return callee.call(args, self, line)
        self.rt_error(f"{to_repr(callee)} 不是可调用的函数", line)

    def call_user(self, fn, args, line):
        if len(args) != len(fn.params):
            self.rt_error(
                f"函数 {fn.name} 需要 {len(fn.params)} 个参数，实际传入 {len(args)} 个", line)
        if self.depth >= self.max_depth:
            self.rt_error(f"递归层数超过上限 {self.max_depth}（可能是无限递归）", line)
        env = Env(fn.closure)
        for (pname, ptype), value in zip(fn.params, args):
            if ptype:
                self.check_type(ptype, value, line)
            env.define(pname, value)
        self.depth += 1
        try:
            try:
                self.exec_stmts(fn.body, env)
                result = None
            except ReturnSignal as sig:
                result = sig.value
        except JzyRuntimeError as err:
            err.push_frame(fn.name, line)
            raise
        finally:
            self.depth -= 1
        if fn.ret_type:
            self.check_type(fn.ret_type, result, line)
        return result


# ---------------- 表达式 ----------------

_EXPR_DISPATCH = {}


def _expr(cls):
    def deco(fn):
        _EXPR_DISPATCH[cls] = fn
        return fn
    return deco


@_expr(A.IntLit)
def _int(self, node, env):
    return node.value


@_expr(A.FloatLit)
def _float(self, node, env):
    return node.value


@_expr(A.BoolLit)
def _bool(self, node, env):
    return node.value


@_expr(A.NilLit)
def _nil(self, node, env):
    return None


@_expr(A.StrLit)
def _str(self, node, env):
    out = []
    for part in node.parts:
        if part[0] == "lit":
            out.append(part[1])
        else:
            out.append(to_display(_eval_interp_part(self, part, env)))
    return "".join(out)


def _eval_interp_part(self, part, env):
    from .lexer import Lexer
    from .parser import Parser
    _, src, line, col = part
    cache = getattr(self, "_interp_cache", None)
    if cache is None:
        cache = self._interp_cache = {}
    node = cache.get(src)
    if node is None:
        parser = Parser(Lexer(src, self.filename).tokenize(), self.filename)
        node = parser.expression()
        cache[src] = node
    return self.eval(node, env)


@_expr(A.Ident)
def _ident(self, node, env):
    name = node.name
    while env is not None:
        values = env.vars
        if name in values:
            return values[name]
        env = env.parent
    self.rt_error(f"未定义的变量 '{name}'", node.line)


@_expr(A.ArrayLit)
def _array(self, node, env):
    return [self.eval(item, env) for item in node.items]


@_expr(A.StructLit)
def _struct(self, node, env):
    proto = env.lookup(node.type_name, node.line, self)
    if not isinstance(proto, StructType):
        self.rt_error(f"'{node.type_name}' 不是结构体类型", node.line)
    given = {}
    for name, expr in node.fields:
        if name not in proto.fields:
            self.rt_error(f"结构体 {proto.name} 没有字段 '{name}'", node.line)
        if name in given:
            self.rt_error(f"结构体 {proto.name} 的字段 '{name}' 重复赋值", node.line)
        given[name] = self.eval(expr, env)
    missing = [f for f in proto.fields if f not in given]
    if missing:
        self.rt_error(
            f"构造 {proto.name} 时缺少字段: {', '.join(missing)}", node.line)
    return JzyStruct(proto.name, {f: given[f] for f in proto.fields})


@_expr(A.IndexExpr)
def _index(self, node, env):
    obj = self.eval(node.obj, env)
    idx = self.eval(node.index, env)
    if not isinstance(obj, (list, str)):
        self.rt_error(f"{type_name(obj)} 不支持用下标访问", node.line)
    if isinstance(idx, JzyRange):
        start = int(idx.start)
        stop = int(idx.stop) + (1 if idx.inclusive else 0)
        return obj[start:stop]
    if not isinstance(idx, int) or isinstance(idx, bool):
        self.rt_error(f"下标必须是整数，实际是 {type_name(idx)}", node.line)
    if idx < 0:
        idx += len(obj)
    if idx < 0 or idx >= len(obj):
        self.rt_error(f"下标越界: {idx}（长度 {len(obj)}）", node.line)
    return obj[idx]


@_expr(A.FieldExpr)
def _field(self, node, env):
    obj = self.eval(node.obj, env)
    if not isinstance(obj, JzyStruct):
        self.rt_error(f"{type_name(obj)} 没有字段 '{node.name}'", node.line)
    if node.name not in obj.fields:
        self.rt_error(f"结构体 {obj.type_name} 没有字段 '{node.name}'", node.line)
    return obj.fields[node.name]


@_expr(A.CallExpr)
def _call(self, node, env):
    callee = self.eval(node.callee, env)
    args = [self.eval(a, env) for a in node.args]
    return self.call_value(callee, args, node.line)


@_expr(A.UnaryExpr)
def _unary(self, node, env):
    value = self.eval(node.operand, env)
    if node.op == "not":
        return not value
    if not is_num(value):
        self.rt_error(f"一元 '-' 只能用于数字，实际是 {type_name(value)}", node.line)
    return -value


@_expr(A.BinaryExpr)
def _binary(self, node, env):
    op = node.op
    ev = self.eval
    if op == "and":
        left = ev(node.left, env)
        return ev(node.right, env) if left else left
    if op == "or":
        left = ev(node.left, env)
        return left if left else ev(node.right, env)
    left = ev(node.left, env)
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
    return binary_op(self, op, left, right, node.line)


def binary_op(self, op, left, right, line):
    if op == "==":
        return jzy_equal(left, right)
    if op == "!=":
        return not jzy_equal(left, right)
    if op == "+":
        if isinstance(left, str) and isinstance(right, str):
            return left + right
        if isinstance(left, list) and isinstance(right, list):
            return left + right
        return _arith(self, op, left, right, line)
    if op in ("-", "*", "/", "//", "%"):
        return _arith(self, op, left, right, line)
    if op in ("<", "<=", ">", ">="):
        if is_num(left) and is_num(right):
            pass
        elif isinstance(left, str) and isinstance(right, str):
            pass
        else:
            self.rt_error(
                f"不能用 '{op}' 比较 {type_name(left)} 和 {type_name(right)}", line)
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        return left >= right
    self.rt_error(f"未知的运算符 '{op}'", line)


def _arith(self, op, left, right, line):
    if isinstance(left, str) or isinstance(right, str):
        if op == "+" and isinstance(left, str) and isinstance(right, str):
            return left + right
        self.rt_error(
            f"不能用 '{op}' 运算 {type_name(left)} 和 {type_name(right)}；"
            f"字符串拼接请用 str() 显式转换", line)
    if not (is_num(left) and is_num(right)):
        self.rt_error(
            f"不能用 '{op}' 运算 {type_name(left)} 和 {type_name(right)}", line)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if right == 0:
        self.rt_error("除数为 0", line)
    if op == "/":
        return left / right
    if op == "//":
        return left // right
    return left % right


@_expr(A.RangeExpr)
def _range(self, node, env):
    start = self.eval(node.start, env)
    stop = self.eval(node.stop, env)
    if not (is_num(start) and is_num(stop)):
        self.rt_error("区间的两端必须是数字", node.line)
    return JzyRange(int(start), int(stop), node.inclusive)


@_expr(A.WhenExpr)
def _when(self, node, env):
    subject = self.eval(node.subject, env)
    for pattern, value in node.arms:
        if isinstance(pattern, A.WildPattern):
            return self.eval(value, env)
        if isinstance(pattern, A.LitPattern):
            if jzy_equal(subject, self.eval(pattern.expr, env)):
                return self.eval(value, env)
        else:
            lo = self.eval(pattern.lo, env)
            hi = self.eval(pattern.hi, env)
            if not is_num(subject):
                self.rt_error(
                    f"when 的区间分支要求匹配对象是数字，实际是 {type_name(subject)}",
                    node.line)
            if pattern.inclusive:
                if lo <= subject <= hi:
                    return self.eval(value, env)
            elif lo <= subject < hi:
                return self.eval(value, env)
    self.rt_error(f"when 表达式没有匹配的分支，匹配到的值是 {to_repr(subject)}", node.line)


# ---------------- 语句 ----------------

_STMT_DISPATCH = {}


def _stmt(cls):
    def deco(fn):
        _STMT_DISPATCH[cls] = fn
        return fn
    return deco


@_stmt(A.LetStmt)
def _let(self, stmt, env):
    value = self.eval(stmt.expr, env)
    env.vars[stmt.name] = value
    if stmt.const:
        env.consts.add(stmt.name)
    else:
        env.consts.discard(stmt.name)


@_stmt(A.AssignStmt)
def _assign(self, stmt, env):
    target = stmt.target
    value = self.eval(stmt.expr, env)
    if stmt.op != "=":
        current = self.eval(target, env)
        value = binary_op(self, stmt.op[0], current, value, stmt.line)
    if isinstance(target, A.Ident):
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
        self.rt_error(f"未定义的变量 '{name}'，请先用 let 声明", stmt.line)
    elif isinstance(target, A.IndexExpr):
        obj = self.eval(target.obj, env)
        idx = self.eval(target.index, env)
        if not isinstance(obj, list):
            self.rt_error(f"{type_name(obj)} 不支持按下标赋值", stmt.line)
        if not isinstance(idx, int) or isinstance(idx, bool):
            self.rt_error("数组下标必须是整数", stmt.line)
        if idx < 0:
            idx += len(obj)
        if idx < 0 or idx >= len(obj):
            self.rt_error(f"数组下标越界: {idx}（长度 {len(obj)}）", stmt.line)
        obj[idx] = value
    else:
        obj = self.eval(target.obj, env)
        if not isinstance(obj, JzyStruct):
            self.rt_error(f"{type_name(obj)} 不支持字段赋值", stmt.line)
        if target.name not in obj.fields:
            self.rt_error(f"结构体 {obj.type_name} 没有字段 '{target.name}'", stmt.line)
        obj.fields[target.name] = value


@_stmt(A.ExprStmt)
def _expr_stmt(self, stmt, env):
    self.eval(stmt.expr, env)


@_stmt(A.IfStmt)
def _if(self, stmt, env):
    for cond, body in stmt.branches:
        if self.eval(cond, env):
            self.exec_block(body, env)
            return
    if stmt.else_body is not None:
        self.exec_block(stmt.else_body, env)


@_stmt(A.WhileStmt)
def _while(self, stmt, env):
    body_env = Env(env)
    cond = stmt.cond
    evaluate = self.eval
    while evaluate(cond, env):
        try:
            self.exec_stmts(stmt.body, body_env)
        except ContinueSignal:
            continue
        except BreakSignal:
            break


@_stmt(A.ForStmt)
def _for(self, stmt, env):
    iterable = self.eval(stmt.iterable, env)
    if isinstance(iterable, list):
        seq = iterable
    elif isinstance(iterable, str):
        seq = iterable
    elif isinstance(iterable, JzyRange):
        seq = iterable.values()
    elif isinstance(iterable, JzyStruct):
        seq = [iterable.fields[f] for f in iterable.fields]
    else:
        self.rt_error(
            f"{type_name(iterable)} 不能用于 for 循环（需要数组、字符串或区间）", stmt.line)
    loop_env = Env(env)
    body_env = Env(loop_env)
    var = stmt.var
    for item in seq:
        loop_env.vars[var] = item
        try:
            self.exec_stmts(stmt.body, body_env)
        except ContinueSignal:
            continue
        except BreakSignal:
            break


@_expr(A.LoopExpr)
def _loop_expr(self, node, env):
    return _loop(self, node, env)


@_stmt(A.LoopStmt)
def _loop(self, stmt, env):
    body_env = Env(env)
    while True:
        try:
            self.exec_stmts(stmt.body, body_env)
        except ContinueSignal:
            continue
        except BreakSignal as sig:
            return sig.value


@_stmt(A.BreakStmt)
def _break(self, stmt, env):
    raise BreakSignal(self.eval(stmt.value, env) if stmt.value is not None else None)


@_stmt(A.ContinueStmt)
def _continue(self, stmt, env):
    raise ContinueSignal()


@_stmt(A.ReturnStmt)
def _return(self, stmt, env):
    raise ReturnSignal(self.eval(stmt.value, env) if stmt.value is not None else None)


@_stmt(A.FnDecl)
def _fn(self, stmt, env):
    env.define(stmt.name, JzyFunction(
        stmt.name, stmt.params, stmt.body, env, stmt.ret_type, stmt.line))


@_stmt(A.StructDecl)
def _struct_decl(self, stmt, env):
    env.define(stmt.name, StructType(stmt.name, stmt.fields), const=True)


@_stmt(A.TryStmt)
def _try(self, stmt, env):
    try:
        self.exec_stmts(stmt.try_body, Env(env))
    except JzyRuntimeError as err:
        payload = err.payload if err.payload is not None else err.message
        catch_env = Env(env)
        catch_env.define(stmt.err_name, payload)
        self.exec_stmts(stmt.catch_body, catch_env)


@_stmt(A.ThrowStmt)
def _throw(self, stmt, env):
    value = self.eval(stmt.expr, env)
    msg = value if isinstance(value, str) else to_display(value)
    raise JzyRuntimeError(msg, stmt.line, payload=value)
