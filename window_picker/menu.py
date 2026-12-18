"""Vim-подобное терминальное меню на curses."""

import curses
import shlex
import unicodedata


def character_width(character):
    """Приблизительная ширина символа в терминальных колонках."""
    category = unicodedata.category(character)
    if category in {"Mn", "Me", "Cf", "Cc", "Cs"}:
        return 0
    # Private-use icons (Co), unassigned code points (Cn) and spacing
    # combining marks (Mc) occupy a terminal column in the target fonts.
    if category.startswith("C") or category == "Mc":
        return 1
    return 2 if unicodedata.east_asian_width(character) in ("W", "F") else 1


def text_width(text):
    """Возвращает ширину строки в терминальных колонках."""
    return sum(character_width(character) for character in text)


def truncate_columns(text, max_columns):
    """Обрезает строку по колонкам терминала, не разрезая широкие символы."""
    if max_columns <= 0:
        return ""

    result = []
    used = 0
    for character in text:
        width = character_width(character)
        if used + width > max_columns:
            break
        result.append(character)
        used += width
    return "".join(result)


def put(stdscr, y, text, width):
    """Выводит строку с учётом ширины символов и правого края экрана."""
    try:
        stdscr.addstr(y, 0, truncate_columns(text, max(width - 1, 0)))
    except curses.error:
        pass


def first_word(query):
    try:
        parts = shlex.split(query)
        return parts[0] if parts else ""
    except ValueError:
        words = query.split(maxsplit=1)
        return words[0] if words else ""


def filter_indices(names, query, *, command_mode=False):
    """Возвращает индексы совпадений; команды сортирует по точности совпадения."""
    flt = first_word(query) if command_mode else query
    shown = [
        index
        for index, name in enumerate(names)
        if flt.casefold() in name.casefold()
    ]

    if command_mode:
        def rank(index):
            name = names[index].casefold()
            needle = flt.casefold()
            if name == needle:
                priority = 0
            elif name.startswith(needle):
                priority = 1
            else:
                priority = 2
            return priority, name

        shown.sort(key=rank)

    return shown


def complete_command(query, name):
    """Заменяет первый argv-элемент, сохраняя аргументы и их quoting."""
    parts = shlex.split(query)
    trailing_whitespace = query[len(query.rstrip()):]
    return shlex.join([name, *parts[1:]]) + trailing_whitespace


def rename_action(names, shown, sel, rename_text):
    """Возвращает действие переименования только при изменённом заголовке."""
    if not shown:
        return None
    index = shown[sel]
    if rename_text == names[index]:
        return None
    return ("rename", index, rename_text)


def accept(names, shown, sel, query, moved, command_mode):
    """Что вернуть по Enter: индекс окна, команду argv или None."""
    chosen = names[shown[sel]] if shown else None
    if not command_mode:
        return shown[sel] if shown else None

    argv = shlex.split(query)
    if argv:
        if chosen:
            if moved:
                argv[0] = chosen
            else:
                # Без явного выбора запускаем введённую команду, а не первый
                # префиксный матч. Точное совпадение нормализуем по регистру,
                # поскольку имена исполняемых файлов в PATH регистрозависимы.
                exact_name = next(
                    (name for name in names if name.casefold() == argv[0].casefold()),
                    None,
                )
                if exact_name is not None:
                    argv[0] = exact_name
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
    status = ""

    while True:
        shown = filter_indices(names, query, command_mode=command_mode)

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
            if status:
                footer = status
            elif renaming:
                footer = "-- RENAME --  Enter сохранить  Esc отмена  Ctrl+u очистить"
            elif insert:
                footer = "-- INSERT --  Esc обзор  Enter выбор"
                if command_mode:
                    footer += "  Tab дополнить"
            else:
                footer = "-- NORMAL --  j/k  l выбор"
                if rename_enabled:
                    footer += "  r имя"
                footer += "  i поиск  g/G  q выход"
            put(stdscr, height - 1, footer, width)

        try:
            curses.curs_set(1 if insert or renaming else 0)
            stdscr.move(0, min(text_width(prompt), max(width - 1, 0)))
        except curses.error:
            pass
        stdscr.refresh()

        if renaming:
            key = stdscr.get_wch()
            status = ""
            if key in ("\n", "\r") or key == curses.KEY_ENTER:
                action = rename_action(names, shown, sel, rename_text)
                if action is not None:
                    return action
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
        status = ""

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
            try:
                result = accept(names, shown, sel, query, moved, command_mode)
            except ValueError as error:
                status = f"Некорректная команда: {error}"
            else:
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
                try:
                    query = complete_command(query, name)
                except ValueError as error:
                    status = f"Некорректная команда: {error}"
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
