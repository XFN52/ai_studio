# Инструкция по использованию AI Studio API (Playwright Automation)

Этот интерфейс позволяет использовать Google AI Studio как обычный OpenAI-совместимый API. Он автоматизирует браузер через Playwright, что позволяет обходить ограничения официального API и использовать новейшие модели (например, Gemini 1.5 Pro/Flash) бесплатно в рамках веб-интерфейса.

## 1. Запуск и Остановка
- **Запуск:** Запустите файл `start.bat`. После этого откроется окно браузера. Если вы не авторизованы, войдите в свой Google-аккаунт. Сервер будет доступен по адресу: `http://localhost:8000`.
- **Остановка:** Запустите файл `stop.bat` или нажмите `Ctrl+C` в окне сервера.

## 2. Формат запросов (OpenAI Compatible)
API работает через эндпоинт `/v1/chat/completions`.

### Текстовый запрос (Python)
```python
import requests

url = "http://localhost:8000/v1/chat/completions"
payload = {
    "model": "gemini-1.5-pro",
    "messages": [
        {"role": "user", "content": "Напиши длинную формулу лагранжиана стандартной модели"}
    ]
}

response = requests.post(url, json=payload)
print(response.json()['choices'][0]['message']['content'])
```

### Запрос с картинкой (Vision)
Поддерживается передача Base64 или прямых ссылок.
```python
import requests
import base64

def image_to_base64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode('utf-8')

url = "http://localhost:8000/v1/chat/completions"
image_base64 = image_to_base64("1.jpeg")

payload = {
    "model": "gemini-1.5-pro",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Что на этой картинке?"},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}
                }
            ]
        }
    ]
}

response = requests.post(url, json=payload)
print(response.json()['choices'][0]['message']['content'])
```

## 3. Особенности и Настройки
- **Raw Mode:** Скрипт автоматически включает "Raw Mode" в настройках AI Studio, поэтому формулы LaTeX приходят в исходном виде (например, через `$$` или `$`).
- **Очистка текста:** API автоматически вырезает из ответа блоки "Thinking", сноски типа `[1]` и другие артефакты интерфейса Google.
- **Chrome Data:** Сессия (логин) сохраняется в папку `chrome-data`. Вам не нужно логиниться каждый раз.
- **Таймаут:** Генерация может занимать до 60 секунд.

## 4. Ошибки
Если запрос завершился ошибкой 500:
1. Проверьте окно браузера (возможно, Google запросил капчу или подтверждение).
2. В папке проекта появится файл `last_error.png` со скриншотом ошибки.
3. Проверьте логи в окне `start.bat`.
