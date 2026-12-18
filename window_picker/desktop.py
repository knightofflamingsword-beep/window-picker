"""Взаимодействие с рабочим столом: указатель мыши и уведомления."""

import subprocess


def center_pointer():
    """Перемещает указатель в центр активного окна с помощью xdotool.

    Отсутствие xdotool или недоступность геометрии окна не мешают
    основной работе window-picker.
    """
    try:
        geometry = subprocess.run(
            ["xdotool", "getactivewindow", "getwindowgeometry", "--shell"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout

        values = {}
        for line in geometry.splitlines():
            key, separator, value = line.partition("=")
            if separator and key in {"X", "Y", "WIDTH", "HEIGHT"}:
                values[key] = int(value)

        x = values["X"] + values["WIDTH"] // 2
        y = values["Y"] + values["HEIGHT"] // 2

        subprocess.run(
            ["xdotool", "mousemove", str(x), str(y)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError):
        return False


def notify(message):
    """Показывает уведомление; возвращает False, если это не удалось."""
    try:
        result = subprocess.run(
            ["notify-send", "window-picker", message],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        return result.returncode == 0
    except OSError:
        return False
