# Задачи: Origin Bridge

Версия: 1.0.0
Соответствует: CONSTITUTION.md v1.0.0, SPECIFICATION.md v1.0.0, PLAN.md v1.0.0

Формат каждой задачи: цель, ветка, red-тест (пишется и проваливается
первым), green-реализация (минимальная, чтобы тест прошёл), затем
refactor. Ни один шаг не пропускается (конституция, раздел 2 и 4).

────────────────────────────────────────────────────────────────

## TASK-1: antigravity_adapter — контракт и обработка формы ответа

Ветка: feature/antigravity-adapter

Цель: функция send(message: str) -> str, скрывающая нестабильную
форму ответа сторонней обёртки за единственным контрактом "строка
или AdapterError" (план, 2.1; конституция, 5.1-5.2).

Red (пишутся первыми, на fake-обёртке, без сети и без реального CLI):
  - test_send_returns_string_when_wrapper_returns_string
  - test_send_extracts_text_when_wrapper_returns_object_with_text_attr
  - test_send_raises_adapter_error_on_unrecognized_response_shape
  - test_send_raises_adapter_error_on_wrapper_exception (таймаут/
    ошибка авторизации CLI прокидывается как AdapterError, не как
    сырое исключение сторонней библиотеки)

Green: минимальная реализация send() и класса AdapterError,
удовлетворяющая только этим тестам.

Refactor: вынести проверку формы в отдельную приватную функцию
для читаемости, без изменения поведения.

Готово, когда: все 4 теста зелёные; ветка не содержит обращения
к реальной обёртке вне интеграционного теста (TASK-2).

────────────────────────────────────────────────────────────────

## TASK-2: antigravity_adapter — интеграционный тест

Ветка: feature/antigravity-adapter (тот же компонент, отдельный файл)

Цель: подтвердить эмпирически, какую форму реально возвращает
установленная обёртка headless-режима, и зафиксировать дату
проверки (конституция, 5.3; план, раздел 7).

Red/Green: один тест, помеченный @pytest.mark.integration,
вызывающий реальную обёртку с простым промптом и проверяющий,
что send() вернул непустую строку. Не входит в обычный прогон
тестов (конституция, 2.3).

Действие при выполнении: в docstring теста зафиксировать
фактически наблюдённую форму ответа и дату проверки.

Готово, когда: тест проходит локально с реально настроенным
Antigravity CLI; форма ответа задокументирована в коде.

────────────────────────────────────────────────────────────────

## TASK-3: perplexity_client — контракт и обработка HTTP/JSON

Ветка: feature/perplexity-client

Цель: функция send(message: str, api_key: str) -> str с тем же
контрактом "строка или AdapterError", что и TASK-1 (план, 2.2).

Red (на замоканном HTTP-слое, без реальной сети):
  - test_send_returns_text_on_successful_response
  - test_send_raises_adapter_error_on_401_unauthorized
  - test_send_raises_adapter_error_on_malformed_json_structure
  - test_send_raises_adapter_error_on_network_timeout

Green: минимальная реализация с явной проверкой кода ответа и
структуры JSON перед извлечением текста (план, 2.2 — не
"вслепую").

Refactor: вынести сборку payload в отдельную функцию для
читаемости.

Готово, когда: все 4 теста зелёные; название модели вынесено в
config.py, не захардкожено внутри функции.

────────────────────────────────────────────────────────────────

## TASK-4: perplexity_client — интеграционный тест

Ветка: feature/perplexity-client

Цель: подтвердить реальным вызовом API, что текущее название
модели (config.py) действительно принимается Perplexity на
момент выполнения задачи (план, раздел 7).

Red/Green: один тест, помеченный @pytest.mark.integration,
использующий реальный ключ из окружения. Пропускается (skip),
если PERPLEXITY_API_KEY не задан в окружении, вместо падения.

Готово, когда: тест проходит с реальным ключом; при неудаче —
явно указано в PR, какое название модели пришлось скорректировать.

────────────────────────────────────────────────────────────────

## TASK-5: config — чтение и валидация переменных окружения

Ветка: может войти в feature/perplexity-client либо отдельную
feature/config — на усмотрение при слиянии (план, раздел 6).

Цель: единая точка чтения PERPLEXITY_API_KEY, BRIDGE_STOP_WORD
(по умолчанию "ЗАВершено"), BRIDGE_MAX_ROUNDS (по умолчанию 20).

Red:
  - test_missing_api_key_raises_config_error_at_load_time
  - test_defaults_applied_when_optional_vars_absent
  - test_explicit_env_values_override_defaults

Green: минимальная реализация, ошибка поднимается при загрузке
конфигурации, не при первом реальном обращении к API (спецификация,
6.1 — секреты только через окружение).

Готово, когда: все 3 теста зелёные.

────────────────────────────────────────────────────────────────

## TASK-6: bridge_loop — Требования 1 и 2 (инициация, пересылка)

Ветка: feature/bridge-loop-core

Цель: базовый цикл на двух fake-адаптерах (без стоп-слова и без
предела — это TASK-7/8), доказывающий чистую пересылку сообщений
и смену ролей.

Red:
  - test_initial_message_sent_to_specified_first_side
  - test_response_from_first_side_forwarded_verbatim_to_second_side
  - test_roles_alternate_each_round

Green: минимальная реализация run() без учёта стоп-слова/предела.

Готово, когда: все 3 теста зелёные на fake-адаптерах, без сети.

────────────────────────────────────────────────────────────────

## TASK-7: bridge_loop — Требование 3 (стоп-слово, регистрозависимо)

Ветка: feature/bridge-loop-core

Red:
  - test_loop_stops_immediately_when_response_contains_exact_stop_word
  - test_final_result_contains_full_response_with_stop_word
  - test_lowercase_variant_does_not_trigger_stop (регистрозависимость
    — план, 4.3, явно обязателен)
  - test_uppercase_variant_does_not_trigger_stop

Green: добавить проверку `stop_word in response_text` (точное
совпадение, без нормализации регистра) в run() из TASK-6.

Готово, когда: все 4 теста зелёные, включая оба негативных
случая на регистр.

────────────────────────────────────────────────────────────────

## TASK-8: bridge_loop — Требование 4 (аварийный предел)

Ветка: feature/bridge-loop-core

Red:
  - test_loop_stops_after_max_rounds_without_stop_word
  - test_user_informed_limit_reached_without_stop_word
  - test_last_message_returned_when_limit_reached

Green: счётчик кругов в run(), сравнение с max_rounds из config.

Готово, когда: все 3 теста зелёные.

────────────────────────────────────────────────────────────────

## TASK-9: bridge_loop — Требование 5 (видимость прогресса)

Ветка: feature/bridge-loop-core

Red:
  - test_progress_callback_invoked_on_each_round_with_side_and_text
  - test_progress_callback_invoked_before_final_stop_word_check_result

Green: параметр опционального callback в run(), вызываемый на
каждом круге с текущей стороной и текстом обмена.

Готово, когда: оба теста зелёные; cli.py (TASK-11) сможет
подписаться на этот callback для печати в реальном времени.

────────────────────────────────────────────────────────────────

## TASK-10: bridge_loop — Требование 6 (обработка AdapterError)

Ветка: feature/bridge-loop-core

Red:
  - test_loop_stops_immediately_on_adapter_error_no_retry
  - test_error_message_identifies_which_side_failed
  - test_error_message_includes_original_failure_reason

Green: try/except вокруг вызова текущего адаптера в run(),
без повторной попытки (конституция и спецификация — явный запрет
на молчаливый retry).

Готово, когда: все 3 теста зелёные.

────────────────────────────────────────────────────────────────

## TASK-11: cli — точка входа

Ветка: feature/cli-entrypoint (после слияния bridge-loop-core в
develop согласно плану, раздел 5)

Цель: аргументы командной строки (начальное сообщение, кто
отвечает первым), печать прогресса через callback из TASK-9,
печать финального результата или сообщения об аварийном пределе/
ошибке.

Red:
  - test_cli_passes_arguments_to_bridge_loop_correctly
  - test_cli_prints_progress_for_each_round
  - test_cli_prints_final_result_on_stop_word
  - test_cli_prints_clear_message_on_error

Green: минимальная реализация main(), использующая bridge_loop.run()
с реальными адаптерами (antigravity_adapter, perplexity_client) и
config.py.

Готово, когда: все 4 теста зелёные; ручной прогон с реальными
ключом Perplexity и настроенным Antigravity CLI подтверждает
end-to-end работу минимум на одном полном цикле со стоп-словом.

────────────────────────────────────────────────────────────────

## TASK-12: README

Ветка: feature/cli-entrypoint (тот же PR, что и TASK-11, либо
отдельный мелкий PR сразу после)

Содержание: установка зависимостей, настройка переменных
окружения, разовая интерактивная авторизация Antigravity CLI
перед первым headless-запуском, пример команды запуска, что
делать при интеграционном тесте TASK-4 в случае смены названия
модели Perplexity.

Готово, когда: человек, не участвовавший в разработке, может
по README запустить проект с нуля.

────────────────────────────────────────────────────────────────

## Порядок выполнения

TASK-1 и TASK-3 (и TASK-5) — параллельно, независимы.
TASK-2 и TASK-4 — сразу за соответствующим 1/3, тот же PR или
следующий.
TASK-6 -> 7 -> 8 -> 9 -> 10 — строго последовательно, один
компонент bridge_loop наращивается по требованиям.
TASK-11 -> TASK-12 — после слияния всего предыдущего в develop.
