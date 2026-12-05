"""Подбор шаблона манекена по параметрам фигуры.

Автор: Асадбек.

Для каждого пола есть 12 шаблонов: рост 160, 170, 180 см и вес
55, 65, 75, 85 кг. Введённые рост и вес округляются до ближайшего
шаблона, поэтому погрешность не превышает 5 см и 5 кг.
"""

from pathlib import Path

from tryon_bot.errors import TryOnBotError

GENDERS = {"male": "мужской", "female": "женский"}
HEIGHTS = (160, 170, 180)
WEIGHTS = (55, 65, 75, 85)
HEIGHT_RANGE = (155, 185)
WEIGHT_RANGE = (50, 90)


class BodyParamsError(TryOnBotError):
    """Пользователь ввёл неправильные пол, рост или вес."""


class AvatarError(TryOnBotError):
    """Не удалось найти картинку манекена."""


def parse_body_value(text, value_range, unit):
    """Превращает сообщение пользователя в число и проверяет диапазон.

    Args:
        text (str): Сообщение пользователя, например ``"175"``.
        value_range (tuple[int, int]): Допустимые границы включительно.
        unit (str): Единица измерения для текста ошибки, например ``"см"``.

    Returns:
        int: Введённое число.

    Raises:
        BodyParamsError: Если текст не целое число или число вне диапазона.
    """
    low, high = value_range
    try:
        value = int(text.strip())
    except (ValueError, AttributeError) as error:
        raise BodyParamsError(
            f"Введи целое число от {low} до {high} {unit}."
        ) from error
    if not low <= value <= high:
        raise BodyParamsError(
            f"Поддерживаются значения от {low} до {high} {unit}."
        )
    return value


def round_to_nearest(value, options):
    """Находит в списке значение, ближайшее к заданному.

    Если два значения одинаково близки, выбирается большее.

    Args:
        value (int): Число, которое нужно округлить.
        options (tuple[int, ...]): Допустимые значения шаблонов.

    Returns:
        int: Ближайшее значение из ``options``.

    Raises:
        AvatarError: Если список значений пуст.
    """
    if not options:
        raise AvatarError("Список шаблонов пуст.")
    # Ключ (расстояние, -значение): при равном расстоянии min выберет
    # большее значение, потому что у него меньше -значение.
    return min(options, key=lambda option: (abs(option - value), -option))


def pick_template(gender, height, weight):
    """Подбирает рост и вес шаблона манекена.

    Args:
        gender (str): Ключ пола из ``GENDERS``.
        height (int): Рост пользователя в сантиметрах.
        weight (int): Вес пользователя в килограммах.

    Returns:
        tuple[int, int]: Рост и вес выбранного шаблона.

    Raises:
        BodyParamsError: Если пол неизвестен.
    """
    if gender not in GENDERS:
        raise BodyParamsError("Выбери пол кнопкой.")
    return round_to_nearest(height, HEIGHTS), round_to_nearest(weight, WEIGHTS)


def avatar_file_name(gender, height, weight):
    """Составляет имя файла манекена.

    Args:
        gender (str): Ключ пола, например ``"male"``.
        height (int): Рост шаблона.
        weight (int): Вес шаблона.

    Returns:
        str: Имя файла, например ``"male_h180_w75.png"``.
    """
    return f"{gender}_h{height}_w{weight}.png"


def get_avatar_path(avatars_dir, gender, height, weight):
    """Возвращает путь к картинке манекена и проверяет, что она есть.

    Args:
        avatars_dir (str | Path): Папка с картинками манекенов.
        gender (str): Ключ пола.
        height (int): Рост шаблона.
        weight (int): Вес шаблона.

    Returns:
        Path: Путь к существующему файлу манекена.

    Raises:
        AvatarError: Если файла нет.
    """
    path = Path(avatars_dir) / avatar_file_name(gender, height, weight)
    if not path.is_file():
        raise AvatarError(f"Нет картинки манекена {path.as_posix()}.")
    return path


def find_missing_avatars(avatars_dir):
    """Ищет шаблоны, для которых нет картинки в папке.

    Args:
        avatars_dir (str | Path): Папка с картинками манекенов.

    Returns:
        list[str]: Имена отсутствующих файлов. Пустой список, если все на
        месте.

    Raises:
        AvatarError: Если самой папки нет.
    """
    folder = Path(avatars_dir)
    if not folder.is_dir():
        raise AvatarError(
            f"Папка с манекенами не найдена: {folder.as_posix()}."
        )
    return [
        avatar_file_name(gender, height, weight)
        for gender in GENDERS
        for height in HEIGHTS
        for weight in WEIGHTS
        if not (folder / avatar_file_name(gender, height, weight)).is_file()
    ]
