import requests
import time
import json

# URL нашего локального API
API_URL = "http://localhost:8000/v1/chat/completions"

# Генерируем ОЧЕНЬ длинный текст для промпта
# 100 абзацев текста (Lorem Ipsum)
lorem_ipsum = """Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.\n\n"""

long_text = lorem_ipsum * 100

print(f"Подготавливаем промпт длиной {len(long_text)} символов...")

payload = {
    "model": "gemini-2.5-pro",
    "messages": [
        {
            "role": "user",
            "content": f"Сделай краткий саммари этого огромного текста в 3 предложения: \n\n{long_text}"
        }
    ]
}

print("Отправляем длинный запрос к локальному API (это может занять какое-то время)...")
start_time = time.time()

try:
    response = requests.post(API_URL, json=payload, timeout=300)
    
    print(f"\nВремя выполнения: {time.time() - start_time:.2f} секунд")
    print(f"Статус код: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("\nУСПЕШНО! Ответ от модели:\n" + "-"*50)
        print(data['choices'][0]['message']['content'])
        print("-" * 50)
    else:
        print("\nОШИБКА!\n" + "-"*50)
        print(response.text)
        print("-" * 50)
        
except Exception as e:
    print(f"\nОшибка при отправке запроса: {e}")
