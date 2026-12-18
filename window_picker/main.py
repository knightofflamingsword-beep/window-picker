"""Точка координации режимов window-picker."""

import os
import sys
import uuid

import curses

from .applications import run_app_menu
from .desktop import center_pointer, notify
from .i3 import I3Error, i3, i3_json
from .windows import CLASS, focused_id, kick, list_windows
from .menu import menu
from .window_names import rename_window


TITLES = {
    "focus": "Window",
    "move": "Move here",
    "run": "Run",
}


def report_error(message):
    """Показывает ошибку уведомлением или резервно пишет её в stderr."""
    if not notify(message):
        print(f"window-picker: {message}", file=sys.stderr)


def run_windows_menu(mode):
    """Показывает список окон и выполняет выбранное действие."""
    env_current = os.environ.get("WINDOW_PICKER_CURRENT", "")
    if mode == "move" and not env_current:
        report_error("Не задан WINDOW_PICKER_CURRENT; перемещение невозможно.")
        raise SystemExit(1)

    try:
        current = int(env_current) if env_current else None
    except ValueError:
        current = None
        if mode == "move":
            report_error("Некорректный WINDOW_PICKER_CURRENT; перемещение невозможно.")
            raise SystemExit(1)

    if mode == "move" and (current is None or current <= 0):
        report_error("Некорректный WINDOW_PICKER_CURRENT; перемещение невозможно.")
        raise SystemExit(1)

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
        elif mode == "move":
            # Старый глобальный маркер мог остаться после предыдущей версии.
            i3("unmark __i3_move_target")
            # Уникальная метка не позволит двум параллельным меню перепутать окна.
            marker = f"__window_picker_move_{uuid.uuid4().hex}"
            try:
                i3(f"[con_id={current}] mark --add {marker}")
                i3(f"[con_id={selected}] move container to mark {marker}")
            finally:
                # Даже при ошибке команды стараемся убрать временную метку.
                try:
                    i3(f"unmark {marker}")
                except I3Error as error:
                    report_error(f"Не удалось удалить временную метку i3: {error}")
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
    try:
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
    except FileNotFoundError:
        report_error("Не найден Alacritty. Установи alacritty или проверь PATH.")
    except OSError as error:
        report_error(f"Не удалось запустить Alacritty: {error}")


def _main():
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
        raise SystemExit(1)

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


def main():
    try:
        _main()
    except KeyboardInterrupt:
        # Ctrl+C is an ordinary cancellation; curses.wrapper restores the terminal.
        return
    except I3Error as error:
        report_error(str(error))
        raise SystemExit(1)
