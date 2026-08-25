#!/usr/bin/env python3
"""
bridge_loop.py

Мост между Antigravity CLI (agy) и Perplexity API.
Пересылает сообщения по кругу: Antigravity -> Perplexity -> Antigravity -> ...
Останавливается, когда в ответе встречается стоп-слово (по умолчанию "ЗАВЕРШЕНО").

ТРЕБОВАНИЯ:
  pip install agy-headless-bridge requests

НАСТРОЙКА:
  1. Установите и авторизуйте Antigravity CLI один раз в обычном интерактивном режиме
     (agy -p "say hi" должно работать в вашем терминале).
  2. Получите ключ Perplexity API на perplexity.ai (Settings -> API) и пропишите его
     в переменную окружения PERPLEXITY_API_KEY, либо ниже в PERPLEXITY_API_KEY_FALLBACK.
  3. Отредактируйте STOP_WORD и INITIAL_PROMPT под себя.

ВАЖНО:
  Это черновик для локального тестирования, а не production-инструмент.
  Перед первым запуском проверьте вручную, что:
    - agy_headless действительно возвращает текст ответа agy (см. блок теста ниже),
    - обёртка agy-headless-bridge совместима с версией agy, установленной у вас
      (обёртка сторонняя, не от Google, поведение agy может измениться в новых версиях).
"""

import os
import sys
import time

import requests

try:
    from agy_headless_bridge import agy_headless
except ImportError:
    agy_headless = None  # обработаем ниже, чтобы файл был читаем даже без установки пакета

PERPLEXITY_API_KEY_FALLBACK = "PASTE_YOUR_KEY_HERE"
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
PERPLEXITY_MODEL = "sonar-pro"  # проверьте актуальное имя модели в доке Perplexity на момент запуска

STOP_WORD = "ЗАВЕРШЕНО"
MAX_ROUNDS = 20          # аварийный потолок, чтобы цикл не ушёл в бесконечность при отсутствии стоп-слова
ROUND_DELAY_SECONDS = 1  # пауза между кругами, вежливость к обоим API/CLI

INITIAL_PROMPT = (
    "Помоги мне с задачей X. "
    f"Когда работа полностью завершена и вопросов больше нет, "
    f"напиши в конце ответа отдельным словом: {STOP_WORD}"
)


def call_antigravity(prompt: str) -> str:
    """Отправляет prompt в Antigravity CLI через обёртку headless-режима
    и возвращает текст ответа."""
    if agy_headless is None:
        raise RuntimeError(
            "Пакет agy_headless_bridge не установлен. Выполните: pip install agy-headless-bridge"
        )
    result = agy_headless(prompt)
    # Обёртка может возвращать либо готовую строку, либо объект с полем .text —
    # смотрите актуальный интерфейс в README пакета и поправьте следующую строку при необходимости.
    return result if isinstance(result, str) else getattr(result, "text", str(result))


def call_perplexity(prompt: str, api_key: str) -> str:
    """Отправляет prompt в Perplexity API и возвращает текст ответа."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": PERPLEXITY_MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }
    response = requests.post(PERPLEXITY_API_URL, headers=headers, json=payload, timeout=120)
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def contains_stop_word(text: str, stop_word: str) -> bool:
    return stop_word.upper() in text.upper()


def run_bridge_loop(initial_prompt: str, stop_word: str, max_rounds: int, api_key: str):
    current_message = initial_prompt
    turn = "antigravity"  # с кого начинаем; меняйте на "perplexity", если хотите стартовать оттуда

    for round_number in range(1, max_rounds + 1):
        print(f"\n=== Круг {round_number} | отправляем в {turn} ===")
        print(f"--> {current_message[:200]}{'...' if len(current_message) > 200 else ''}")

        if turn == "antigravity":
            response_text = call_antigravity(current_message)
            next_turn = "perplexity"
        else:
            response_text = call_perplexity(current_message, api_key)
            next_turn = "antigravity"

        print(f"<-- Ответ от {turn}:\n{response_text}")

        if contains_stop_word(response_text, stop_word):
            print(f"\n[Стоп-слово '{stop_word}' обнаружено. Цикл завершён.]")
            print("\n===== ФИНАЛЬНЫЙ ОТВЕТ =====")
            print(response_text)
            return response_text

        current_message = response_text
        turn = next_turn
        time.sleep(ROUND_DELAY_SECONDS)

    print(f"\n[Достигнут аварийный потолок в {max_rounds} кругов без стоп-слова. Останавливаюсь.]")
    return current_message


def main():
    api_key = os.environ.get("PERPLEXITY_API_KEY", PERPLEXITY_API_KEY_FALLBACK)
    if api_key == "PASTE_YOUR_KEY_HERE":
        print(
            "[ОШИБКА] Не задан ключ Perplexity API. "
            "Установите переменную окружения PERPLEXITY_API_KEY или впишите ключ в скрипт.",
            file=sys.stderr,
        )
        sys.exit(1)

    run_bridge_loop(
        initial_prompt=INITIAL_PROMPT,
        stop_word=STOP_WORD,
        max_rounds=MAX_ROUNDS,
        api_key=api_key,
    )


if __name__ == "__main__":
    main()
