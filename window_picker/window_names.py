"""Хранение пользовательских имён окон."""

import json
import os

from .desktop import notify


def window_names_path():
    """Возвращает путь к файлу пользовательских имён окон."""
    config_home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(config_home, "window-picker", "window-names.json")


def load_window_names():
    """Загружает словарь {X11 window id: пользовательское имя}."""
    try:
        with open(window_names_path(), encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            raise ValueError("ожидался JSON-объект")
        return {
            str(key): value
            for key, value in data.items()
            if isinstance(value, str) and value
        }
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        notify(f"Не удалось прочитать имена окон: {error}")
        return {}


def save_window_names(names):
    """Атомарно сохраняет имена окон в конфиге пользователя."""
    path = window_names_path()
    directory = os.path.dirname(path)
    temp_path = f"{path}.{os.getpid()}.tmp"
    try:
        os.makedirs(directory, mode=0o700, exist_ok=True)
        fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(names, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temp_path, path)
        return True
    except OSError as error:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        notify(f"Не удалось сохранить имена окон: {error}")
        return False


def rename_window(window_id, title):
    """Сохраняет подпись окна; пустое имя удаляет пользовательскую подпись."""
    names = load_window_names()
    key = str(window_id)
    if title:
        names[key] = title
    else:
        names.pop(key, None)
    return save_window_names(names)
