"""Получение списка окон и операции с рабочими пространствами i3."""

from .i3 import i3, i3_json
from .window_names import load_window_names, prune_window_names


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

    for node in walk(tree):
        if node.get("type") != "con" or node.get("window") is None:
            continue

        # X11 window id остаётся неизменным, пока живёт само окно.
        window_id = str(node["window"])
        if node["id"] == current:
            continue
        properties = node.get("window_properties") or {}
        # Не скрываем обычные окна приложений с тем же WM_CLASS general;
        # наше меню создаётся с обоими значениями, равными CLASS.
        if properties.get("class") == CLASS and properties.get("instance") == CLASS:
            continue

        title = names.get(window_id, node.get("name") or "")
        result.append((node["id"], window_id, title))

    # Переиспользуем уже полученное дерево: второй IPC-запрос не нужен.
    # Callback остаётся под lock хранилища, но теперь он только обходит данные.
    live_ids = {
        str(node["window"])
        for node in walk(tree)
        if node.get("type") == "con" and node.get("window") is not None
    }
    prune_window_names(lambda: live_ids)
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
