"""JZY 语言的错误类型。

分三类：语法错误、运行时错误、以及三个用于控制流跳转的内部信号
（return / break / continue），后者不是真正的错误。
"""


class JzySyntaxError(Exception):
    def __init__(self, message, line=0, col=0, filename=""):
        self.message = message
        self.line = line
        self.col = col
        self.filename = filename
        super().__init__(message)

    def render(self):
        loc = f"{self.filename}:{self.line}:{self.col}" if self.filename else f"第 {self.line} 行"
        return f"[JZY 语法错误] {loc}  {self.message}"


class JzyRuntimeError(Exception):
    def __init__(self, message, line=0, frames=None, payload=None):
        self.message = message
        self.line = line
        self.frames = frames if frames is not None else []
        self.payload = payload
        super().__init__(message)

    def push_frame(self, name, line):
        if len(self.frames) < 32:
            self.frames.append((name, line))

    def render(self):
        head = f"[JZY 运行时错误] 第 {self.line} 行: {self.message}"
        if not self.frames:
            return head
        lines = [head, "  调用栈（由内向外）:"]
        for name, line in self.frames:
            lines.append(f"    在 {name} 中，第 {line} 行")
        return "\n".join(lines)


class ReturnSignal(Exception):
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    __slots__ = ("value",)

    def __init__(self, value=None):
        self.value = value


class ContinueSignal(Exception):
    __slots__ = ()


class JzyExit(Exception):
    __slots__ = ("code",)

    def __init__(self, code=0):
        self.code = code
