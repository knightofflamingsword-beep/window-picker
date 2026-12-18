"""Точка координации режимов window-picker."""

import os
import subprocess
import sys

import curses

from .applications import run_app_menu
from .desktop import center_pointer
from .i3 import i3, i3_json
from .windows import CLASS, focused_id, kick, list_windows
from .menu import menu
from .window_names import rename_window


TITLES = {
    "focus": "Window",
    "move": "Move here",
    "run": "Run",
}


def run_windows_menu(mode):
    """Показывает список окон и выполняет выбранное действие."""
    env_current = os.environ.get("WINDOW_PICKER_CURRENT", "")
    current = int(env_current) if env_current else None

    while True:
        windows = list_windows(i3_json("get_tree"), current)
        if not windows:
            return

        result = curses.wrapper(
            menu,
            TITLES[mode],
            [name for _, _, name in windows],
            rename_enabled=True,
        )

        if result is None:
            return

        if isinstance(result, tuple) and result[0] == "rename":
            _, index, new_title = result
            if 0 <= index < len(windows):
                rename_window(windows[index][1], new_title)
            # Перечитываем дерево: новое имя сразу появится в списке.
            continue

        selected = windows[result][0]
        if mode == "focus":
            i3(f"[con_id={selected}] focus")
        elif current is not None:
            i3(f"[con_id={current}] mark --add __i3_move_target")
            i3(f"[con_id={selected}] move container to mark __i3_move_target")
            i3("unmark __i3_move_target")
            i3(f"[con_id={current}] focus")

        center_pointer()
        return


def open_menu(mode, current=None):
    """Открывает меню в отдельном окне Alacritty."""
    env = dict(
        os.environ,
        WINDOW_PICKER_INNER="1",
        WINDOW_PICKER_CURRENT="" if current is None else str(current),
    )
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    launcher = os.path.join(project_root, "window-picker")
    os.execvpe(
        "alacritty",
        [
            "alacritty",
            "--class", f"{CLASS},{CLASS}",
            "--title", TITLES[mode],
            "-e", sys.executable, launcher, mode,
        ],
        env,
    )


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "focus"

    if mode == "kick":
        kick()
        center_pointer()
        return

    if mode not in TITLES:
        print(
            f"Usage: {sys.argv[0]} [focus|move|kick|run]",
            file=sys.stderr,
        )
        sys.exit(1)

    if os.environ.get("WINDOW_PICKER_INNER"):
        if mode == "run":
            run_app_menu(TITLES["run"])
        else:
            run_windows_menu(mode)
        return

    if mode == "run":
        open_menu(mode)
        return

    tree = i3_json("get_tree")
    current = focused_id(tree)
    if not list_windows(tree, current):
        return
    open_menu(mode, current)
