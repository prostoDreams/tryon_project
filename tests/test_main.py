"""Тесты запуска и настроек. Автор: Асадбек."""

from pathlib import Path

import pytest

import main
from tryon_bot import avatars

TOKEN = "123456:ABC-def_ghi"


def test_parse_args_defaults():
    args = main.parse_args([])
    assert args.avatars_dir == Path("avatars")
    assert args.token_file == Path("token.txt")


def test_parse_args_custom():
    args = main.parse_args(["--avatars-dir", "my/avatars", "--token", "1:a"])
    assert args.avatars_dir == Path("my/avatars")
    assert args.token == "1:a"


def test_read_token_from_cli(tmp_path):
    assert main.read_token(TOKEN, tmp_path / "none", environ={}) == TOKEN


def test_read_token_from_env(tmp_path):
    environ = {main.TOKEN_ENV: TOKEN}
    assert main.read_token(None, tmp_path / "none", environ) == TOKEN


def test_read_token_from_file(tmp_path):
    token_file = tmp_path / "token.txt"
    token_file.write_text(TOKEN + "\n", encoding="utf-8")
    assert main.read_token(None, token_file, environ={}) == TOKEN


def test_read_token_missing(tmp_path):
    with pytest.raises(main.ConfigError):
        main.read_token(None, tmp_path / "none", environ={})


def test_read_token_bad_format(tmp_path):
    with pytest.raises(main.ConfigError):
        main.read_token("not a token", tmp_path / "none", environ={})


def test_check_avatars_ok(tmp_path):
    for gender in avatars.GENDERS:
        for height in avatars.HEIGHTS:
            for weight in avatars.WEIGHTS:
                name = avatars.avatar_file_name(gender, height, weight)
                (tmp_path / name).write_bytes(b"png")
    main.check_avatars(tmp_path)


def test_check_avatars_missing(tmp_path):
    with pytest.raises(main.ConfigError):
        main.check_avatars(tmp_path)


def test_main_without_token_returns_error(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv(main.TOKEN_ENV, raising=False)
    code = main.main(["--token-file", str(tmp_path / "none")])
    assert code == 1
    assert "Токен не найден" in capsys.readouterr().err
