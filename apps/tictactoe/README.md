# JZY 井字棋

用 JZY 语言写成的完整交互式程序，共 386 行、25 个函数。
它同时是本项目的"应用级验证"：语言能否支撑起一个结构清晰、可测试的真实程序。

## 运行

```bash
python jzy.py run apps/tictactoe/main.jzy
```

自动演示（脚本化输入）：

```bash
python jzy.py run apps/tictactoe/main.jzy < apps/tictactoe/demo_input.txt
```

## 玩法

```
   1 | 2 | 3
  ---+---+---
   4 | 5 | 6
  ---+---+---
   7 | 8 | 9
```

- 输入 1～9 落子，输入 `q` 放弃本局。
- 人机模式：你执 `X` 先手，电脑执 `O`。
- 难度：`easy`（随机）、`normal`（能赢就赢、该堵就堵）、`hard`（极小化极大 + α-β 剪枝，不会输）。
- 战绩保存在 `apps/tictactoe/data/scores.txt`（该目录已被 `.gitignore` 忽略）。

## 结构

| 分层 | 函数 |
| --- | --- |
| 棋盘与判定 | `new_board` `mark_at` `render` `judge` `available_moves` `other_mark` |
| 搜索与难度 | `evaluate` `minimax` `tactical_move` `prefer_position` `best_move` |
| 交互与校验 | `prompt` `read_human_move` `pause` |
| 战绩持久化 | `empty_stats` `load_stats` `save_stats` `show_stats` |
| 流程与菜单 | `finish_game` `play_human` `play_machine` `choose_level` `banner` `menu` `main` |

## 测试

```bash
python apps/tictactoe/selftest.py
```

5 个场景：人机对战、查看战绩、切换难度、非法选项、AI 自我对弈。
