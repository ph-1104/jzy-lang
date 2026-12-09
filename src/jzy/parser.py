"""JZY 语法分析器：递归下降 + 优先级爬升。

语句以 `;` 结束；if/while/for/when 的条件统一加圆括号，
从而与结构体字面量 `Point { x: 1 }` 之间不存在语法歧义。
"""

import os

from .errors import JzySyntaxError
from .lexer import Lexer
from . import ast_nodes as A

TYPE_WORDS = {"int", "float", "str", "bool", "arr", "any"}


class Loader:
    """负责 include 的文件加载与循环检测。"""

    def __init__(self):
        self.stack = []

    def load(self, path, base_dir, line, filename):
        target = path if os.path.isabs(path) else os.path.join(base_dir, path)
        target = os.path.normpath(target)
        if not os.path.exists(target):
            raise JzySyntaxError(f"include 的文件不存在: {path}", line, 0, filename)
        if target in self.stack:
            chain = " -> ".join(os.path.basename(p) for p in self.stack + [target])
            raise JzySyntaxError(f"include 出现循环引用: {chain}", line, 0, filename)
        with open(target, "r", encoding="utf-8") as f:
            src = f.read()
        self.stack.append(target)
        try:
            parser = Parser(Lexer(src, target).tokenize(), target, self)
            return parser.parse_program().statements
        finally:
            self.stack.pop()


def parse_source(src, filename="<script>", loader=None):
    return Parser(Lexer(src, filename).tokenize(), filename, loader or Loader()).parse_program()


def parse_file(path):
    path = os.path.normpath(path)
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    loader = Loader()
    loader.stack.append(path)
    try:
        return Parser(Lexer(src, path).tokenize(), path, loader).parse_program()
    finally:
        loader.stack.pop()


class Parser:
    def __init__(self, tokens, filename="<script>", loader=None):
        self.toks = tokens
        self.pos = 0
        self.filename = filename
        self.loader = loader or Loader()

    # ---------- 基础工具 ----------

    def cur(self, k=0):
        idx = self.pos + k
        if idx >= len(self.toks):
            return self.toks[-1]
        return self.toks[idx]

    def at(self, kind, k=0):
        return self.cur(k).kind == kind

    def match(self, kind):
        if self.at(kind):
            self.pos += 1
            return True
        return False

    def error(self, msg, tok=None):
        tok = tok or self.cur()
        raise JzySyntaxError(msg, tok.line, tok.col, self.filename)

    def describe(self, tok):
        if tok.kind == "eof":
            return "文件结尾"
        if tok.kind in ("ident", "int", "float"):
            return f"'{tok.value}'"
        if tok.kind == "str":
            return "字符串"
        return f"'{tok.kind}'"

    def expect(self, kind, what):
        if not self.at(kind):
            self.error(f"期望{what}，但遇到 {self.describe(self.cur())}")
        tok = self.cur()
        self.pos += 1
        return tok

    # ---------- 程序与语句 ----------

    def parse_program(self):
        stmts = []
        while not self.at("eof"):
            stmt = self.statement()
            if isinstance(stmt, list):
                stmts.extend(stmt)
            else:
                stmts.append(stmt)
        return A.Program(stmts, self.filename)

    def statement(self):
        tok = self.cur()
        k = tok.kind
        if k in ("let", "const"):
            return self.let_stmt()
        if k == "fn":
            return self.fn_decl()
        if k == "struct":
            return self.struct_decl()
        if k == "if":
            return self.if_stmt()
        if k == "while":
            return self.while_stmt()
        if k == "for":
            return self.for_stmt()
        if k == "loop":
            self.pos += 1
            return A.LoopStmt(self.block(), tok.line)
        if k == "try":
            return self.try_stmt()
        if k == "throw":
            self.pos += 1
            expr = self.expression()
            self.expect(";", "';'")
            return A.ThrowStmt(expr, tok.line)
        if k == "return":
            self.pos += 1
            expr = None
            if not self.at(";"):
                expr = self.expression()
            self.expect(";", "';'")
            return A.ReturnStmt(expr, tok.line)
        if k == "break":
            self.pos += 1
            expr = None
            if not self.at(";"):
                expr = self.expression()
            self.expect(";", "';'")
            return A.BreakStmt(expr, tok.line)
        if k == "continue":
            self.pos += 1
            self.expect(";", "';'")
            return A.ContinueStmt(tok.line)
        if k == "include":
            return self.include_stmt()
        return self.expr_or_assign_stmt()

    def let_stmt(self):
        tok = self.cur()
        self.pos += 1
        name = self.expect("ident", "变量名").value
        if self.at(":"):
            self.pos += 1
            self.type_annotation()
        self.expect("=", "'='（JZY 声明变量时必须给出初值）")
        expr = self.expression()
        self.expect(";", "';'")
        return A.LetStmt(name, expr, tok.kind == "const", tok.line)

    def type_annotation(self):
        tok = self.expect("ident", "类型名")
        if tok.value not in TYPE_WORDS:
            self.error(f"未知的类型标注 '{tok.value}'，可用: {', '.join(sorted(TYPE_WORDS))}", tok)
        return tok.value

    def fn_decl(self):
        tok = self.cur()
        self.pos += 1
        name = self.expect("ident", "函数名").value
        self.expect("(", "'('")
        params = []
        if not self.at(")"):
            while True:
                p = self.expect("ident", "参数名")
                ptype = None
                if self.at(":"):
                    self.pos += 1
                    ptype = self.type_annotation()
                params.append((p.value, ptype))
                if not self.match(","):
                    break
        self.expect(")", "')'")
        ret_type = None
        if self.match("->"):
            ret_type = self.type_annotation()
        body = self.block()
        return A.FnDecl(name, params, ret_type, body, tok.line)

    def struct_decl(self):
        tok = self.cur()
        self.pos += 1
        name = self.expect("ident", "结构体名").value
        self.expect("{", "'{'")
        fields = []
        while not self.at("}"):
            fields.append(self.expect("ident", "字段名").value)
            if not self.match(","):
                break
        self.expect("}", "'}'")
        if not fields:
            self.error(f"结构体 {name} 至少要有一个字段", tok)
        return A.StructDecl(name, fields, tok.line)

    def if_stmt(self):
        tok = self.cur()
        self.pos += 1
        branches = []
        self.expect("(", "if 条件前的 '('")
        cond = self.expression()
        self.expect(")", "')'")
        branches.append((cond, self.block()))
        else_body = None
        while True:
            if self.at("elif"):
                self.pos += 1
                self.expect("(", "elif 条件前的 '('")
                c = self.expression()
                self.expect(")", "')'")
                branches.append((c, self.block()))
            elif self.at("else"):
                self.pos += 1
                else_body = self.block()
                break
            else:
                break
        return A.IfStmt(branches, else_body, tok.line)

    def while_stmt(self):
        tok = self.cur()
        self.pos += 1
        self.expect("(", "while 条件前的 '('")
        cond = self.expression()
        self.expect(")", "')'")
        return A.WhileStmt(cond, self.block(), tok.line)

    def for_stmt(self):
        tok = self.cur()
        self.pos += 1
        self.expect("(", "for 头部的 '('")
        var = self.expect("ident", "循环变量").value
        self.expect("in", "'in'")
        iterable = self.expression()
        self.expect(")", "')'")
        return A.ForStmt(var, iterable, self.block(), tok.line)

    def try_stmt(self):
        tok = self.cur()
        self.pos += 1
        try_body = self.block()
        self.expect("catch", "'catch'")
        err_name = self.expect("ident", "异常变量名").value
        catch_body = self.block()
        return A.TryStmt(try_body, err_name, catch_body, tok.line)

    def include_stmt(self):
        tok = self.cur()
        self.pos += 1
        path_tok = self.expect("str", "被包含文件的路径字符串")
        self.expect(";", "';'")
        path = "".join(p[1] for p in path_tok.value if p[0] == "lit")
        if any(p[0] == "expr" for p in path_tok.value):
            self.error("include 的路径中不能使用插值", path_tok)
        base_dir = os.path.dirname(self.filename) or "."
        return self.loader.load(path, base_dir, tok.line, self.filename)

    def block(self):
        self.expect("{", "'{'")
        stmts = []
        while not self.at("}"):
            if self.at("eof"):
                self.error("代码块没有闭合，缺少 '}'")
            stmt = self.statement()
            if isinstance(stmt, list):
                stmts.extend(stmt)
            else:
                stmts.append(stmt)
        self.expect("}", "'}'")
        return stmts

    def expr_or_assign_stmt(self):
        tok = self.cur()
        expr = self.expression()
        if self.at("=") or self.at("+=") or self.at("-=") or self.at("*=") or self.at("/="):
            op = self.cur().kind
            self.pos += 1
            if not isinstance(expr, (A.Ident, A.IndexExpr, A.FieldExpr)):
                self.error("赋值号左边必须是变量、数组元素或结构体字段", tok)
            value = self.expression()
            self.expect(";", "';'")
            return A.AssignStmt(expr, op, value, tok.line)
        self.expect(";", "';'（JZY 的每条语句都以分号结束）")
        return A.ExprStmt(expr, tok.line)

    # ---------- 表达式 ----------

    def expression(self):
        return self.pipe_expr()

    def pipe_expr(self):
        left = self.or_expr()
        while self.at("|>"):
            tok = self.cur()
            self.pos += 1
            right = self.postfix_expr()
            if isinstance(right, A.CallExpr):
                left = A.CallExpr(right.callee, [left] + right.args, tok.line)
            else:
                left = A.CallExpr(right, [left], tok.line)
        return left

    def or_expr(self):
        left = self.and_expr()
        while self.at("or"):
            tok = self.cur()
            self.pos += 1
            left = A.BinaryExpr("or", left, self.and_expr(), tok.line)
        return left

    def and_expr(self):
        left = self.not_expr()
        while self.at("and"):
            tok = self.cur()
            self.pos += 1
            left = A.BinaryExpr("and", left, self.not_expr(), tok.line)
        return left

    def not_expr(self):
        if self.at("not"):
            tok = self.cur()
            self.pos += 1
            return A.UnaryExpr("not", self.not_expr(), tok.line)
        return self.comparison()

    def comparison(self):
        left = self.range_expr()
        while self.cur().kind in ("==", "!=", "<", "<=", ">", ">="):
            tok = self.cur()
            self.pos += 1
            left = A.BinaryExpr(tok.kind, left, self.range_expr(), tok.line)
        return left

    def range_expr(self):
        left = self.additive()
        if self.at("..") or self.at("..="):
            tok = self.cur()
            self.pos += 1
            right = self.additive()
            return A.RangeExpr(left, right, tok.kind == "..=", tok.line)
        return left

    def additive(self):
        left = self.multiplicative()
        while self.cur().kind in ("+", "-"):
            tok = self.cur()
            self.pos += 1
            left = A.BinaryExpr(tok.kind, left, self.multiplicative(), tok.line)
        return left

    def multiplicative(self):
        left = self.unary()
        while self.cur().kind in ("*", "/", "//", "%"):
            tok = self.cur()
            self.pos += 1
            left = A.BinaryExpr(tok.kind, left, self.unary(), tok.line)
        return left

    def unary(self):
        if self.at("-"):
            tok = self.cur()
            self.pos += 1
            return A.UnaryExpr("-", self.unary(), tok.line)
        return self.postfix_expr()

    def postfix_expr(self):
        expr = self.primary()
        while True:
            if self.at("("):
                args = self.arg_list()
                expr = A.CallExpr(expr, args, expr.line)
            elif self.at("["):
                tok = self.cur()
                self.pos += 1
                idx = self.expression()
                self.expect("]", "']'")
                expr = A.IndexExpr(expr, idx, tok.line)
            elif self.at("."):
                tok = self.cur()
                self.pos += 1
                name = self.expect("ident", "字段名").value
                expr = A.FieldExpr(expr, name, tok.line)
            else:
                return expr

    def arg_list(self):
        self.expect("(", "'('")
        args = []
        if not self.at(")"):
            while True:
                args.append(self.expression())
                if not self.match(","):
                    break
        self.expect(")", "')'")
        return args

    def primary(self):
        tok = self.cur()
        k = tok.kind
        if k == "int":
            self.pos += 1
            return A.IntLit(tok.value, tok.line)
        if k == "float":
            self.pos += 1
            return A.FloatLit(tok.value, tok.line)
        if k == "str":
            self.pos += 1
            return A.StrLit(tok.value, tok.line)
        if k == "true":
            self.pos += 1
            return A.BoolLit(True, tok.line)
        if k == "false":
            self.pos += 1
            return A.BoolLit(False, tok.line)
        if k == "nil":
            self.pos += 1
            return A.NilLit(tok.line)
        if k == "(":
            self.pos += 1
            expr = self.expression()
            self.expect(")", "')'")
            return expr
        if k == "[":
            self.pos += 1
            items = []
            if not self.at("]"):
                while True:
                    items.append(self.expression())
                    if not self.match(","):
                        break
            self.expect("]", "']'")
            return A.ArrayLit(items, tok.line)
        if k == "when":
            return self.when_expr()
        if k == "loop":
            self.pos += 1
            return A.LoopExpr(self.block(), tok.line)
        if k == "ident":
            if self.at("{", 1):
                return self.struct_lit()
            self.pos += 1
            return A.Ident(tok.value, tok.line)
        self.error(f"无法解析的表达式，遇到 {self.describe(tok)}")

    def struct_lit(self):
        tok = self.expect("ident", "结构体名")
        self.expect("{", "'{'")
        fields = []
        if not self.at("}"):
            while True:
                name = self.expect("ident", "字段名").value
                self.expect(":", "':'")
                fields.append((name, self.expression()))
                if not self.match(","):
                    break
        self.expect("}", "'}'")
        return A.StructLit(tok.value, fields, tok.line)

    def when_expr(self):
        tok = self.cur()
        self.pos += 1
        self.expect("(", "when 匹配对象前的 '('")
        subject = self.expression()
        self.expect(")", "')'")
        self.expect("{", "'{'")
        arms = []
        while not self.at("}"):
            pattern = self.pattern()
            self.expect("=>", "'=>'")
            value = self.expression()
            arms.append((pattern, value))
            if not self.match(","):
                break
        self.expect("}", "'}'")
        if not arms:
            self.error("when 表达式至少要有一个分支", tok)
        return A.WhenExpr(subject, arms, tok.line)

    def pattern(self):
        tok = self.cur()
        if tok.kind == "ident" and tok.value == "_":
            self.pos += 1
            return A.WildPattern(tok.line)
        lo = self.primary()
        if self.at("..") or self.at("..="):
            op = self.cur()
            self.pos += 1
            hi = self.primary()
            return A.RangePattern(lo, hi, op.kind == "..=", tok.line)
        return A.LitPattern(lo, tok.line)
