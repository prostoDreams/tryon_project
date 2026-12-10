"""Telegram-бот виртуальной примерки: диалог с пользователем.
Автор: Цвеков Влад.

Шаги диалога: вещь (фото или ссылка) -> тип одежды -> размер ->
пол -> рост -> вес -> карточка с манекеном -> примерка.
"""

import requests
import telebot
from telebot.apihelper import ApiTelegramException

from tryon_bot import avatars, clothes, wildberries
from tryon_bot.errors import TryOnBotError
from tryon_bot.keyboards import (
    make_action_keyboard, make_choice_keyboard, parse_callback,
)
from tryon_bot.session import LOST_TEXT, SessionError, Sessions

START_TEXT = (
    "Привет! Я примеряю верхнюю одежду на манекен 👕\n\n"
    "Пришли фото вещи или ссылку на товар Wildberries."
)
HELP_TEXT = (
    "Как пользоваться ботом:\n"
    "1. /start\n"
    "2. Фото вещи или ссылка на Wildberries\n"
    "3. Тип одежды и размер кнопками\n"
    "4. Пол кнопкой, рост и вес цифрами\n"
    "5. «Примерить» и 1–2 минуты ожидания"
)
SUMMARY_ACTIONS = [
    ("✨ Примерить", "action:generate"),
    ("🧍 Изменить параметры фигуры", "action:body"),
    ("🔄 Начать заново", "action:restart"),
]
RESULT_ACTIONS = [
    ("🔁 Ещё раз", "action:generate"),
    ("🧍 Изменить параметры фигуры", "action:body"),
    ("🛍 Другая вещь", "action:restart"),
]
CATEGORY_OPTIONS = {
    key: names[0].capitalize()
    for key, names in clothes.CATEGORIES.items()
}
SIZE_OPTIONS = {size: size for size in clothes.SIZES}
GENDER_OPTIONS = {
    key: name.capitalize() for key, name in avatars.GENDERS.items()
}


class DialogError(TryOnBotError):
    """Пользователь прислал не то, что ожидалось на этом шаге."""


def get_chat_id(update):
    """Находит номер чата в сообщении или нажатии на кнопку.

    Args:
        update (object): Сообщение или нажатие на кнопку.

    Returns:
        int: Номер чата.

    Raises:
        DialogError: Если номер чата найти не удалось.
    """
    message = getattr(update, "message", update)
    chat = getattr(message, "chat", None)
    if chat is None:
        raise DialogError("Не удалось определить чат.")
    return chat.id


def format_summary(session):
    """Составляет текст карточки с параметрами перед примеркой.

    Args:
        session (Session): Данные пользователя.

    Returns:
        str: Текст карточки.

    Raises:
        SessionError: Если заполнены не все данные.
    """
    if not session.is_ready():
        raise SessionError(LOST_TEXT)
    category = clothes.get_category_name(session.category)
    return (
        f"Вещь: {category}, размер {session.size}\n"
        f"Пол: {avatars.GENDERS[session.gender]}\n"
        f"Рост: {session.height} см, вес: {session.weight} кг\n"
        f"Манекен: {session.template_height} см, "
        f"{session.template_weight} кг\n\n"
        "Нажми «Примерить», чтобы надеть вещь."
    )


class TryOnBot:
    """Telegram-бот, который ведёт диалог и запускает примерку.

    Attributes:
        bot (telebot.TeleBot): Объект бота из библиотеки telebot.
        avatars_dir (Path): Папка с манекенами.
        tryon_client (TryOnClient): Клиент нейросети.
        censor (censor): Фильтр цензуры.
        sessions (Sessions): Данные пользователей.
    """

    def __init__(self, token, avatars_dir, tryon_client, censor,
                 bot=None):
        """Создаёт бота и регистрирует обработчики.

        Args:
            token (str): Токен бота от @BotFather.
            avatars_dir (str | Path): Папка с манекенами.
            tryon_client (TryOnClient): Клиент нейросети.
            censor (ContentFilter): Фильтр цензуры.
            bot (telebot.TeleBot | None): Готовый объект бота, например
                заглушка в тестах.
        """
        self.bot = bot or telebot.TeleBot(token)
        self.avatars_dir = avatars_dir
        self.tryon_client = tryon_client
        self.censor = censor
        self.sessions = Sessions()
        self._callbacks = {
            "category": self.on_category,
            "size": self.on_size,
            "gender": self.on_gender,
            "action": self.on_action,
        }
        self._register_handlers()

    def run(self):
        """Запускает получение сообщений от Telegram."""
        self.bot.infinity_polling()

    def _register_handlers(self):
        """Подключает обработчики команд, кнопок и прочих сообщений."""
        self.bot.message_handler(commands=["start"])(self._safe(self.on_start))
        self.bot.message_handler(commands=["help"])(self._safe(self.on_help))
        self.bot.callback_query_handler(func=lambda call: True)(
            self._safe(self.on_callback)
        )
        self.bot.message_handler(content_types=["text", "photo"])(
            self._safe(self.on_other)
        )

    def _safe(self, handler, repeat=False):
        """Оборачивает обработчик, чтобы ошибки показывались пользователю.

        Args:
            handler (callable): Обработчик сообщения или кнопки.
            repeat (bool): Повторять ли шаг диалога после ошибки.

        Returns:
            callable: Обработчик, который сам перехватывает ошибки.
        """
        def wrapper(update):
            try:
                chat_id = get_chat_id(update)
            except DialogError as error:
                print(f"Пропущено обновление: {error}")
                return
            try:
                if repeat and self._handle_command(update):
                    return
                handler(update)
            except TryOnBotError as error:
                reply = self.bot.send_message(chat_id, str(error))
                # После ошибки ждём ответ на тот же шаг ещё раз.
                if repeat:
                    self.bot.register_next_step_handler(reply, wrapper)
            except (ApiTelegramException, requests.RequestException) as error:
                print(f"Ошибка связи с Telegram: {error}")
        return wrapper

    def _handle_command(self, message):
        """Выполняет команду, если её написали посреди диалога.

        Args:
            message (telebot.types.Message): Сообщение пользователя.

        Returns:
            bool: True, если это была команда.
        """
        commands = {"/start": self.on_start, "/help": self.on_help}
        command = commands.get(getattr(message, "text", None))
        if command is None:
            return False
        command(message)
        return True

    def _ask(self, chat_id, text, next_step=None, keyboard=None):
        """Задаёт вопрос и при необходимости ждёт ответ текстом.

        Args:
            chat_id (int): Номер чата.
            text (str): Текст вопроса.
            next_step (callable | None): Обработчик ответа.
            keyboard (types.InlineKeyboardMarkup | None): Кнопки.
        """
        message = self.bot.send_message(chat_id, text, reply_markup=keyboard)
        if next_step is not None:
            self.bot.register_next_step_handler(
                message, self._safe(next_step, repeat=True)
            )

    def _start_dialog(self, chat_id):
        """Начинает диалог заново и просит прислать вещь.

        Args:
            chat_id (int): Номер чата.
        """
        self.sessions.start(chat_id)
        self._ask(chat_id, START_TEXT, self.on_item)

    def _ask_gender(self, chat_id):
        """Просит выбрать пол манекена кнопкой.

        Args:
            chat_id (int): Номер чата.
        """
        keyboard = make_choice_keyboard(GENDER_OPTIONS, "gender")
        self._ask(chat_id, "Выбери пол манекена:", keyboard=keyboard)

    def _avatar_path(self, session):
        """Находит картинку манекена для данных пользователя.

        Args:
            session (Session): Данные пользователя.

        Returns:
            Path: Путь к картинке манекена.

        Raises:
            AvatarError: Если картинки нет.
        """
        return avatars.get_avatar_path(
            self.avatars_dir, session.gender,
            session.template_height, session.template_weight,
        )

    def _download_item(self, message):
        """Получает картинку вещи из фото или ссылки Wildberries.

        Args:
            message (telebot.types.Message): Сообщение пользователя.

        Returns:
            bytes: Картинка вещи.

        Raises:
            DialogError: Если прислали не фото и не ссылку.
            WildberriesError: Если картинку по ссылке не удалось скачать.
        """
        if message.photo:
            file_info = self.bot.get_file(message.photo[-1].file_id)
            return self.bot.download_file(file_info.file_path)
        if wildberries.is_wb_link(message.text):
            self.bot.send_message(message.chat.id, "Ищу картинку товара...")
            return wildberries.download_image(message.text)
        raise DialogError("Пришли фото вещи или ссылку на товар Wildberries.")

    def on_start(self, message):
        """Обрабатывает команду /start.

        Args:
            message (telebot.types.Message): Сообщение пользователя.
        """
        self._start_dialog(message.chat.id)

    def on_help(self, message):
        """Обрабатывает команду /help.

        Args:
            message (telebot.types.Message): Сообщение пользователя.
        """
        self.bot.send_message(message.chat.id, HELP_TEXT)

    def on_other(self, message):
        """Отвечает на сообщение, которое бот сейчас не ждёт.

        Args:
            message (telebot.types.Message): Сообщение пользователя.
        """
        self.bot.send_message(message.chat.id, "Чтобы начать, нажми /start")

    def on_item(self, message):
        """Принимает вещь, проверяет её цензурой и спрашивает тип одежды.

        Args:
            message (telebot.types.Message): Сообщение с фото или ссылкой.

        Raises:
            TryOnBotError: Если вещь не прошла проверки.
        """
        session = self.sessions.get(message.chat.id)
        text = message.caption if message.photo else message.text
        self.censor.check_text(text)
        clothes.check_top_only(text)
        item = self._download_item(message)
        self.censor.check_image(item)
        session.item = item
        self.bot.send_photo(message.chat.id, item, caption="Вещь получена ✅")
        keyboard = make_choice_keyboard(CATEGORY_OPTIONS, "category")
        self._ask(message.chat.id, "Выбери тип вещи:", keyboard=keyboard)

    def on_callback(self, call):
        """Передаёт нажатие на кнопку нужному обработчику.

        Args:
            call (telebot.types.CallbackQuery): Нажатие на кнопку.

        Raises:
            DialogError: Если кнопка неизвестна.
        """
        self.bot.answer_callback_query(call.id)
        prefix = (call.data or "").partition(":")[0]
        handler = self._callbacks.get(prefix)
        if handler is None:
            raise DialogError("Неизвестная кнопка, начни заново: /start")
        value = parse_callback(call.data, prefix)
        handler(call.message.chat.id, value, call.from_user.id)

    def on_category(self, chat_id, value, user_id):
        """Сохраняет тип одежды и спрашивает размер.

        Args:
            chat_id (int): Номер чата.
            value (str): Ключ типа одежды.
            user_id (int): Номер пользователя.
        """
        session = self.sessions.require(chat_id, "item")
        clothes.get_category_name(value)
        session.category = value
        keyboard = make_choice_keyboard(SIZE_OPTIONS, "size", row_width=3)
        self._ask(chat_id, "Выбери размер вещи:", keyboard=keyboard)

    def on_size(self, chat_id, value, user_id):
        """Сохраняет размер и спрашивает пол манекена.

        Args:
            chat_id (int): Номер чата.
            value (str): Размер.
            user_id (int): Номер пользователя.
        """
        session = self.sessions.require(chat_id, "item", "category")
        session.size = clothes.clean_size(value)
        self._ask_gender(chat_id)

    def on_gender(self, chat_id, value, user_id):
        """Сохраняет пол и просит ввести рост.

        Args:
            chat_id (int): Номер чата.
            value (str): Ключ пола.
            user_id (int): Номер пользователя.

        Raises:
            DialogError: Если пол неизвестен.
        """
        session = self.sessions.require(chat_id, "item", "category", "size")
        if value not in avatars.GENDERS:
            raise DialogError("Выбери пол кнопкой.")
        session.gender = value
        low, high = avatars.HEIGHT_RANGE
        self._ask(chat_id, f"Введи рост в см (от {low} до {high}):",
                  self.on_height)

    def on_height(self, message):
        """Сохраняет рост и просит ввести вес.

        Args:
            message (telebot.types.Message): Сообщение с ростом.
        """
        session = self.sessions.require(message.chat.id, "gender")
        session.height = avatars.parse_body_value(
            message.text, avatars.HEIGHT_RANGE, "см"
        )
        low, high = avatars.WEIGHT_RANGE
        self._ask(message.chat.id, f"Введи вес в кг (от {low} до {high}):",
                  self.on_weight)

    def on_weight(self, message):
        """Сохраняет вес, подбирает манекен и показывает карточку.

        Args:
            message (telebot.types.Message): Сообщение с весом.
        """
        session = self.sessions.require(message.chat.id, "gender", "height")
        session.weight = avatars.parse_body_value(
            message.text, avatars.WEIGHT_RANGE, "кг"
        )
        session.template_height, session.template_weight = (
            avatars.pick_template(session.gender, session.height,
                                  session.weight)
        )
        self.bot.send_photo(
            message.chat.id, self._avatar_path(session).read_bytes(),
            caption=format_summary(session),
            reply_markup=make_action_keyboard(SUMMARY_ACTIONS),
        )

    def on_action(self, chat_id, value, user_id):
        """Выполняет действие с карточки или результата.

        Args:
            chat_id (int): Номер чата.
            value (str): ``"generate"``, ``"body"`` или ``"restart"``.
            user_id (int): Номер пользователя.

        Raises:
            DialogError: Если действие неизвестно.
        """
        if value == "restart":
            self._start_dialog(chat_id)
        elif value == "body":
            self.sessions.require(chat_id, "item").reset_body()
            self._ask_gender(chat_id)
        elif value == "generate":
            self._generate(chat_id, user_id)
        else:
            raise DialogError("Неизвестное действие, начни заново: /start")

    def _generate(self, chat_id, user_id):
        """Запускает примерку и отправляет результат.

        Args:
            chat_id (int): Номер чата.
            user_id (int): Номер пользователя для лимита запросов.

        Raises:
            TryOnBotError: Если не прошла цензура или нейросеть не ответила.
        """
        session = self.sessions.get(chat_id)
        if not session.is_ready():
            raise SessionError(LOST_TEXT)
        self.censor.check_limit(user_id)
        description = clothes.make_description(session.category, session.size)
        self.bot.send_message(chat_id, "Примеряю, это займёт 1–2 минуты ⏳")
        result = self.tryon_client.try_on(
            self._avatar_path(session), session.item, description
        )
        self.bot.send_photo(
            chat_id, result, caption="Готово! 🎉",
            reply_markup=make_action_keyboard(RESULT_ACTIONS),
        )
