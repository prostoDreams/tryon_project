"""Тесты загрузки с Wildberries. Автор: Николай."""

import pytest
import requests

from tryon_bot import wildberries
from tryon_bot.wildberries import WildberriesError

LINK = "https://www.wildberries.ru/catalog/1469913767/detail.aspx"


class FakeResponse:
    """Заглушка ответа сервера."""

    def __init__(self, status_code, content=b""):
        self.status_code = status_code
        self.content = content


class FakeSession:
    """Заглушка сессии: картинка лежит на сервере ``found_on``."""

    def __init__(self, found_on=None, error=None):
        self.found_on = found_on
        self.error = error
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        if self.error is not None:
            raise self.error
        if self.found_on and f"basket-{self.found_on:02d}." in url:
            return FakeResponse(200, b"image")
        return FakeResponse(404)


def test_is_wb_link_true():
    assert wildberries.is_wb_link(LINK)


@pytest.mark.parametrize("text", [None, "", "https://ozon.ru/x", "привет"])
def test_is_wb_link_false(text):
    assert not wildberries.is_wb_link(text)


def test_extract_article_ok():
    assert wildberries.extract_article(LINK) == 1469913767


@pytest.mark.parametrize("link", [
    "https://ozon.ru/catalog/123", "https://www.wildberries.ru/brands/x",
])
def test_extract_article_bad(link):
    with pytest.raises(WildberriesError):
        wildberries.extract_article(link)


def test_build_image_url_ok():
    url = wildberries.build_image_url(1469913767, 47)
    assert url == (
        "https://basket-47.wbbasket.ru/vol14699/part1469913/"
        "1469913767/images/big/1.webp"
    )


@pytest.mark.parametrize("article, basket", [(0, 1), (123, 0), (123, 100)])
def test_build_image_url_bad(article, basket):
    with pytest.raises(WildberriesError):
        wildberries.build_image_url(article, basket)


def test_download_image_ok():
    session = FakeSession(found_on=3)
    assert wildberries.download_image(LINK, session) == b"image"
    assert len(session.urls) == 3


def test_download_image_not_found():
    with pytest.raises(WildberriesError):
        wildberries.download_image(LINK, FakeSession())


def test_download_image_network_error():
    session = FakeSession(error=requests.ConnectionError("no internet"))
    with pytest.raises(WildberriesError):
        wildberries.download_image(LINK, session)
