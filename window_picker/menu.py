"""Vim-подобное терминальное меню на curses."""

import curses
import shlex


def put(stdscr, y, text, width):
    """addstr, который не падает на широких символах и краях экрана."""
    try:
        stdscr.addstr(y, 0, text[: max(width - 1, 0)])
    except curses.error:
        pass


def first_word(query):
    try:
        parts = shlex.split(query)
        return parts[0] if parts else ""
    except ValueError:
        words = query.split(maxsplit=1)
        return words[0] if words else ""


def accept(names, shown, sel, query, moved, command_mode):
    """Что вернуть по Enter: индекс окна, argv команды или None."""
    chosen = names[shown[sel]] if shown else None
    if not command_mode:
        return shown[sel] if shown else None
    try:
        argv = shlex.split(query)
    except ValueError:
        return None
    if argv:
        # набрана часть имени (или выбрано стрелками) -> берём пункт из списка
        if chosen and (moved or argv[0] not in names):
            argv[0] = chosen
        return argv
    return [chosen] if chosen else None


def menu(stdscr, title, names, *, command_mode=False, rename_enabled=False):
    """Возвращает индекс окна, команду argv, действие rename или None."""
    curses.start_color()
    curses.use_default_colors()
    try:
        curses.set_escdelay(25)
    except (AttributeError, curses.error):
        pass
    stdscr.bkgd(" ", curses.color_pair(0))
    stdscr.keypad(True)

    query, sel, top, moved, insert = "", 0, 0, False, True
    renaming, rename_text = False, ""

    while True:
        flt = first_word(query) if command_mode else query
        shown = [i for i, name in enumerate(names) if flt.casefold() in name.casefold()]

        sel = min(sel, max(len(shown) - 1, 0))
        height, width = stdscr.getmaxyx()
        view = max(height - 2, 1)
        if sel < top:
            top = sel
        if sel >= top + view:
            top = sel - view + 1

        stdscr.erase()
        prompt = (
            f"Rename > {rename_text}"
            if renaming
            else f"{title} > {query}"
        )
        put(stdscr, 0, prompt, width)

        for y, index in enumerate(shown[top:top + view]):
            marker = ">" if top + y == sel else " "
            put(stdscr, y + 1, f"{marker} {names[index]}", width)

        if not shown and height > 2:
            message = (
                "  (нет совпадений)"
                if command_mode
                else "  (ничего не найдено)"
            )
            put(stdscr, 1, message, width)

        if height > 1:
            if renaming:
                footer = "-- RENAME --  Enter сохранить  Esc отмена  Ctrl+u очистить"
            elif insert:
                footer = "-- INSERT --  Esc обзор  Enter выбор  Tab дополнить"
            else:
                footer = "-- NORMAL --  j/k  l выбор  r имя  i поиск  g/G  q выход"
            put(stdscr, height - 1, footer, width)

        try:
            curses.curs_set(1 if insert or renaming else 0)
            stdscr.move(0, min(len(prompt), max(width - 1, 0)))
        except curses.error:
            pass
        stdscr.refresh()

        if renaming:
            key = stdscr.get_wch()
            if key in ("\n", "\r") or key == curses.KEY_ENTER:
                if shown:
                    return ("rename", shown[sel], rename_text)
                renaming = False
            elif key == "\x1b":
                renaming = False
            elif key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
                rename_text = rename_text[:-1]
            elif key == "\x15":  # Ctrl+U
                rename_text = ""
            elif isinstance(key, str) and key.isprintable():
                rename_text += key
            continue

        before = query
        key = stdscr.get_wch()

        is_enter = (
            key in ("\n", "\r")
            or key == curses.KEY_ENTER
            or (not insert and key == "l")
        )
        is_down = (
            key in (curses.KEY_DOWN, "\x0e")
            or (not insert and key == "j")
        )
        is_up = (
            key in (curses.KEY_UP, "\x10")
            or (not insert and key == "k")
        )

        if is_enter:
            result = accept(names, shown, sel, query, moved, command_mode)
            if result is not None:
                return result

        elif is_down:
            sel = min(sel + 1, max(len(shown) - 1, 0))
            moved = True

        elif is_up:
            sel = max(sel - 1, 0)
            moved = True

        elif insert:
            if key == "\x1b":
                insert = False
            elif key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
                query = query[:-1]
            elif key == "\x15":  # Ctrl+U
                query = ""
            elif key == "\t" and command_mode and shown:
                name = names[shown[sel]]
                _, separator, args = query.partition(" ")
                query = name + (separator + args if separator else "")
            elif isinstance(key, str) and key.isprintable():
                query += key

        else:  # NORMAL
            if key in ("i", "a", "/"):
                insert = True
            elif key == "r" and rename_enabled and shown:
                renaming = True
                rename_text = names[shown[sel]]
            elif key == "g":
                sel, top, moved = 0, 0, True
            elif key == "G":
                sel, moved = max(len(shown) - 1, 0), True
            elif key in ("q", "\x1b"):
                return None

        if query != before:
            sel, top, moved = 0, 0, False
