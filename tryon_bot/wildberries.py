"""скачиваем картинку товара с вайлдберриз по ссылке.

автор: Николай.

сам сайт вайлдберриз не пускает ботов, поэтому страницу товара открыть
нельзя. зато картинки лежат на серверах basket-NN.wbbasket.ru, и их адрес
можно собрать по артикулу из ссылки.
"""

import re

import requests

from tryon_bot.errors import TryOnBotError

MAX_BASKET = 99
TIMEOUT_SECONDS = 10
LINK_PATTERN = re.compile(r"https?://(www\.)?wildberries\.ru/")


class WildberriesError(TryOnBotError):
    """ошибка, когда не получилось достать картинку с вайлдберриз."""


def is_wb_link(text):
    """проверяет, что текст - это ссылка на вайлдберриз.

    Args:
        text(строка или ничего): сообщение пользователя.

    Returns:
        да или нет: True, если это ссылка на wildberries.ru.
    """
    return bool(text) and bool(LINK_PATTERN.match(text.strip()))


def extract_article(link):
    """достаёт из ссылки артикул товара.

    Args:
        link(строка): ссылка, например
            https://www.wildberries.ru/catalog/12345678/detail.aspx.

    Returns:
        число: артикул товара.

    Raises:
        WildberriesError: если это не ссылка на товар с вайлдберриз.
    """
    if not is_wb_link(link):
        raise WildberriesError("Это не ссылка на Wildberries.")
    found = re.search(r"/catalog/(\d+)", link)
    if found is None:
        raise WildberriesError(
            "В ссылке нет артикула. Нужна ссылка вида "
            "wildberries.ru/catalog/12345678/detail.aspx."
        )
    return int(found.group(1))


# заимствование (начало): схема адресов картинок вайлдберриз взята из
# открытых обсуждений устройства их cdn. это не официальное api.
def build_image_url(article, basket):
    """собирает адрес главной картинки товара на сервере basket.

    Args:
        article(число): артикул товара.
        basket(число): номер сервера от 1 до MAX_BASKET.

    Returns:
        строка: адрес картинки.

    Raises:
        WildberriesError: если артикул или номер сервера неправильные.
    """
    if article <= 0 or not 1 <= basket <= MAX_BASKET:
        raise WildberriesError("Неправильный артикул или номер сервера.")
    vol = article // 100000
    part = article // 1000
    return (
        f"https://basket-{basket:02d}.wbbasket.ru/"
        f"vol{vol}/part{part}/{article}/images/big/1.webp"
    )
# заимствование (конец).


def download_image(link, session=None):
    """скачивает главную картинку товара.

    заранее не знаем, на каком сервере лежит картинка, поэтому пробуем
    все серверы по очереди.

    Args:
        link(строка): ссылка на товар.
        session(сессия requests или ничего): через что делать запросы.
            если не передали, создаём новую.

    Returns:
        байты: картинка.

    Raises:
        WildberriesError: если ссылка неправильная, сайт не отвечает или
            картинку не нашли.
    """
    article = extract_article(link)
    http = session or requests.Session()
    for basket in range(1, MAX_BASKET + 1):
        try:
            response = http.get(
                build_image_url(article, basket), timeout=TIMEOUT_SECONDS
            )
        except requests.RequestException as error:
            raise WildberriesError(
                "Wildberries не отвечает, попробуй позже."
            ) from error
        if response.status_code == 200:
            return response.content
    raise WildberriesError("Не нашёл картинку товара. Пришли фото вещи.")
