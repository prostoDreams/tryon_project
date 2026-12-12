"""точка входа: парсим аргументы командной строки и запускаем бота

Автор: Асадбек

пример запуска::

    python main.py --token-file token.txt --avatars-dir avatars
"""

import argparse
import os
import re
import sys
from pathlib import Path

from tryon_bot.avatars import find_missing_avatars
from tryon_bot.bot import TryOnBot
from tryon_bot.censorship import Censor, load_bad_words
from tryon_bot.errors import TryOnBotError
from tryon_bot.tryon import TryOnClient

TOKEN_ENV = "TRYON_BOT_TOKEN"


class ConfigError(TryOnBotError):
    """ошибка при неверных настройках запуска"""


def parse_args(argv=None):
    """разбирает аргументы командной строки

    Args:
        argv (list[str] | None): переданные аргументы, если None то берем
            из sys.argv

    Returns:
        argparse.Namespace: настройки запуска
    """
    parser = argparse.ArgumentParser(
        description="Telegram-бот виртуальной примерки верхней одежды."
    )
    parser.add_argument("--token", help="токен бота от @BotFather")
    parser.add_argument(
        "--token-file", type=Path, default=Path("token.txt"),
        help="файл с токеном бота (по умолчанию token.txt)",
    )
    parser.add_argument(
        "--avatars-dir", type=Path, default=Path("avatars"),
        help="папка с манекенами (по умолчанию avatars)",
    )
    parser.add_argument(
        "--banned-words", type=Path, default=Path("data/banned_words.txt"),
        help="файл с запрещёнными словами для цензуры",
    )
    parser.add_argument(
        "--temp-dir", type=Path, default=Path("tmp"),
        help="папка для временных файлов (по умолчанию tmp)",
    )
    parser.add_argument("--hf-token", help="токен Hugging Face (по желанию)")
    return parser.parse_args(argv)


def read_token(cli_token, token_file, environ=None):
    """достает токен бота

    ищем по очереди: в аргументе --token, в переменной окружения
    TRYON_BOT_TOKEN или в самом файле с токеном

    Args:
        cli_token (str | None): токен из командной строки
        token_file (str | Path): путь до файла с токеном
        environ (dict | None): переменные окружения, если None то берем
            os.environ

    Returns:
        str: готовый токен бота

    Raises:
        ConfigError: если токен не нашелся или кривой по формату
    """
    environ = os.environ if environ is None else environ
    token = cli_token or environ.get(TOKEN_ENV)
    if not token:
        try:
            token = Path(token_file).read_text(encoding="utf-8")
        except OSError as error:
            raise ConfigError(
                f"Токен не найден. Передай --token, задай {TOKEN_ENV} "
                f"или создай файл {Path(token_file).as_posix()}."
            ) from error
    token = token.strip()
    # токен телеграма обычно выглядит как число:буквы_цифры_дефисы
    if not re.fullmatch(r"\d+:[\w-]+", token):
        raise ConfigError("Токен бота выглядит неправильно.")
    return token


def check_avatars(avatars_dir):
    """проверяет что в папке лежат все нужные манекены

    Args:
        avatars_dir (str | Path): путь до папки с манекенами

    Raises:
        ConfigError: если каких-то картинок не хватает
    """
    missing = find_missing_avatars(avatars_dir)
    if missing:
        raise ConfigError(
            f"Не хватает манекенов: {len(missing)}, например {missing[0]}."
        )


def build_bot(args):
    """собирает объект бота по настройкам

    Args:
        args (argparse.Namespace): результат работы parse_args

    Returns:
        TryOnBot: собранный и готовый к работе бот

    Raises:
        TryOnBotError: если нет токена, манекенов или словаря плохих слов
    """
    token = read_token(args.token, args.token_file)
    check_avatars(args.avatars_dir)
    content_filter = Censor(load_bad_words(args.banned_words))
    tryon_client = TryOnClient(args.temp_dir, hf_token=args.hf_token)
    return TryOnBot(token, args.avatars_dir, tryon_client, content_filter)


def main(argv=None):
    """запускает бота и ловит ошибки при старте

    Args:
        argv (list[str] | None): аргументы командной строки

    Returns:
        int: код выхода, 0 если всё ок и 1 при ошибке
    """
    args = parse_args(argv)
    try:
        bot = build_bot(args)
        print("Бот запущен. Остановить: Ctrl+C.")
        bot.run()
    except TryOnBotError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Бот остановлен.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
