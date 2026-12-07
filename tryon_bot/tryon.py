"""Примерка вещи на манекен через нейросеть IDM-VTON.

Автор: Асадбек.

Нейросеть не разворачивается локально: она работает на сервере
Hugging Face, а программа отправляет ей картинки через ``gradio_client``.
"""

import random
import uuid
from pathlib import Path

from tryon_bot.errors import TryOnBotError

SPACE_NAME = "yisol/IDM-VTON"


class TryOnError(TryOnBotError):
    """Нейросеть не смогла выполнить примерку."""


def save_temp_image(data, temp_dir):
    """Сохраняет картинку вещи во временный файл.

    Args:
        data (bytes): Содержимое картинки.
        temp_dir (str | Path): Папка для временных файлов.

    Returns:
        Path: Путь к сохранённому файлу.

    Raises:
        TryOnError: Если картинка пустая или файл не удалось записать.
    """
    if not data:
        raise TryOnError("Картинка вещи пустая.")
    folder = Path(temp_dir)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"item_{uuid.uuid4().hex}.jpg"
        path.write_bytes(data)
    except OSError as error:
        raise TryOnError("Не удалось сохранить картинку вещи.") from error
    return path


def read_result_image(result):
    """Достаёт готовую картинку из ответа нейросети.

    Args:
        result (tuple): Ответ нейросети. Первый элемент — путь к картинке.

    Returns:
        bytes: Содержимое готовой картинки.

    Raises:
        TryOnError: Если ответ пустой или файла нет.
    """
    try:
        return Path(result[0]).read_bytes()
    except (TypeError, IndexError, OSError) as error:
        raise TryOnError("Нейросеть вернула пустой ответ.") from error


class TryOnClient:
    """Клиент нейросети примерки.

    Attributes:
        temp_dir (Path): Папка для временных файлов.
        hf_token (str | None): Токен Hugging Face, увеличивает лимит
            бесплатных запросов.
    """

    def __init__(self, temp_dir, hf_token=None, client=None):
        """Создаёт клиента, но к серверу пока не подключается.

        Args:
            temp_dir (str | Path): Папка для временных файлов.
            hf_token (str | None): Токен Hugging Face.
            client (object | None): Готовый клиент, например заглушка в
                тестах.
        """
        self.temp_dir = Path(temp_dir)
        self.hf_token = hf_token
        self._client = client

    def _get_client(self):
        """Подключается к нейросети при первом запросе.

        Returns:
            object: Клиент ``gradio_client.Client``.

        Raises:
            TryOnError: Если сервер недоступен.
        """
        if self._client is None:
            # Импорт внутри метода: библиотека тяжёлая и нужна только здесь.
            from gradio_client import Client
            try:
                self._client = Client(SPACE_NAME, hf_token=self.hf_token)
            except Exception as error:
                raise TryOnError("Сервер нейросети недоступен.") from error
        return self._client

    def try_on(self, avatar_path, item_image, description, seed=None):
        """Надевает вещь на манекен.

        Args:
            avatar_path (str | Path): Картинка манекена.
            item_image (bytes): Картинка вещи.
            description (str): Описание вещи для нейросети.
            seed (int | None): Число для генератора случайности. Если
                ``None``, выбирается случайно.

        Returns:
            bytes: Картинка манекена в этой вещи.

        Raises:
            TryOnError: Если нет манекена или нейросеть не ответила.
        """
        avatar = Path(avatar_path)
        if not avatar.is_file():
            raise TryOnError(f"Нет картинки манекена {avatar.as_posix()}.")
        item_path = save_temp_image(item_image, self.temp_dir)
        try:
            from gradio_client import handle_file
            # Заимствование (начало): параметры вызова взяты со страницы
            # "Use via API" пространства yisol/IDM-VTON на Hugging Face.
            result = self._get_client().predict(
                dict={
                    "background": handle_file(str(avatar)),
                    "layers": [],
                    "composite": None,
                },
                garm_img=handle_file(str(item_path)),
                garment_des=description,
                is_checked=True,
                is_checked_crop=False,
                denoise_steps=30,
                seed=random.randint(0, 9999) if seed is None else seed,
                api_name="/tryon",
            )
            # Заимствование (конец).
        except TryOnError:
            raise
        except Exception as error:
            raise TryOnError(
                "Нейросеть не ответила, попробуй ещё раз через минуту."
            ) from error
        finally:
            item_path.unlink(missing_ok=True)
        return read_result_image(result)
