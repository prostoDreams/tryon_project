"""Тесты хранения данных пользователей. Автор: Николай."""

import pytest

from tryon_bot.session import Session, SessionError, Sessions


def make_ready_session():
    return Session(
        item=b"img", category="hoodie", size="M", gender="male",
        height=172, weight=68, template_height=170, template_weight=65,
    )


def test_missing_fields_ok():
    session = Session(item=b"img")
    assert session.missing_fields("item", "size") == ["size"]


def test_missing_fields_unknown():
    with pytest.raises(SessionError):
        Session().missing_fields("color")


def test_is_ready_true():
    assert make_ready_session().is_ready()


def test_is_ready_false():
    assert not Session(item=b"img").is_ready()


def test_reset_body():
    session = make_ready_session()
    session.reset_body()
    assert session.item == b"img"
    assert session.missing_fields("gender", "height", "weight") == [
        "gender", "height", "weight",
    ]


def test_store_start_and_get():
    store = Sessions()
    session = store.start(1)
    assert store.get(1) is session


def test_store_get_missing():
    with pytest.raises(SessionError):
        Sessions().get(1)


def test_store_require_ok():
    store = Sessions()
    store.start(1).item = b"img"
    assert store.require(1, "item").item == b"img"


def test_store_require_missing_field():
    store = Sessions()
    store.start(1)
    with pytest.raises(SessionError):
        store.require(1, "item")
