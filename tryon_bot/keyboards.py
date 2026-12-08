"""Кнопки бота и разбор нажатий на них.
Автор: Цветков Влад.
"""

from telebot import types

from tryon_bot.errors import TryOnBotError

MAX_CALLBACK_BYTES = 64


class KeyboardError(TryOnBotError):
    """Ошибка при создании кнопок или разборе нажатия."""


def make_callback(prefix, value):
    """Составляет ``callback_data`` кнопки.

    Args:
        prefix (str): Шаг диалога, например "gender".
        value (str): Выбранное значение, например "male".

    Returns:
        str: Строка вида "gender:male".

    Raises:
        KeyboardError: Если строка длиннее, чем разрешает Telegram.
    """
    data = f"{prefix}:{value}"
    # Telegram ограничивает callback_data 64 байтами, а не символами.
    if len(data.encode("utf-8")) > MAX_CALLBACK_BYTES:
        raise KeyboardError("Слишком длинные данные кнопки.")
    return data


def make_choice_keyboard(options, prefix, row_width=2):
    """Создаёт кнопки выбора одного варианта.

    Args:
        options (dict[str, str]): Значение кнопки -> текст на кнопке.
        prefix (str): Шаг диалога для "callback_data".
        row_width (int): Сколько кнопок в одном ряду.

    Returns:
        types.InlineKeyboardMarkup: Клавиатура с кнопками.

    Raises:
        KeyboardError: Если вариантов нет.
    """
    if not options:
        raise KeyboardError("Нет вариантов для кнопок.")
    keyboard = types.InlineKeyboardMarkup(row_width=row_width)
    keyboard.add(*(
        types.InlineKeyboardButton(
            text, callback_data=make_callback(prefix, key)
        )
        for key, text in options.items()
    ))
    return keyboard


def make_action_keyboard(actions):
    """Создаёт кнопки действий, по одной в ряду.

    Args:
        actions (list[tuple[str, str]]): Пары (текст, callback_data).

    Returns:
        types.InlineKeyboardMarkup: Клавиатура с кнопками.

    Raises:
        KeyboardError: Если действий нет.
    """
    if not actions:
        raise KeyboardError("Нет действий для кнопок.")
    keyboard = types.InlineKeyboardMarkup()
    for text, data in actions:
        keyboard.add(types.InlineKeyboardButton(text, callback_data=data))
    return keyboard


def parse_callback(data, prefix):
    """Достаёт значение из "callback_data" нажатой кнопки.

    Args:
        data (str | None): Данные кнопки, например "gender:male".
        prefix (str): Ожидаемый шаг диалога, например "gender".

    Returns:
        str: Значение, например "male".

    Raises:
        KeyboardError: Если префикс не совпадает или значения нет.
    """
    head, separator, value = (data or "").partition(":")
    if head != prefix or not separator or not value:
        raise KeyboardError("Неизвестная кнопка, начни заново: /start")
    return value
