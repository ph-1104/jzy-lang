#!/usr/bin/env python3
"""JZY 解释器启动脚本：python jzy.py run <file.jzy>"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from jzy.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
