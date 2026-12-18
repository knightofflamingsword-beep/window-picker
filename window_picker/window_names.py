"""Хранение пользовательских имён окон с межпроцессной блокировкой."""

import fcntl
import json
import os
from contextlib import contextmanager

from .desktop import notify


def window_names_path():
    """Возвращает путь к файлу пользовательских имён окон."""
    config_home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(config_home, "window-picker", "window-names.json")


@contextmanager
def _locked_names_file():
    """Блокирует операции чтения/изменения имён между процессами."""
    path = window_names_path()
    directory = os.path.dirname(path)
    os.makedirs(directory, mode=0o700, exist_ok=True)
    lock_fd = os.open(f"{path}.lock", os.O_CREAT | os.O_RDWR, 0o600)

    with os.fdopen(lock_fd, "r+") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield path
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _load_unlocked(path):
    try:
        with open(path, encoding="utf-8") as file:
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


def _save_unlocked(path, names):
    temp_path = f"{path}.{os.getpid()}.tmp"
    try:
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


def load_window_names():
    """Загружает словарь {X11 window id: пользовательское имя}."""
    try:
        with _locked_names_file() as path:
            return _load_unlocked(path)
    except OSError as error:
        notify(f"Не удалось открыть хранилище имён окон: {error}")
        return {}


def save_window_names(names):
    """Атомарно сохраняет имена окон."""
    try:
        with _locked_names_file() as path:
            return _save_unlocked(path, names)
    except OSError as error:
        notify(f"Не удалось сохранить имена окон: {error}")
        return False


def rename_window(window_id, title):
    """Изменяет имя под общей блокировкой, не теряя параллельные переименования."""
    try:
        with _locked_names_file() as path:
            names = _load_unlocked(path)
            key = str(window_id)
            if title:
                names[key] = title
            else:
                names.pop(key, None)
            return _save_unlocked(path, names)
    except OSError as error:
        notify(f"Не удалось сохранить имя окна: {error}")
        return False


def prune_window_names(live_ids):
    """Удаляет устаревшие записи под той же блокировкой, что и переименование."""
    try:
        with _locked_names_file() as path:
            names = _load_unlocked(path)
            stale_ids = names.keys() - {str(value) for value in live_ids}
            if not stale_ids:
                return False
            for window_id in stale_ids:
                names.pop(window_id, None)
            return _save_unlocked(path, names)
    except OSError as error:
        notify(f"Не удалось очистить имена окон: {error}")
        return False
