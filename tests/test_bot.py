"""Тесты диалога бота.
Автор: Цветков Влад."""

from types import SimpleNamespace

import pytest

from tryon_bot import bot
from tryon_bot.bot import DialogError, TryOnBot
from tryon_bot.session import SessionError, Session


class FakeTeleBot:
    """Заглушка telebot: запоминает отправленные сообщения."""

    def __init__(self):
        self.sent = []

    def message_handler(self, **kwargs):
        return lambda handler: handler

    def callback_query_handler(self, **kwargs):
        return lambda handler: handler

    def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append(text)
        return SimpleNamespace(chat=SimpleNamespace(id=chat_id))

    def register_next_step_handler(self, message, handler):
        self.next_step = handler

    def answer_callback_query(self, call_id):
        pass


def make_bot():
    return TryOnBot("1:a", "avatars", tryon_client=None,
                    censor=None, bot=FakeTeleBot())


def make_message(text, chat_id=7):
    return SimpleNamespace(text=text, photo=None, caption=None,
                           chat=SimpleNamespace(id=chat_id))


def test_get_chat_id_message():
    assert bot.get_chat_id(make_message("hi", chat_id=5)) == 5


def test_get_chat_id_callback():
    call = SimpleNamespace(message=make_message("hi", chat_id=9))
    assert bot.get_chat_id(call) == 9


def test_get_chat_id_bad():
    with pytest.raises(DialogError):
        bot.get_chat_id(object())


def test_format_summary_ok():
    session = Session(
        item=b"img", category="hoodie", size="M", gender="female",
        height=163, weight=58, template_height=160, template_weight=55,
    )
    text = bot.format_summary(session)
    assert "худи, размер M" in text
    assert "Манекен: 160 см, 55 кг" in text


def test_format_summary_not_ready():
    with pytest.raises(SessionError):
        bot.format_summary(Session(item=b"img"))


def test_start_asks_for_item():
    tryon_bot = make_bot()
    tryon_bot.on_start(make_message("/start"))
    assert tryon_bot.bot.sent == [bot.START_TEXT]
    assert tryon_bot.sessions.get(7).item is None


def test_wrong_item_shows_error_and_repeats_step():
    tryon_bot = make_bot()
    tryon_bot.sessions.start(7)
    tryon_bot.censor = SimpleNamespace(check_text=lambda text: None)
    handler = tryon_bot._safe(tryon_bot.on_item, repeat=True)
    handler(make_message("привет"))
    assert "Пришли фото вещи" in tryon_bot.bot.sent[-1]
    assert tryon_bot.bot.next_step is handler


def test_unknown_action():
    with pytest.raises(DialogError):
        make_bot().on_action(7, "dance", user_id=1)
