"""Тесты цензуры запросов. Автор: Николай."""

import pytest

from tryon_bot import censorship
from tryon_bot.censorship import CensorshipError, Censor

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 20
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
WEBP = b"RIFF" + b"\x00" * 4 + b"WEBP" + b"0" * 20


@pytest.mark.parametrize("img, expected", [
    (JPEG, "jpeg"), (PNG, "png"), (WEBP, "webp"),
])
def test_get_image_type_ok(img, expected):
    assert censorship.get_image_type(img) == expected


@pytest.mark.parametrize("img", [b"hello world", b"", b"RIFF0000WAVE"])
def test_get_image_type_bad(img):
    with pytest.raises(CensorshipError):
        censorship.get_image_type(img)


def test_check_size_ok():
    censorship.check_size(JPEG, max_size=100)


@pytest.mark.parametrize("img", [b"", b"0" * 101])
def test_check_size_bad(img):
    with pytest.raises(CensorshipError):
        censorship.check_size(img, max_size=100)


def test_load_bad_words_ok(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("# comment\nNude\n\n  porn  \n", encoding="utf-8")
    assert censorship.load_bad_words(path) == {"nude", "porn"}


def test_load_bad_words_missing(tmp_path):
    with pytest.raises(CensorshipError):
        censorship.load_bad_words(tmp_path / "none.txt")


def test_find_bad_words_found():
    found = censorship.find_bad_words("Худи, NUDE стиль!", {"nude"})
    assert found == ["nude"]


def test_find_bad_words_not_found():
    assert censorship.find_bad_words("синее худи", {"nude"}) == []


def test_filter_check_text_ok():
    Censor({"nude"}).check_text("синее худи")


def test_filter_check_text_banned():
    with pytest.raises(CensorshipError):
        Censor({"nude"}).check_text("nude фото")


def test_filter_check_image_ok():
    assert Censor(set()).check_image(PNG) == "png"


def test_filter_check_image_bad():
    with pytest.raises(CensorshipError):
        Censor(set(), max_size=10).check_image(PNG)


def test_rate_limit_ok():
    content_filter = Censor(set(), limit=2, period=60)
    content_filter.check_limit(1, now=0)
    content_filter.check_limit(1, now=1)
    content_filter.check_limit(2, now=1)


def test_rate_limit_exceeded():
    content_filter = Censor(set(), limit=2, period=60)
    content_filter.check_limit(1, now=0)
    content_filter.check_limit(1, now=1)
    with pytest.raises(CensorshipError):
        content_filter.check_limit(1, now=2)


def test_rate_limit_window_passed():
    content_filter = Censor(set(), limit=1, period=60)
    content_filter.check_limit(1, now=0)
    content_filter.check_limit(1, now=61)
