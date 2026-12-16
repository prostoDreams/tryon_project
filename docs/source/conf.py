"""Настройки Sphinx для сборки документации проекта."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

project = "Бот виртуальной примерки"
author = "Влад, Николай, Асадбек"
language = "ru"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]
napoleon_google_docstring = True
autodoc_member_order = "bysource"
html_theme = "alabaster"
