"""Тесты кнопок.
Автор: Цветков Влад."""

import pytest

from tryon_bot import keyboards
from tryon_bot.keyboards import KeyboardError


def callback_data(keyboard):
    return [
        button.callback_data for row in keyboard.keyboard for button in row
    ]


def test_make_callback_ok():
    assert keyboards.make_callback("gender", "male") == "gender:male"


def test_make_callback_too_long():
    with pytest.raises(KeyboardError):
        keyboards.make_callback("gender", "я" * 40)


def test_make_choice_keyboard_ok():
    keyboard = keyboards.make_choice_keyboard(
        {"male": "Мужской", "female": "Женский"}, "gender"
    )
    assert callback_data(keyboard) == ["gender:male", "gender:female"]


def test_make_choice_keyboard_empty():
    with pytest.raises(KeyboardError):
        keyboards.make_choice_keyboard({}, "gender")


def test_make_action_keyboard_ok():
    keyboard = keyboards.make_action_keyboard(
        [("Ещё раз", "action:generate"), ("Заново", "action:restart")]
    )
    assert len(keyboard.keyboard) == 2
    assert callback_data(keyboard) == ["action:generate", "action:restart"]


def test_make_action_keyboard_empty():
    with pytest.raises(KeyboardError):
        keyboards.make_action_keyboard([])


def test_parse_callback_ok():
    assert keyboards.parse_callback("size:XL", "size") == "XL"


@pytest.mark.parametrize("data", [None, "", "size:", "gender:male", "size"])
def test_parse_callback_bad(data):
    with pytest.raises(KeyboardError):
        keyboards.parse_callback(data, "size")
