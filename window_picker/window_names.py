"""Хранение пользовательских имён окон с межпроцессной блокировкой."""

import fcntl
import json
import os
import time
from contextlib import contextmanager

from .desktop import notify
from .i3 import I3Error


LOCK_TIMEOUT = 2.0
LOCK_RETRY_INTERVAL = 0.05


def window_names_path():
    """Возвращает путь к файлу пользовательских имён окон."""
    config_home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(config_home, "window-picker", "window-names.json")


@contextmanager
def _locked_names_file():
    """Блокирует операции изменения имён с ограниченным временем ожидания."""
    path = window_names_path()
    directory = os.path.dirname(path)
    os.makedirs(directory, mode=0o700, exist_ok=True)
    lock_fd = os.open(f"{path}.lock", os.O_CREAT | os.O_RDWR, 0o600)

    with os.fdopen(lock_fd, "r+") as lock_file:
        deadline = time.monotonic() + LOCK_TIMEOUT
        while True:
            try:
                fcntl.flock(
                    lock_file.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB,
                )
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(
                        f"Хранилище имён окон заблокировано более {LOCK_TIMEOUT:g} с"
                    )
                time.sleep(LOCK_RETRY_INTERVAL)

        try:
            yield path
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _load_unlocked(path):
    """Читает JSON; ошибки передаются вызывающему коду для уведомления после unlock."""
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return {}

    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    return {
        str(key): value
        for key, value in data.items()
        if isinstance(value, str) and value
    }


def _save_unlocked(path, names):
    """Атомарно сохраняет JSON; не вызывает внешние процессы под блокировкой."""
    temp_path = f"{path}.{os.getpid()}.tmp"
    try:
        fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(names, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temp_path, path)
        return True
    except OSError:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


def load_window_names():
    """Читает имена без lock-файла: безопасно для read-only конфигурации."""
    try:
        return _load_unlocked(window_names_path())
    except (OSError, ValueError) as error:
        notify(f"Не удалось прочитать имена окон: {error}")
        return {}


def rename_window(window_id, title):
    """Изменяет имя под общей блокировкой; битое хранилище создаётся заново."""
    corrupted = False
    try:
        with _locked_names_file() as path:
            try:
                names = _load_unlocked(path)
            except ValueError:
                # Повреждённый JSON не должен блокировать переименование.
                names = {}
                corrupted = True
                try:
                    os.replace(path, f"{path}.corrupt")
                except OSError:
                    pass

            key = str(window_id)
            if title:
                names[key] = title
            else:
                names.pop(key, None)
            saved = _save_unlocked(path, names)
    except (OSError, ValueError) as error:
        notify(f"Не удалось сохранить имя окна: {error}")
        return False

    if corrupted:
        notify("Хранилище имён окон было повреждено; создано заново.")
    return saved


def prune_window_names(get_live_ids):
    """Удаляет устаревшие записи; best-effort, не мешает открытию меню."""
    try:
        with _locked_names_file() as path:
            names = _load_unlocked(path)
            if not names:
                return False
            live_ids = {str(value) for value in get_live_ids()}
            stale_ids = names.keys() - live_ids
            if not stale_ids:
                return False
            for window_id in stale_ids:
                names.pop(window_id, None)
            return _save_unlocked(path, names)
    except (OSError, ValueError, I3Error):
        # Очистка не обязательна: сбой i3/хранилища не должен ронять меню.
        return False
