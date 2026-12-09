"""храним данные пользователя, пока идёт диалог с ботом.

автор: Николай.
"""

from dataclasses import dataclass, fields
from typing import Optional

from tryon_bot.errors import TryOnBotError

LOST_TEXT = "Данные потерялись, начни заново: /start"
BODY_FIELDS = (
    "gender", "height", "weight", "template_height", "template_weight",
)


class SessionError(TryOnBotError):
    """ошибка, когда нужных данных пользователя нет."""


@dataclass
class Session:
    """всё, что пользователь успел прислать за диалог.

    Attributes:
        item(байты или ничего): картинка вещи.
        category(строка или ничего): какая это верхняя одежда.
        size(строка или ничего): размер вещи.
        gender(строка или ничего): пол манекена.
        height(число или ничего): рост, который ввёл пользователь.
        weight(число или ничего): вес, который ввёл пользователь.
        template_height(число или ничего): рост выбранного манекена.
        template_weight(число или ничего): вес выбранного манекена.
    """

    item: Optional[bytes] = None
    category: Optional[str] = None
    size: Optional[str] = None
    gender: Optional[str] = None
    height: Optional[int] = None
    weight: Optional[int] = None
    template_height: Optional[int] = None
    template_weight: Optional[int] = None

    def missing_fields(self, *names):
        """находит поля, которые ещё не заполнены.

        Args:
            *names(строки): какие поля проверить.

        Returns:
            список строк: незаполненные поля в том же порядке.

        Raises:
            SessionError: если такого поля вообще нет.
        """
        known = {field.name for field in fields(self)}
        unknown = [name for name in names if name not in known]
        if unknown:
            raise SessionError(f"Неизвестные поля: {', '.join(unknown)}.")
        return [name for name in names if getattr(self, name) is None]

    def is_ready(self):
        """проверяет, что всё заполнено и можно делать примерку.

        Returns:
            да или нет: True, если можно запускать примерку.
        """
        return not self.missing_fields(*(field.name for field in fields(self)))

    def reset_body(self):
        """стирает пол, рост и вес, чтобы ввести их заново."""
        for name in BODY_FIELDS:
            setattr(self, name, None)


class Sessions:
    """хранит данные всех пользователей по номеру чата.

    Attributes:
        _sessions(словарь): номер чата и данные этого пользователя.
    """

    def __init__(self):
        """создаёт пустое хранилище."""
        self._sessions = {}

    def start(self, chat_id):
        """начинает диалог с чистого листа.

        Args:
            chat_id(число): номер чата в телеграме.

        Returns:
            Session: новые пустые данные пользователя.
        """
        session = Session()
        self._sessions[chat_id] = session
        return session

    def get(self, chat_id):
        """возвращает данные пользователя.

        Args:
            chat_id(число): номер чата в телеграме.

        Returns:
            Session: данные пользователя.

        Raises:
            SessionError: если с этим чатом диалог ещё не начинали.
        """
        try:
            return self._sessions[chat_id]
        except KeyError as error:
            raise SessionError(LOST_TEXT) from error

    def require(self, chat_id, *names):
        """возвращает данные пользователя, если нужные поля заполнены.

        Args:
            chat_id(число): номер чата в телеграме.
            *names(строки): какие поля должны быть заполнены.

        Returns:
            Session: данные пользователя.

        Raises:
            SessionError: если диалога нет или поля не заполнены.
        """
        session = self.get(chat_id)
        if session.missing_fields(*names):
            raise SessionError(LOST_TEXT)
        return session
