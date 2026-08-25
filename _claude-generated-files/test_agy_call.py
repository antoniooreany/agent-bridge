#!/usr/bin/env python3
"""
test_agy_call.py

Маленький изолированный тест ТОЛЬКО для вызова Antigravity через обёртку.
Цель: убедиться, что agy_headless() реально возвращает текст ответа,
прежде чем подключать это к остальному циклу с Perplexity.

Запускать отдельно:
    python test_agy_call.py
"""

from agy_headless_bridge import agy_headless

TEST_PROMPT = "Скажи одним словом: привет"

def main():
    print(f"Отправляю в Antigravity: {TEST_PROMPT!r}")
    result = agy_headless(TEST_PROMPT)

    print("\n--- СЫРОЙ РЕЗУЛЬТАТ ---")
    print(f"Тип объекта: {type(result)}")
    print(f"Значение: {result!r}")

    print("\n--- ПОПЫТКА ИЗВЛЕЧЬ ТЕКСТ ---")
    if isinstance(result, str):
        print("Это обычная строка, используйте её напрямую в call_antigravity().")
        text = result
    elif hasattr(result, "text"):
        print("Это объект с полем .text — используйте result.text в call_antigravity().")
        text = result.text
    else:
        print(
            "Не строка и нет поля .text! "
            "Посмотрите dir(result) ниже и README пакета, чтобы понять, "
            "как достать текст ответа из этого объекта."
        )
        print(f"Доступные атрибуты: {[a for a in dir(result) if not a.startswith('_')]}")
        text = None

    if text:
        print(f"\nИтоговый извлечённый текст:\n{text}")
        print("\n[Если текст выглядит как реальный ответ Antigravity — можно переходить к bridge_loop.py]")

if __name__ == "__main__":
    main()
