"""Тесты клиента нейросети. Автор: Асадбек."""

import pytest

from tryon_bot import tryon
from tryon_bot.tryon import TryOnClient, TryOnError


class FakeClient:
    """Заглушка вместо настоящей нейросети."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.kwargs = None

    def predict(self, **kwargs):
        self.kwargs = kwargs
        if self.error is not None:
            raise self.error
        return self.result


def test_save_temp_image_ok(tmp_path):
    path = tryon.save_temp_image(b"image", tmp_path / "tmp")
    assert path.read_bytes() == b"image"


def test_save_temp_image_empty(tmp_path):
    with pytest.raises(TryOnError):
        tryon.save_temp_image(b"", tmp_path)


def test_read_result_image_ok(tmp_path):
    result_file = tmp_path / "result.png"
    result_file.write_bytes(b"result")
    assert tryon.read_result_image((str(result_file), "mask")) == b"result"


@pytest.mark.parametrize("result", [None, (), ("missing.png",)])
def test_read_result_image_bad(result):
    with pytest.raises(TryOnError):
        tryon.read_result_image(result)


def test_try_on_ok(tmp_path):
    avatar = tmp_path / "avatar.png"
    avatar.write_bytes(b"avatar")
    result_file = tmp_path / "result.png"
    result_file.write_bytes(b"result")
    fake = FakeClient(result=(str(result_file), "mask"))
    client = TryOnClient(tmp_path / "tmp", client=fake)
    result = client.try_on(avatar, b"item", "hoodie, size M", seed=1)
    assert result == b"result"
    assert fake.kwargs["garment_des"] == "hoodie, size M"
    assert list((tmp_path / "tmp").iterdir()) == []


def test_try_on_missing_avatar(tmp_path):
    client = TryOnClient(tmp_path, client=FakeClient())
    with pytest.raises(TryOnError):
        client.try_on(tmp_path / "nope.png", b"item", "hoodie")


def test_try_on_network_error(tmp_path):
    avatar = tmp_path / "avatar.png"
    avatar.write_bytes(b"avatar")
    client = TryOnClient(tmp_path / "tmp",
                         client=FakeClient(error=RuntimeError("down")))
    with pytest.raises(TryOnError):
        client.try_on(avatar, b"item", "hoodie")
    assert list((tmp_path / "tmp").iterdir()) == []
