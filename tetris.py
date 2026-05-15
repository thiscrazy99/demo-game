#!/usr/bin/env python3
"""
俄罗斯方块
- 优先使用 tkinter 图形窗口（需 Python 带 Tcl/Tk，例如 brew install python-tk@3.14）
- 若无 tkinter，则自动使用终端 curses 模式（Homebrew Python 通常可用）
控制: ← → 移动, ↑ 旋转, ↓ 加速下落, 空格 瞬间落地, P 暂停, R 重新开始, Esc 退出
"""

from __future__ import annotations

import random
import time
from typing import List, Tuple

# 网格与画布（tkinter）
CELL = 32
SIDEBAR = 200
COLS, ROWS = 10, 20
WIDTH = COLS * CELL + SIDEBAR
HEIGHT = ROWS * CELL

BLACK = "#0f0f14"
GRID_LINE = "#282838"
BG_PANEL = "#191923"
TEXT_COLOR = "#dcdce6"

COLORS: List[str] = [
    "#00f0f0",
    "#f0f000",
    "#b400ff",
    "#00f050",
    "#f03232",
    "#0050f0",
    "#f08c00",
]

SHAPES: List[List[Tuple[int, int]]] = [
    [(0, 0), (0, 1), (0, 2), (0, 3)],
    [(0, 0), (0, 1), (1, 0), (1, 1)],
    [(0, 1), (1, 0), (1, 1), (1, 2)],
    [(0, 1), (0, 2), (1, 0), (1, 1)],
    [(0, 0), (0, 1), (1, 1), (1, 2)],
    [(0, 0), (1, 0), (1, 1), (1, 2)],
    [(0, 2), (1, 0), (1, 1), (1, 2)],
]


class Piece:
    def __init__(self, shape_id: int) -> None:
        self.shape_id = shape_id
        self.cells = [tuple(x) for x in SHAPES[shape_id]]
        self.color = COLORS[shape_id]
        self.row = 0
        self.col = COLS // 2 - 2

    def positions(self) -> List[Tuple[int, int]]:
        return [(self.row + r, self.col + c) for r, c in self.cells]

    def rotate(self) -> None:
        if self.shape_id == 1:
            return
        dr0, dc0 = self.cells[0]
        self.cells = [
            (dr0 + (dc - dc0), dc0 - (dr - dr0)) for dr, dc in self.cells
        ]


class TetrisGame:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.grid: List[List[str | None]] = [
            [None for _ in range(COLS)] for _ in range(ROWS)
        ]
        self.current: Piece | None = None
        self.next_id = random.randint(0, len(SHAPES) - 1)
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self._update_fall_speed()
        self._spawn()

    def _spawn(self) -> None:
        sid = self.next_id
        self.next_id = random.randint(0, len(SHAPES) - 1)
        p = Piece(sid)
        if self._collides(p):
            self.game_over = True
            self.current = None
            return
        self.current = p
        self._update_fall_speed()

    def _update_fall_speed(self) -> None:
        self._fall_ms = max(120, 800 - (self.level - 1) * 70)

    def _collides(self, piece: Piece, row_off: int = 0, col_off: int = 0) -> bool:
        for r, c in piece.positions():
            rr, cc = r + row_off, c + col_off
            if cc < 0 or cc >= COLS or rr >= ROWS:
                return True
            if rr >= 0 and self.grid[rr][cc] is not None:
                return True
        return False

    def try_move(self, dr: int, dc: int) -> bool:
        if self.game_over or self.paused or not self.current:
            return False
        p = self.current
        if not self._collides(p, dr, dc):
            p.row += dr
            p.col += dc
            return True
        return False

    def try_rotate(self) -> bool:
        if self.game_over or self.paused or not self.current:
            return False
        p = self.current
        old = [tuple(x) for x in p.cells]
        p.rotate()
        for k in (0, -1, 1, -2, 2):
            if not self._collides(p, 0, k):
                p.col += k
                return True
        p.cells = list(old)
        return False

    def lock_and_clear(self) -> None:
        if not self.current:
            return
        p = self.current
        for r, c in p.positions():
            if 0 <= r < ROWS and 0 <= c < COLS:
                self.grid[r][c] = p.color
        self.current = None
        new_grid: List[List[str | None]] = []
        cleared = 0
        for row in self.grid:
            if all(cell is not None for cell in row):
                cleared += 1
            else:
                new_grid.append(row)
        for _ in range(cleared):
            new_grid.insert(0, [None for _ in range(COLS)])
        self.grid = new_grid
        if cleared:
            self.lines += cleared
            points = {1: 100, 2: 300, 3: 500, 4: 800}.get(cleared, 800)
            self.score += points * self.level
            self.level = 1 + self.lines // 10
            self._update_fall_speed()
        self._spawn()

    def tick_fall(self) -> None:
        if self.game_over or self.paused or not self.current:
            return
        if not self.try_move(1, 0):
            self.lock_and_clear()

    def hard_drop(self) -> None:
        if self.game_over or self.paused or not self.current:
            return
        while self.try_move(1, 0):
            self.score += 2
        self.lock_and_clear()

    def toggle_pause(self) -> None:
        if not self.game_over:
            self.paused = not self.paused


def _color_pair_index(hex_color: str | None) -> int:
    if not hex_color:
        return 0
    try:
        return COLORS.index(hex_color) + 1
    except ValueError:
        return 1


def run_curses() -> None:
    import curses

    def main(stdscr: "curses._CursesWindow") -> None:
        curses.curs_set(0)
        stdscr.nodelay(True)
        stdscr.timeout(30)
        curses.use_default_colors()
        palette = [
            (curses.COLOR_CYAN, -1),
            (curses.COLOR_YELLOW, -1),
            (curses.COLOR_MAGENTA, -1),
            (curses.COLOR_GREEN, -1),
            (curses.COLOR_RED, -1),
            (curses.COLOR_BLUE, -1),
            (curses.COLOR_WHITE, -1),
        ]
        for i, (fg, bg) in enumerate(palette, start=1):
            try:
                curses.init_pair(i, fg, bg)
            except curses.error:
                curses.init_pair(i, fg, 0)

        game = TetrisGame()
        last_tick = time.monotonic()

        def draw() -> None:
            stdscr.erase()
            ox, oy = 0, 0
            for r in range(ROWS):
                stdscr.addstr(oy + r, ox, "|")
                for cc in range(COLS):
                    cell = game.grid[r][cc]
                    ch = "  "
                    attr = curses.A_DIM
                    if cell:
                        ch = "##"
                        attr = curses.color_pair(_color_pair_index(cell))
                    stdscr.addstr(oy + r, ox + 1 + cc * 2, ch, attr)
                stdscr.addstr(oy + r, ox + 1 + COLS * 2, "|")
            stdscr.addstr(oy + ROWS, ox, "+" + "--" * COLS + "+")

            info_x = ox + 2 + COLS * 2 + 1
            row = 0
            lines = [
                "俄罗斯方块 (终端)",
                "",
                f"分数 {game.score}",
                f"行数 {game.lines}",
                f"等级 {game.level}",
                "",
                "← → 移动",
                "↑ 旋转",
                "↓ 软降",
                "空格 硬降",
                "P 暂停",
                "R 重开",
                "Q 退出",
            ]
            for t in lines:
                stdscr.addstr(row, info_x, t[: stdscr.getmaxyx()[1] - info_x - 1])
                row += 1
            row += 1
            stdscr.addstr(row, info_x, "下一个:")
            row += 1
            sid = game.next_id
            for rr, col in SHAPES[sid]:
                stdscr.addstr(
                    row + rr,
                    info_x + col * 2,
                    "##",
                    curses.color_pair(sid + 1),
                )
            if game.game_over:
                stdscr.addstr(row + 5, info_x, "游戏结束 — R 重开")
            elif game.paused:
                stdscr.addstr(row + 5, info_x, "已暂停")

            if game.current:
                ghost = Piece(game.current.shape_id)
                ghost.row = game.current.row
                ghost.col = game.current.col
                ghost.cells = list(game.current.cells)
                while not game._collides(ghost, 1, 0):
                    ghost.row += 1
                for r, col in ghost.positions():
                    if r >= 0:
                        stdscr.addstr(
                            oy + r,
                            ox + 1 + col * 2,
                            "..",
                            curses.A_DIM,
                        )
                for r, col in game.current.positions():
                    if r >= 0:
                        stdscr.addstr(
                            oy + r,
                            ox + 1 + col * 2,
                            "##",
                            curses.color_pair(_color_pair_index(game.current.color)),
                        )
            stdscr.refresh()

        while True:
            key = stdscr.getch()
            if key in (ord("q"), ord("Q")):
                break
            if key == 27:
                break
            if key in (ord("r"), ord("R")):
                game.reset()
                last_tick = time.monotonic()
            elif key in (ord("p"), ord("P")):
                game.toggle_pause()
            elif key == curses.KEY_LEFT:
                game.try_move(0, -1)
            elif key == curses.KEY_RIGHT:
                game.try_move(0, 1)
            elif key == curses.KEY_DOWN:
                if game.try_move(1, 0):
                    game.score += 1
            elif key == curses.KEY_UP:
                game.try_rotate()
            elif key == ord(" "):
                game.hard_drop()
                last_tick = time.monotonic()

            now = time.monotonic()
            if not game.paused and not game.game_over:
                if now - last_tick >= game._fall_ms / 1000.0:
                    game.tick_fall()
                    last_tick = now

            draw()

    curses.wrapper(main)


def _run_tkinter() -> None:
    import tkinter as tk
    from tkinter import font as tkfont

    class TetrisApp:
        def __init__(self) -> None:
            self.root = tk.Tk()
            self.root.title("俄罗斯方块 Tetris")
            self.root.resizable(False, False)
            self.canvas = tk.Canvas(
                self.root, width=WIDTH, height=HEIGHT, highlightthickness=0, bg=BLACK
            )
            self.canvas.pack()
            self.game = TetrisGame()
            self._font = tkfont.Font(family="PingFang SC", size=14)
            self._font_small = tkfont.Font(family="PingFang SC", size=12)
            self.root.bind("<KeyPress>", self._on_key)
            self._after_id: str | None = None
            self._schedule_fall()

        def _schedule_fall(self) -> None:
            if self._after_id is not None:
                self.root.after_cancel(self._after_id)
            self._after_id = self.root.after(self.game._fall_ms, self._fall_tick)

        def _fall_tick(self) -> None:
            self.game.tick_fall()
            self._draw()
            self._schedule_fall()

        def _on_key(self, event: tk.Event) -> None:  # type: ignore[name-defined]
            keysym = event.keysym
            if keysym == "Escape":
                self.root.quit()
                return
            if keysym == "r" or keysym == "R":
                self.game.reset()
                self._schedule_fall()
            elif keysym == "p" or keysym == "P":
                self.game.toggle_pause()
            elif keysym == "Left":
                self.game.try_move(0, -1)
            elif keysym == "Right":
                self.game.try_move(0, 1)
            elif keysym == "Down":
                if self.game.try_move(1, 0):
                    self.game.score += 1
            elif keysym == "Up":
                self.game.try_rotate()
            elif keysym == "space":
                self.game.hard_drop()
                self._schedule_fall()
            self._draw()

        def _draw(self) -> None:
            c = self.canvas
            c.delete("all")
            ox, oy = 0, 0
            for r in range(ROWS):
                for cc in range(COLS):
                    x1 = ox + cc * CELL
                    y1 = oy + r * CELL
                    x2, y2 = x1 + CELL, y1 + CELL
                    cell = self.game.grid[r][cc]
                    if cell:
                        c.create_rectangle(
                            x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill=cell, outline=""
                        )
                    else:
                        c.create_rectangle(x1, y1, x2, y2, outline=GRID_LINE)
            g = self.game
            if g.current:
                ghost = Piece(g.current.shape_id)
                ghost.row = g.current.row
                ghost.col = g.current.col
                ghost.cells = list(g.current.cells)
                while not g._collides(ghost, 1, 0):
                    ghost.row += 1
                for r, col in ghost.positions():
                    if r >= 0:
                        x1 = ox + col * CELL
                        y1 = oy + r * CELL
                        c.create_rectangle(
                            x1 + 4,
                            y1 + 4,
                            x1 + CELL - 4,
                            y1 + CELL - 4,
                            outline=ghost.color,
                            width=2,
                        )
                for r, col in g.current.positions():
                    if r >= 0:
                        x1 = ox + col * CELL
                        y1 = oy + r * CELL
                        c.create_rectangle(
                            x1 + 2,
                            y1 + 2,
                            x1 + CELL - 2,
                            y1 + CELL - 2,
                            fill=g.current.color,
                            outline="",
                        )
            px = COLS * CELL + 12
            py = 20
            c.create_rectangle(COLS * CELL, 0, WIDTH, HEIGHT, fill=BG_PANEL, outline="")
            lines = [
                "俄罗斯方块",
                "",
                f"分数: {g.score}",
                f"行数: {g.lines}",
                f"等级: {g.level}",
                "",
                "操作:",
                "← → 移动",
                "↑ 旋转",
                "↓ 软降",
                "空格 硬降",
                "P 暂停",
                "R 重开",
                "Esc 退出",
            ]
            for line in lines:
                c.create_text(px, py, anchor="nw", text=line, fill=TEXT_COLOR, font=self._font)
                py += 26
            py += 10
            c.create_text(px, py, anchor="nw", text="下一个:", fill=TEXT_COLOR, font=self._font)
            py += 30
            sid = g.next_id
            color = COLORS[sid]
            for r, col in SHAPES[sid]:
                x1 = px + col * 20
                y1 = py + r * 20
                c.create_rectangle(x1, y1, x1 + 18, y1 + 18, fill=color, outline="")
            if g.game_over:
                c.create_text(
                    px, py + 120, anchor="nw", text="游戏结束", fill="#ff5050", font=self._font
                )
                c.create_text(
                    px,
                    py + 150,
                    anchor="nw",
                    text="按 R 重开",
                    fill=TEXT_COLOR,
                    font=self._font_small,
                )
            elif g.paused:
                c.create_text(
                    px, py + 120, anchor="nw", text="已暂停", fill="#ffc850", font=self._font
                )

        def run(self) -> None:
            self._draw()
            self.root.mainloop()

    TetrisApp().run()


def main() -> None:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        run_curses()
        return
    _run_tkinter()


if __name__ == "__main__":
    main()
