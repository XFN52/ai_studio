# 🤖 Google AI Studio API (OpenAI-Compatible Wrapper)

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=playwright)](https://playwright.dev/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

Этот проект предоставляет OpenAI-совместимый API интерфейс для **Google AI Studio**, используя автоматизацию браузера через **Playwright**. Он позволяет использовать новейшие модели (Gemini 1.5 Pro/Flash) программно, обходя ограничения официального API и используя возможности веб-интерфейса.

---

## ✨ Основные возможности

- 🚀 **OpenAI-совместимость:** Интегрируйте Gemini в существующие приложения, просто сменив `base_url`.
- 🖼️ **Мультимодальность:** Поддержка анализа изображений (Vision) через Base64 или URL.
- 🔄 **Ротация аккаунтов:** Автоматическое переключение между несколькими Google-аккаунтами при достижении лимитов.
- 🛡️ **Безопасность:** Интеллектуальная обработка сессий и защита конфиденциальных данных.
- ⚡ **Auto-Reload:** Удобная разработка с автоматической перезагрузкой сервера при изменениях.
- 🧪 **Формулы и Markdown:** Поддержка LaTeX и чистого форматирования ответов.

---

## 🛠️ Установка и запуск

### 1. Требования
- Python 3.10+
- Браузер Chromium (устанавливается через Playwright)

### 2. Клонирование и настройка
```bash
git clone https://github.com/YOUR_USERNAME/ai_studio.git
cd ai_studio
python -m venv venv
source venv/bin/activate  # На Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

### 3. Запуск
- **Windows:** Просто запустите `start.bat`.
- **Другие ОС:** `python dev.py`.

При первом запуске откроется окно браузера. **Авторизуйтесь в своем Google-аккаунте.** Сессия будет сохранена в папку `chrome-data-*`, и вам не придется входить снова.

---

## 🚀 Использование (API)

По умолчанию API доступен по адресу: `http://127.0.0.1:8000/v1/chat/completions`

### Пример на Python (с использованием библиотеки `openai`)
```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="not-needed")

response = client.chat.completions.create(
    model="gemini-1.5-pro",
    messages=[{"role": "user", "content": "Объясни квантовую запутанность простыми словами."}]
)

print(response.choices[0].message.content)
```

---

## ⚙️ Конфигурация

Настройки находятся в файле `dev.py`:
- `NUM_ACCOUNTS`: Количество используемых профилей Chrome.
- `HEADLESS`: Запуск браузера в фоновом режиме (True/False).
- `API_HOST` / `API_PORT`: Настройка адреса сервера.

---

## ⚠️ Важное предупреждение (Security)

Папки `chrome-data-*` содержат ваши активные сессии Google. **НИКОГДА** не выкладывайте их в публичный доступ. Они автоматически добавлены в `.gitignore`.

---

## 📝 Лицензия
MIT
