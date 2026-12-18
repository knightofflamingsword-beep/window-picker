"""Низкоуровневое взаимодействие с i3."""

import json
import subprocess


class I3Error(RuntimeError):
    """Ошибка запуска i3-msg или выполнения команды i3."""


def i3(*args):
    """Выполняет i3-msg, проверяя код выхода и результат команд."""
    try:
        result = subprocess.run(
            ["i3-msg", *args],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise I3Error("Не найдена команда i3-msg. Проверь установку i3.") from error
    except OSError as error:
        raise I3Error(f"Не удалось запустить i3-msg: {error}") from error

    output = result.stdout.strip()
    if result.returncode != 0:
        detail = result.stderr.strip() or output or f"код {result.returncode}"
        raise I3Error(f"i3-msg завершился с ошибкой: {detail}")
    if not output:
        raise I3Error("i3-msg не вернул ответ. Проверь, запущен ли i3.")

    # Запросы IPC (-t get_tree и подобные) возвращают JSON-объект данных.
    # Обычные команды возвращают массив статусов с полем success.
    if not args or args[0] != "-t":
        try:
            response = json.loads(output)
        except json.JSONDecodeError as error:
            raise I3Error(f"i3-msg вернул некорректный ответ: {output}") from error

        if isinstance(response, list):
            failures = [
                str(item.get("error") or "команда отклонена")
                for item in response
                if isinstance(item, dict) and item.get("success") is False
            ]
        elif isinstance(response, dict) and response.get("success") is False:
            failures = [str(response.get("error") or "команда отклонена")]
        else:
            failures = []

        if failures:
            raise I3Error("i3 отклонил команду: " + "; ".join(failures))

    return result.stdout


def i3_json(kind):
    """Запрашивает у i3 данные в JSON."""
    output = i3("-t", kind)
    try:
        return json.loads(output)
    except json.JSONDecodeError as error:
        raise I3Error(
            f"Не удалось прочитать ответ i3 для запроса {kind}: {error}"
        ) from error
