"""цензура: проверяем, что прислал пользователь.

автор: Николай.

пропускаем только нормальные картинки не больше 10 мб, не пускаем
сообщения с плохими словами и не даём одному человеку слать запросы
слишком часто.
"""

import re
import time
from collections import defaultdict, deque
from pathlib import Path

from tryon_bot.errors import TryOnBotError

MAX_SIZE = 10 * 1024 * 1024
LIMIT = 5
PERIOD = 60.0


class CensorshipError(TryOnBotError):
    """ошибка, когда запрос не прошёл проверку."""


def get_image_type(img):
    """узнаёт, какого формата картинка: jpeg, png или webp.

    формат видно по первым байтам файла, у каждого он свой.

    Args:
        img(байты): файл картинки.

    Returns:
        строка: "jpeg", "png" или "webp".

    Raises:
        CensorshipError: если это вообще не картинка.
    """
    if img.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if img.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if img[:4] == b"RIFF" and img[8:12] == b"WEBP":
        return "webp"
    raise CensorshipError("Это не картинка. Пришли фото в JPEG, PNG или WebP.")


def check_size(img, max_size=MAX_SIZE):
    """проверяет, что файл не пустой и не слишком большой.

    Args:
        img(байты): файл.
        max_size(число): сколько байт можно максимум.

    Raises:
        CensorshipError: если файл пустой или больше max_size.
    """
    if not img:
        raise CensorshipError("Файл пустой.")
    if len(img) > max_size:
        mb = max_size // (1024 * 1024)
        raise CensorshipError(f"Файл больше {mb} МБ.")


def load_bad_words(path):
    """читает плохие слова из файла.

    в файле по одному слову на строку. пустые строки и строки с "#"
    в начале не считаются.

    Args:
        path(строка или путь): где лежит файл.

    Returns:
        набор строк: слова маленькими буквами.

    Raises:
        CensorshipError: если файл не получилось открыть.
    """
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise CensorshipError(
            f"Не удалось прочитать список слов: {Path(path).as_posix()}."
        ) from error
    return {
        line.strip().lower()
        for line in lines
        if line.strip() and not line.strip().startswith("#")
    }


def find_bad_words(text, bad_words):
    """ищет в тексте плохие слова.

    Args:
        text(строка): текст сообщения.
        bad_words(набор строк): плохие слова маленькими буквами.

    Returns:
        список строк: какие плохие слова нашлись, по алфавиту. если ни
        одного, то пустой список.
    """
    words = set(re.findall(r"\w+", text.lower()))
    return sorted(words & bad_words)


class Censor:
    """проверяет всё, что присылают пользователи.

    Attributes:
        bad_words(набор строк): плохие слова.
        max_size(число): сколько байт может весить картинка.
        limit(число): сколько примерок можно сделать за period секунд.
        period(дробное число): за сколько секунд считаем запросы.
        history(словарь): для каждого пользователя время его последних
            запросов.
    """

    def __init__(self, bad_words, max_size=MAX_SIZE,
                 limit=LIMIT, period=PERIOD):
        """создаёт проверку с нужными настройками.

        Args:
            bad_words(набор строк): плохие слова.
            max_size(число): сколько байт может весить картинка.
            limit(число): сколько примерок можно сделать за period секунд.
            period(дробное число): за сколько секунд считаем запросы.
        """
        self.bad_words = set(bad_words)
        self.max_size = max_size
        self.limit = limit
        self.period = period
        self.history = defaultdict(deque)

    def check_image(self, img):
        """проверяет картинку с вещью.

        Args:
            img(байты): файл картинки.

        Returns:
            строка: формат картинки.

        Raises:
            CensorshipError: если файл пустой, слишком большой или это
                не картинка.
        """
        check_size(img, self.max_size)
        return get_image_type(img)

    def check_text(self, text):
        """проверяет, нет ли в тексте плохих слов.

        Args:
            text(строка или ничего): текст сообщения или подпись к фото.

        Raises:
            CensorshipError: если нашлось плохое слово.
        """
        if text and find_bad_words(text, self.bad_words):
            raise CensorshipError("Запрос содержит запрещённые слова.")

    def check_limit(self, user_id, now=None):
        """проверяет, что человек не шлёт запросы слишком часто.

        Args:
            user_id(число): номер пользователя в телеграме.
            now(дробное число или ничего): текущее время в секундах.
                если не передали, берём настоящее время.

        Raises:
            CensorshipError: если за period секунд уже было limit
                запросов.
        """
        now = time.monotonic() if now is None else now
        times = self.history[user_id]
        while times and now - times[0] >= self.period:
            times.popleft()
        if len(times) >= self.limit:
            wait = int(self.period - (now - times[0])) + 1
            raise CensorshipError(
                f"Слишком много запросов. Подожди {wait} сек."
            )
        times.append(now)
