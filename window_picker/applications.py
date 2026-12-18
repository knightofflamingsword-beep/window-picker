"""Поиск и запуск исполняемых файлов из PATH."""

import curses
import os
import subprocess

from .desktop import notify
from .menu import menu


def executable_commands():
    """Возвращает отсортированный список исполняемых файлов из PATH."""
    commands = set()
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if not directory:
            continue
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    try:
                        if (
                            entry.is_file(follow_symlinks=True)
                            and os.access(entry.path, os.X_OK)
                        ):
                            commands.add(entry.name)
                    except OSError:
                        continue
        except OSError:
            continue
    return sorted(commands, key=str.casefold)


def run_app_menu(title):
    """Открывает меню запуска приложений и запускает выбранную команду."""
    argv = curses.wrapper(
        menu, title, executable_commands(), command_mode=True
    )
    if argv is None:
        return

    # Не передаём запущенной программе наши служебные переменные.
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("WINDOW_PICKER_")
    }
    try:
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )
    except OSError as error:
        notify(f"Не удалось запустить {argv[0]}: {error.strerror or error}")
