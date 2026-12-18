"""Низкоуровневое взаимодействие с i3."""

import json
import subprocess


def i3(*args):
    """Выполняет команду i3-msg и возвращает стандартный вывод."""
    return subprocess.run(
        ["i3-msg", *args], capture_output=True, text=True
    ).stdout


def i3_json(kind):
    """Запрашивает у i3 данные в JSON."""
    return json.loads(i3("-t", kind))
