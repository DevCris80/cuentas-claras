"""Cliente HTTP compartido para hablar con Telegram y con el proveedor del LLM."""

import logging
from functools import lru_cache

import httpx2 as httpx

# En INFO, `httpx2` escribe la URL de cada petición, y la de Telegram lleva el token del bot.
for _nombre in ("httpx2", "httpcore2"):
    logging.getLogger(_nombre).setLevel(logging.WARNING)


@lru_cache
def get_http() -> httpx.Client:
    """Uno por proceso, para reutilizar las conexiones. Cada llamada fija su propio timeout."""
    return httpx.Client()
