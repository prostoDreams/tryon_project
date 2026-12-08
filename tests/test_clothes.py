"""Тесты проверки вещи. Автор: Николай."""

import pytest

from tryon_bot import clothes
from tryon_bot.clothes import ClothesError


@pytest.mark.parametrize("text, expected", [
    (" m ", "M"), ("xl", "XL"), ("ХL", "XL"), ("М", "M"),
])
def test_clean_size_ok(text, expected):
    assert clothes.clean_size(text) == expected


@pytest.mark.parametrize("text", ["XXXL", "", "42", None])
def test_clean_size_bad(text):
    with pytest.raises(ClothesError):
        clothes.clean_size(text)


def test_get_category_name_ok():
    assert clothes.get_category_name("hoodie") == "худи"


def test_get_category_name_lower_clothes():
    with pytest.raises(ClothesError):
        clothes.get_category_name("pants")


@pytest.mark.parametrize("text", [None, "", "Синее худи", "куртка XL"])
def test_check_top_only_ok(text):
    clothes.check_top_only(text)


@pytest.mark.parametrize("text", ["синие джинсы", "Skirt for summer"])
def test_check_top_only_bad(text):
    with pytest.raises(ClothesError):
        clothes.check_top_only(text)


def test_make_description_ok():
    assert clothes.make_description("jacket", "l") == "jacket, size L"


def test_make_description_bad_size():
    with pytest.raises(ClothesError):
        clothes.make_description("jacket", "huge")
