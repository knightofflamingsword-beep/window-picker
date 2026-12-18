"""Получение списка окон и операции с рабочими пространствами i3."""

from .i3 import i3, i3_json
from .window_names import load_window_names, save_window_names


CLASS = "window-picker"


def walk(node):
    """Рекурсивно обходит обычные и плавающие контейнеры дерева i3."""
    yield node
    for child in node.get("nodes", []) + node.get("floating_nodes", []):
        yield from walk(child)


def focused_id(tree):
    """Возвращает id сфокусированного контейнера."""
    return next((node["id"] for node in walk(tree) if node.get("focused")), None)


def list_windows(tree, current):
    """Возвращает [(con_id, X11 window id, подпись)] без текущего окна и меню."""
    result = []
    names = load_window_names()
    live_ids = set()

    for node in walk(tree):
        if node.get("type") != "con" or node.get("window") is None:
            continue

        # X11 window id остаётся неизменным, пока живёт само окно.
        window_id = str(node["window"])
        live_ids.add(window_id)

        if node["id"] == current:
            continue
        properties = node.get("window_properties") or {}
        # Не скрываем обычные окна приложений с тем же WM_CLASS general;
        # наше меню создаётся с обоими значениями, равными CLASS.
        if properties.get("class") == CLASS and properties.get("instance") == CLASS:
            continue

        title = names.get(window_id, node.get("name") or "")
        result.append((node["id"], window_id, title))

    # Удаляем записи окон, которые уже закрыты, чтобы не копить мусор.
    stale_ids = names.keys() - live_ids
    if stale_ids:
        for window_id in stale_ids:
            names.pop(window_id, None)
        save_window_names(names)

    return result


def kick():
    """Перемещает текущее окно на первое свободное числовое workspace."""
    used = {
        workspace["num"]
        for workspace in i3_json("get_workspaces")
        if workspace["num"] >= 0
    }
    number = 1
    while number in used:
        number += 1
    i3(f"move container to workspace number {number}")
