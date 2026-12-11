"""JZY：一门解释型通用脚本语言。"""

from .cli import main, VERSION
from .parser import parse_file, parse_source

__all__ = ["main", "VERSION", "parse_file", "parse_source"]
