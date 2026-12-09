"""JZY 词法分析器。

注释：`#` 行注释、`/* */` 块注释（整数除法用 `//`，因此注释不占用斜杠）。
字符串支持 `\\n` 等转义与 `#{表达式}` 插值。
"""

from .errors import JzySyntaxError

KEYWORDS = {
    "let", "const", "fn", "struct", "if", "elif", "else", "while", "for", "in",
    "break", "continue", "return", "loop", "when", "try", "catch", "throw",
    "include", "true", "false", "nil", "and", "or", "not",
}

OPERATORS = [
    "..=", "...", "|>", "->", "=>", "==", "!=", "<=", ">=", "//", "+=", "-=",
    "*=", "/=", "..",
    "+", "-", "*", "/", "%", "(", ")", "[", "]", "{", "}", ",", ";", ":", ".",
    "=", "<", ">",
]

ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "0": "\0", "{": "{"}


class Token:
    __slots__ = ("kind", "value", "line", "col")

    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.kind!r}, {self.value!r}, line={self.line})"


class Lexer:
    def __init__(self, src, filename="<script>"):
        self.src = src
        self.filename = filename
        self.i = 0
        self.line = 1
        self.col = 1
        self.n = len(src)

    def error(self, msg, line=None, col=None):
        raise JzySyntaxError(msg, line or self.line, col or self.col, self.filename)

    def advance(self, k=1):
        for _ in range(k):
            if self.i < self.n:
                if self.src[self.i] == "\n":
                    self.line += 1
                    self.col = 1
                else:
                    self.col += 1
                self.i += 1

    def at(self, offset=0):
        j = self.i + offset
        return self.src[j] if j < self.n else ""

    def tokenize(self):
        toks = []
        while True:
            self.skip_space()
            if self.i >= self.n:
                toks.append(Token("eof", None, self.line, self.col))
                return toks
            c = self.at()
            line, col = self.line, self.col
            if c.isdigit():
                toks.append(self.scan_number(line, col))
            elif c == '"':
                toks.append(self.scan_string(line, col))
            elif c.isalpha() or c == "_":
                toks.append(self.scan_ident(line, col))
            else:
                toks.append(self.scan_operator(line, col))

    def skip_space(self):
        while self.i < self.n:
            c = self.at()
            if c in " \t\r\n":
                self.advance()
            elif c == "#":
                while self.i < self.n and self.at() != "\n":
                    self.advance()
            elif c == "/" and self.at(1) == "*":
                start = self.line
                self.advance(2)
                while self.i < self.n and not (self.at() == "*" and self.at(1) == "/"):
                    self.advance()
                if self.i >= self.n:
                    self.error("块注释没有闭合", start)
                self.advance(2)
            else:
                return

    def scan_number(self, line, col):
        start = self.i
        while self.at().isdigit():
            self.advance()
        is_float = False
        if self.at() == "." and self.at(1).isdigit():
            is_float = True
            self.advance()
            while self.at().isdigit():
                self.advance()
        if self.at() in ("e", "E"):
            save = self.i
            self.advance()
            if self.at() in ("+", "-"):
                self.advance()
            if self.at().isdigit():
                is_float = True
                while self.at().isdigit():
                    self.advance()
            else:
                self.i = save
        text = self.src[start:self.i]
        if is_float:
            return Token("float", float(text), line, col)
        return Token("int", int(text), line, col)

    def scan_ident(self, line, col):
        start = self.i
        while self.at().isalnum() or self.at() == "_":
            self.advance()
        text = self.src[start:self.i]
        if text in KEYWORDS:
            return Token(text, text, line, col)
        return Token("ident", text, line, col)

    def scan_operator(self, line, col):
        for op in OPERATORS:
            if self.src.startswith(op, self.i):
                if op == "...":
                    continue
                self.advance(len(op))
                return Token(op, op, line, col)
        self.error(f"无法识别的字符 '{self.at()}'")

    def scan_string(self, line, col):
        parts = []
        buf = []

        def flush():
            if buf:
                parts.append(("lit", "".join(buf)))
                buf.clear()

        self.advance()
        while True:
            if self.i >= self.n:
                self.error("字符串没有闭合", line, col)
            c = self.at()
            if c == '"':
                self.advance()
                break
            if c == "\\":
                nxt = self.at(1)
                if nxt not in ESCAPES:
                    self.error(f"无效的转义字符 '\\{nxt}'")
                buf.append(ESCAPES[nxt])
                self.advance(2)
                continue
            if c == "#" and self.at(1) == "{":
                flush()
                eline, ecol = self.line, self.col
                self.advance(2)
                expr_src = self.read_interp(eline, ecol)
                parts.append(("expr", expr_src, eline, ecol))
                continue
            buf.append(c)
            self.advance()
        flush()
        return Token("str", parts, line, col)

    def read_interp(self, line, col):
        start = self.i
        depth = 1
        while self.i < self.n:
            c = self.at()
            if c == '"':
                self.advance()
                while self.i < self.n and self.at() != '"':
                    if self.at() == "\\":
                        self.advance()
                    self.advance()
                self.advance()
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    text = self.src[start:self.i]
                    self.advance()
                    return text
            self.advance()
        self.error("字符串插值没有闭合", line, col)
