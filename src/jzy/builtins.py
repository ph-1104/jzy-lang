"""JZY 内置函数（标准库）。

全部以普通函数形式注册到全局作用域，命名风格：动词/小写，
数组相关函数原地修改并返回数组本身，方便链式调用与管道 `|>`。
"""

import math
import os
import random
import sys
import time

from .errors import JzyRuntimeError, JzyExit
from .ast_nodes import (
    Builtin, JzyStruct, JzyRange, is_num, truthy, type_name, to_display,
)


def _need_num(args, i, it, line, fname):
    v = args[i]
    if not is_num(v):
        it.rt_error(f"{fname} 的第 {i + 1} 个参数需要数字，实际是 {type_name(v)}", line)
    return v


def _need_int(args, i, it, line, fname):
    v = args[i]
    if not isinstance(v, int) or isinstance(v, bool):
        it.rt_error(f"{fname} 的第 {i + 1} 个参数需要整数，实际是 {type_name(v)}", line)
    return v


def _need_str(args, i, it, line, fname):
    v = args[i]
    if not isinstance(v, str):
        it.rt_error(f"{fname} 的第 {i + 1} 个参数需要字符串，实际是 {type_name(v)}", line)
    return v


def _need_arr(args, i, it, line, fname):
    v = args[i]
    if not isinstance(v, list):
        it.rt_error(f"{fname} 的第 {i + 1} 个参数需要数组，实际是 {type_name(v)}", line)
    return v


def _need_struct(args, i, it, line, fname):
    v = args[i]
    if not isinstance(v, JzyStruct):
        it.rt_error(f"{fname} 的第 {i + 1} 个参数需要结构体，实际是 {type_name(v)}", line)
    return v


def b_say(args, it, line):
    it.out.write(" ".join(to_display(a) for a in args) + "\n")


def b_eprint(args, it, line):
    sys.stderr.write(" ".join(to_display(a) for a in args) + "\n")
    sys.stderr.flush()


def b_ask(args, it, line):
    if args:
        it.out.write(to_display(args[0]))
        it.out.flush()
    text = it.inp.readline()
    if text == "":
        return None
    return text.rstrip("\r\n")


def b_len(args, it, line):
    v = args[0]
    if isinstance(v, (str, list)):
        return len(v)
    if isinstance(v, JzyRange):
        return len(v.values())
    it.rt_error(f"len 不支持 {type_name(v)} 类型", line)


def b_str(args, it, line):
    return to_display(args[0])


def b_int(args, it, line):
    v = args[0]
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    if isinstance(v, str):
        try:
            return int(v.strip())
        except ValueError:
            it.rt_error(f"无法把字符串 '{v}' 转换成整数", line)
    it.rt_error(f"无法把 {type_name(v)} 转换成整数", line)


def b_float(args, it, line):
    v = args[0]
    if isinstance(v, float):
        return v
    if isinstance(v, (int, bool)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.strip())
        except ValueError:
            it.rt_error(f"无法把字符串 '{v}' 转换成浮点数", line)
    it.rt_error(f"无法把 {type_name(v)} 转换成浮点数", line)


def b_bool(args, it, line):
    return truthy(args[0])


def b_type_of(args, it, line):
    return type_name(args[0])


def b_abs(args, it, line):
    return abs(_need_num(args, 0, it, line, "abs"))


def b_min(args, it, line):
    a, b = args[0], args[1]
    if is_num(a) and is_num(b):
        return a if a <= b else b
    if isinstance(a, str) and isinstance(b, str):
        return a if a <= b else b
    it.rt_error("min 的两个参数必须是同为数字或同为字符串", line)


def b_max(args, it, line):
    a, b = args[0], args[1]
    if is_num(a) and is_num(b):
        return a if a >= b else b
    if isinstance(a, str) and isinstance(b, str):
        return a if a >= b else b
    it.rt_error("max 的两个参数必须是同为数字或同为字符串", line)


def b_sqrt(args, it, line):
    v = _need_num(args, 0, it, line, "sqrt")
    if v < 0:
        it.rt_error("sqrt 的参数不能是负数", line)
    return math.sqrt(v)


def b_pow(args, it, line):
    base = _need_num(args, 0, it, line, "pow")
    exp = _need_num(args, 1, it, line, "pow")
    return base ** exp


def b_floor(args, it, line):
    return math.floor(_need_num(args, 0, it, line, "floor"))


def b_ceil(args, it, line):
    return math.ceil(_need_num(args, 0, it, line, "ceil"))


def b_rand(args, it, line):
    return random.random()


def b_rand_int(args, it, line):
    lo = _need_int(args, 0, it, line, "rand_int")
    hi = _need_int(args, 1, it, line, "rand_int")
    if lo > hi:
        it.rt_error(f"rand_int 的区间无效: {lo}..{hi}", line)
    return random.randint(lo, hi)


def b_time_ms(args, it, line):
    return int(time.time() * 1000)


def b_push(args, it, line):
    arr = _need_arr(args, 0, it, line, "push")
    arr.append(args[1])
    return arr


def b_pop(args, it, line):
    arr = _need_arr(args, 0, it, line, "pop")
    if not arr:
        it.rt_error("pop 不能对空数组调用", line)
    return arr.pop()


def b_insert(args, it, line):
    arr = _need_arr(args, 0, it, line, "insert")
    idx = _need_int(args, 1, it, line, "insert")
    if idx < 0 or idx > len(arr):
        it.rt_error(f"insert 的位置越界: {idx}（长度 {len(arr)}）", line)
    arr.insert(idx, args[2])
    return arr


def b_remove(args, it, line):
    arr = _need_arr(args, 0, it, line, "remove")
    idx = _need_int(args, 1, it, line, "remove")
    if idx < 0 or idx >= len(arr):
        it.rt_error(f"remove 的位置越界: {idx}（长度 {len(arr)}）", line)
    return arr.pop(idx)


def b_sort(args, it, line):
    arr = _need_arr(args, 0, it, line, "sort")
    if all(is_num(v) for v in arr) or all(isinstance(v, str) for v in arr):
        arr.sort()
        return arr
    it.rt_error("sort 只支持全数字或全字符串的数组", line)


def b_reverse(args, it, line):
    arr = _need_arr(args, 0, it, line, "reverse")
    arr.reverse()
    return arr


def b_slice(args, it, line):
    v = args[0]
    start = _need_int(args, 1, it, line, "slice")
    end = _need_int(args, 2, it, line, "slice")
    if not isinstance(v, (list, str)):
        it.rt_error("slice 只支持数组或字符串", line)
    return v[start:end]


def b_sum(args, it, line):
    arr = _need_arr(args, 0, it, line, "sum")
    total = 0
    for v in arr:
        if not is_num(v):
            it.rt_error(f"sum 要求数组元素全是数字，遇到 {type_name(v)}", line)
        total += v
    return total


def b_contains(args, it, line):
    from .ast_nodes import jzy_equal
    coll = args[0]
    target = args[1]
    if isinstance(coll, list):
        return any(jzy_equal(v, target) for v in coll)
    if isinstance(coll, str):
        return isinstance(target, str) and target in coll
    it.rt_error("contains 只支持数组或字符串", line)


def b_index_of(args, it, line):
    from .ast_nodes import jzy_equal
    coll = args[0]
    target = args[1]
    if isinstance(coll, list):
        for i, v in enumerate(coll):
            if jzy_equal(v, target):
                return i
        return -1
    if isinstance(coll, str) and isinstance(target, str):
        return coll.find(target)
    it.rt_error("index_of 只支持数组或字符串", line)


def b_copy(args, it, line):
    v = args[0]
    if isinstance(v, list):
        return list(v)
    if isinstance(v, JzyStruct):
        return JzyStruct(v.type_name, dict(v.fields))
    it.rt_error("copy 只支持数组或结构体", line)


def b_fields(args, it, line):
    s = _need_struct(args, 0, it, line, "fields")
    return list(s.fields.keys())


def b_has(args, it, line):
    s = _need_struct(args, 0, it, line, "has")
    name = _need_str(args, 1, it, line, "has")
    return name in s.fields


def b_upper(args, it, line):
    return _need_str(args, 0, it, line, "upper").upper()


def b_lower(args, it, line):
    return _need_str(args, 0, it, line, "lower").lower()


def b_trim(args, it, line):
    return _need_str(args, 0, it, line, "trim").strip()


def b_split(args, it, line):
    s = _need_str(args, 0, it, line, "split")
    sep = _need_str(args, 1, it, line, "split")
    if sep == "":
        return list(s)
    return s.split(sep)


def b_join(args, it, line):
    arr = _need_arr(args, 0, it, line, "join")
    sep = _need_str(args, 1, it, line, "join")
    return sep.join(to_display(v) for v in arr)


def b_substr(args, it, line):
    s = _need_str(args, 0, it, line, "substr")
    start = _need_int(args, 1, it, line, "substr")
    if len(args) == 2:
        return s[start:]
    length = _need_int(args, 2, it, line, "substr")
    return s[start:start + length]


def b_find(args, it, line):
    s = _need_str(args, 0, it, line, "find")
    sub = _need_str(args, 1, it, line, "find")
    return s.find(sub)


def b_replace(args, it, line):
    s = _need_str(args, 0, it, line, "replace")
    old = _need_str(args, 1, it, line, "replace")
    new = _need_str(args, 2, it, line, "replace")
    return s.replace(old, new)


def b_repeat(args, it, line):
    s = _need_str(args, 0, it, line, "repeat")
    n = _need_int(args, 1, it, line, "repeat")
    if n < 0:
        it.rt_error("repeat 的次数不能为负数", line)
    return s * n


def b_ord(args, it, line):
    s = _need_str(args, 0, it, line, "ord")
    if len(s) != 1:
        it.rt_error("ord 需要长度为 1 的字符串", line)
    return ord(s)


def b_chr(args, it, line):
    n = _need_int(args, 0, it, line, "chr")
    try:
        return chr(n)
    except ValueError:
        it.rt_error(f"chr 的码点无效: {n}", line)


def b_starts_with(args, it, line):
    s = _need_str(args, 0, it, line, "starts_with")
    p = _need_str(args, 1, it, line, "starts_with")
    return s.startswith(p)


def b_ends_with(args, it, line):
    s = _need_str(args, 0, it, line, "ends_with")
    p = _need_str(args, 1, it, line, "ends_with")
    return s.endswith(p)


def b_read_file(args, it, line):
    path = _need_str(args, 0, it, line, "read_file")
    if not os.path.exists(path):
        it.rt_error(f"文件不存在: {path}", line)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def b_write_file(args, it, line):
    path = _need_str(args, 0, it, line, "write_file")
    text = _need_str(args, 1, it, line, "write_file")
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return len(text)


def b_append_file(args, it, line):
    path = _need_str(args, 0, it, line, "append_file")
    text = _need_str(args, 1, it, line, "append_file")
    with open(path, "a", encoding="utf-8") as f:
        f.write(text)
    return len(text)


def b_file_exists(args, it, line):
    return os.path.exists(_need_str(args, 0, it, line, "file_exists"))


def b_argv(args, it, line):
    return list(it.argv)


def b_exit(args, it, line):
    code = 0 if not args else _need_int(args, 0, it, line, "exit")
    raise JzyExit(code)


def b_fail(args, it, line):
    msg = to_display(args[0]) if args else "断言失败"
    sys.stderr.write(f"[测试失败] 第 {line} 行: {msg}\n")
    sys.stderr.flush()
    raise JzyExit(1)


def b_assert(args, it, line):
    if not truthy(args[0]):
        msg = to_display(args[1]) if len(args) > 1 else "断言失败"
        sys.stderr.write(f"[测试失败] 第 {line} 行: {msg}\n")
        sys.stderr.flush()
        raise JzyExit(1)


BUILTINS = {
    "say": (b_say, 0, None),
    "eprint": (b_eprint, 0, None),
    "ask": (b_ask, 0, 1),
    "len": (b_len, 1, 1),
    "str": (b_str, 1, 1),
    "int": (b_int, 1, 1),
    "float": (b_float, 1, 1),
    "bool": (b_bool, 1, 1),
    "type_of": (b_type_of, 1, 1),
    "abs": (b_abs, 1, 1),
    "min": (b_min, 2, 2),
    "max": (b_max, 2, 2),
    "sqrt": (b_sqrt, 1, 1),
    "pow": (b_pow, 2, 2),
    "floor": (b_floor, 1, 1),
    "ceil": (b_ceil, 1, 1),
    "rand": (b_rand, 0, 0),
    "rand_int": (b_rand_int, 2, 2),
    "time_ms": (b_time_ms, 0, 0),
    "push": (b_push, 2, 2),
    "pop": (b_pop, 1, 1),
    "insert": (b_insert, 3, 3),
    "remove": (b_remove, 2, 2),
    "sort": (b_sort, 1, 1),
    "reverse": (b_reverse, 1, 1),
    "slice": (b_slice, 3, 3),
    "sum": (b_sum, 1, 1),
    "contains": (b_contains, 2, 2),
    "index_of": (b_index_of, 2, 2),
    "copy": (b_copy, 1, 1),
    "fields": (b_fields, 1, 1),
    "has": (b_has, 2, 2),
    "upper": (b_upper, 1, 1),
    "lower": (b_lower, 1, 1),
    "trim": (b_trim, 1, 1),
    "split": (b_split, 2, 2),
    "join": (b_join, 2, 2),
    "substr": (b_substr, 2, 3),
    "find": (b_find, 2, 2),
    "replace": (b_replace, 3, 3),
    "repeat": (b_repeat, 2, 2),
    "ord": (b_ord, 1, 1),
    "chr": (b_chr, 1, 1),
    "starts_with": (b_starts_with, 2, 2),
    "ends_with": (b_ends_with, 2, 2),
    "read_file": (b_read_file, 1, 1),
    "write_file": (b_write_file, 2, 2),
    "append_file": (b_append_file, 2, 2),
    "file_exists": (b_file_exists, 1, 1),
    "argv": (b_argv, 0, 0),
    "exit": (b_exit, 0, 1),
    "fail": (b_fail, 1, 1),
    "assert": (b_assert, 1, 2),
}


def install_builtins(interp):
    for name, (fn, lo, hi) in BUILTINS.items():
        interp.globals.define(name, Builtin(name, fn, lo, hi), const=True)
