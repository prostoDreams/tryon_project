"""проверка вещи: только верхняя одежда и нормальный размер.

автор: Николай.
"""

import re

from tryon_bot.errors import TryOnBotError

SIZES = ("XS", "S", "M", "L", "XL", "XXL")
CATEGORIES = {
    "tshirt": ("футболка", "t-shirt"),
    "shirt": ("рубашка", "shirt"),
    "hoodie": ("худи", "hoodie"),
    "sweater": ("свитер", "sweater"),
    "jacket": ("куртка", "jacket"),
}
LOWER_WORDS = (
    "брюки", "джинсы", "шорты", "юбка", "штаны", "леггинсы",
    "pants", "jeans", "shorts", "skirt", "trousers",
)
CYRILLIC_LOOKALIKES = str.maketrans("ХМ", "XM")


class ClothesError(TryOnBotError):
    """ошибка, когда вещь не подходит или размер неправильный."""


def clean_size(text):
    """приводит размер к нормальному виду, например " m " в "M".

    Args:
        text(строка): размер, который прислали.

    Returns:
        строка: размер из SIZES.

    Raises:
        ClothesError: если такого размера нет.
    """
    if not isinstance(text, str):
        raise ClothesError("Выбери размер кнопкой.")
    size = text.strip().upper().translate(CYRILLIC_LOOKALIKES)
    if size not in SIZES:
        raise ClothesError(f"Размер должен быть одним из: {', '.join(SIZES)}.")
    return size


def get_category_name(category):
    """возвращает название вещи по-русски, например "худи".

    Args:
        category(строка): ключ из CATEGORIES, например "hoodie".

    Returns:
        строка: название вещи.

    Raises:
        ClothesError: если это не верхняя одежда.
    """
    if category not in CATEGORIES:
        raise ClothesError("Поддерживается только верхняя одежда.")
    return CATEGORIES[category][0]


def check_top_only(text):
    """проверяет, что в подписи нет штанов, юбок и другой нижней одежды.

    Args:
        text(строка или ничего): подпись к фото или текст сообщения.

    Raises:
        ClothesError: если в тексте есть нижняя одежда.
    """
    if not text:
        return
    words = set(re.findall(r"\w+", text.lower()))
    if words & set(LOWER_WORDS):
        raise ClothesError(
            "Бот примеряет только верхнюю одежду: футболки, худи, куртки."
        )


def make_description(category, size):
    """делает описание вещи для нейросети, например "hoodie, size M".

    Args:
        category(строка): ключ из CATEGORIES.
        size(строка): размер вещи.

    Returns:
        строка: описание на английском.

    Raises:
        ClothesError: если вещь или размер неправильные.
    """
    get_category_name(category)
    return f"{CATEGORIES[category][1]}, size {clean_size(size)}"
