import random
import time

import requests

URL = "https://zenquotes.io/api/quotes"
CACHE_SECONDS = 3600
RETRY_SECONDS = 60

# запасные цитаты, если API недоступен
FALLBACK = [
    {"text": "A journey of a thousand miles begins with a single step.", "author": "Lao Tzu"},
    {"text": "Better late than never.", "author": "Proverb"},
    {"text": "Practice makes perfect.", "author": "Proverb"},
    {"text": "Slow and steady wins the race.", "author": "Proverb"},
]

_cache = {"quotes": [], "time": 0.0}


def _load_quotes() -> list[dict]:
    resp = requests.get(URL, timeout=3)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list):
        raise ValueError("Неожиданный ответ API")

    quotes = []
    for item in data:
        if item.get("a") == "zenquotes.io":   # служебное сообщение сервиса, а не цитата
            continue
        text = item.get("q", "").strip()
        if text:
            quotes.append({"text": text, "author": item.get("a", "").strip()})
    return quotes


def get_quote() -> dict:
    #Случайная цитата из пачки ZenQuotes, которая обновляется раз в час.
    now = time.time()
    if now - _cache["time"] > CACHE_SECONDS:
        try:
            quotes = _load_quotes()
            if quotes:
                _cache["quotes"] = quotes
            _cache["time"] = now
        except (requests.RequestException, ValueError):
            _cache["time"] = now - CACHE_SECONDS + RETRY_SECONDS

    if _cache["quotes"]:
        return {**random.choice(_cache["quotes"]), "source": "zenquotes"}
    return {**random.choice(FALLBACK), "source": "fallback"}