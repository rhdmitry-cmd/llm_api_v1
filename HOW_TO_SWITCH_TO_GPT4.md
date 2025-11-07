# Инструкция по переключению с GPT-3.5-turbo на GPT-4

## Способ 1: Изменение в config.py (Рекомендуемый)

Это самый простой способ для постоянного переключения на GPT-4.

### Шаги:

1. Откройте файл `config.py`

2. Найдите строку:
   ```python
   MODEL = "gpt-3.5-turbo"
   ```

3. Измените на:
   ```python
   MODEL = "gpt-4"
   ```

4. Сохраните файл и перезапустите бота

### Пример изменения:

**Было:**
```python
MODEL = "gpt-3.5-turbo"
```

**Стало:**
```python
MODEL = "gpt-4"
```

---

## Способ 2: Через переменную окружения .env

Этот способ позволяет переключать модели без изменения кода.

### Шаги:

1. Откройте файл `.env`

2. Добавьте строку:
   ```
   MODEL=gpt-4
   ```

3. Измените файл `config.py`:
   
   **Было:**
   ```python
   MODEL = "gpt-3.5-turbo"
   ```
   
   **Стало:**
   ```python
   MODEL = os.getenv("MODEL", "gpt-3.5-turbo")
   ```

4. Сохраните оба файла и перезапустите бота

### Преимущества:
- Можно переключать модели без изменения кода
- Можно задать модель по умолчанию, если переменная не указана

---

## Способ 3: Динамическое переключение через параметр (Для тестирования)

Если нужно протестировать GPT-4 без изменения основной конфигурации, можно передать модель напрямую в метод `chat_completion`.

### Шаги:

1. Откройте файл `bot.py`

2. Найдите строку:
   ```python
   response = api_client.chat_completion(context)
   ```

3. Измените на:
   ```python
   response = api_client.chat_completion(context, model="gpt-4")
   ```

### Пример изменения в bot.py:

**Было:**
```python
# Отправляем запрос в API
response = api_client.chat_completion(context)
```

**Стало:**
```python
# Отправляем запрос в API
response = api_client.chat_completion(context, model="gpt-4")
```

---

## Важные замечания

### ⚠️ Отличия GPT-4 от GPT-3.5-turbo:

1. **Скорость**: GPT-4 работает медленнее (3.5-6 секунд против 1-2.5 секунд)
2. **Стоимость**: GPT-4 значительно дороже
3. **Качество**: GPT-4 предоставляет более качественные и точные ответы
4. **Контекст**: GPT-4 может обрабатывать больший контекст

### 📊 Рекомендации по параметрам для GPT-4:

- **Temperature**: 0.7 (как и для GPT-3.5-turbo)
- **Max Tokens**: 1000-2000 (GPT-4 может генерировать более длинные ответы)
- **Timeout**: Увеличьте до 60 секунд в `api_client.py` (строка 56) для GPT-4

### 🔧 Изменение таймаута для GPT-4:

В файле `api_client.py` измените:

**Было:**
```python
timeout=30
```

**Стало:**
```python
timeout=60
```

---

## Возврат к GPT-3.5-turbo

Чтобы вернуться к GPT-3.5-turbo:

1. Измените `MODEL = "gpt-4"` на `MODEL = "gpt-3.5-turbo"` в `config.py`
   ИЛИ
2. Если используете .env, измените `MODEL=gpt-4` на `MODEL=gpt-3.5-turbo`
   ИЛИ
3. Уберите параметр `model="gpt-4"` из вызова в `bot.py`

---

## Проверка работы

После переключения на GPT-4:

1. Запустите бота: `python bot.py`
2. Отправьте тестовое сообщение боту
3. Проверьте логи в `bot.log` - там должно быть указано `model=gpt-4`
4. Убедитесь, что ответы приходят (они будут медленнее, но качественнее)

---

## Доступные модели через ProxyAPI.ru

- `gpt-3.5-turbo` - быстрая и экономичная модель
- `gpt-4` - более качественная, но медленная и дорогая модель
- `gpt-4-turbo` - улучшенная версия GPT-4 (если доступна)
- `gpt-4o` - последняя версия GPT-4 (если доступна)

**Примечание:** Доступность моделей зависит от вашего тарифного плана ProxyAPI.ru

---

## Пример полного config.py с поддержкой .env

```python
"""Конфигурация бота"""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
PROXYAPI_API_KEY = os.getenv("PROXYAPI_API_KEY")
PROXYAPI_URL = "https://api.proxyapi.ru/openai/v1/chat/completions"
MODEL = os.getenv("MODEL", "gpt-3.5-turbo")  # По умолчанию GPT-3.5-turbo
MAX_CONTEXT_MESSAGES = 10

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")
if not PROXYAPI_API_KEY:
    raise ValueError("PROXYAPI_API_KEY не найден в .env файле")
```

Тогда в `.env` можно добавить:
```
BOT_TOKEN=ваш_токен_бота
PROXYAPI_API_KEY=ваш_ключ_proxyapi
MODEL=gpt-4
```

