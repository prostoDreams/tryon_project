"""Тесты подбора манекенов. Автор: Асадбек."""

from pathlib import Path

import pytest

from tryon_bot import avatars
from tryon_bot.avatars import AvatarError, BodyParamsError

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_parse_body_value_ok():
    assert avatars.parse_body_value(" 175 ", (155, 185), "см") == 175


@pytest.mark.parametrize("text", ["abc", "", "17.5", None])
def test_parse_body_value_not_number(text):
    with pytest.raises(BodyParamsError):
        avatars.parse_body_value(text, (155, 185), "см")


@pytest.mark.parametrize("text", ["154", "186"])
def test_parse_body_value_out_of_range(text):
    with pytest.raises(BodyParamsError):
        avatars.parse_body_value(text, (155, 185), "см")


@pytest.mark.parametrize("value, options, expected", [
    (182, avatars.HEIGHTS, 180),
    (164, avatars.HEIGHTS, 160),
    (165, avatars.HEIGHTS, 170),
    (67, avatars.WEIGHTS, 65),
    (70, avatars.WEIGHTS, 75),
])
def test_round_to_nearest_ok(value, options, expected):
    assert avatars.round_to_nearest(value, options) == expected


def test_round_to_nearest_empty():
    with pytest.raises(AvatarError):
        avatars.round_to_nearest(170, ())


def test_pick_template_ok():
    assert avatars.pick_template("female", 182, 68) == (180, 65)


def test_pick_template_bad_gender():
    with pytest.raises(BodyParamsError):
        avatars.pick_template("robot", 170, 65)


def test_get_avatar_path_ok(tmp_path):
    (tmp_path / "male_h170_w65.png").write_bytes(b"png")
    path = avatars.get_avatar_path(tmp_path, "male", 170, 65)
    assert path.name == "male_h170_w65.png"


def test_get_avatar_path_missing(tmp_path):
    with pytest.raises(AvatarError):
        avatars.get_avatar_path(tmp_path, "male", 170, 65)


def test_find_missing_avatars_all_in_project():
    assert avatars.find_missing_avatars(PROJECT_ROOT / "avatars") == []


def test_find_missing_avatars_partial(tmp_path):
    (tmp_path / "male_h170_w65.png").write_bytes(b"png")
    assert len(avatars.find_missing_avatars(tmp_path)) == 23


def test_find_missing_avatars_no_folder(tmp_path):
    with pytest.raises(AvatarError):
        avatars.find_missing_avatars(tmp_path / "nope")
