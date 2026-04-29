import requests
import os

# Имя файла с промптом
PROMPT_FILE = "prompt.txt"

if not os.path.exists(PROMPT_FILE):
    print(f"Файл {PROMPT_FILE} не найден. Создаю пустой файл, впиши туда свой запрос и запусти снова.")
    with open(PROMPT_FILE, "w", encoding="utf-8") as f:
        f.write("Напиши длинную формулу")
    exit(1)

with open(PROMPT_FILE, "r", encoding="utf-8") as f:
    prompt_text = f.read().strip()

if not prompt_text:
    print(f"Файл {PROMPT_FILE} пуст. Напиши туда запрос.")
    exit(1)

print(f"Отправляем запрос к нашему локальному API (длина текста: {len(prompt_text)} символов)...")
response = requests.post(
    "http://localhost:8000/v1/chat/completions",
    json={"messages": [{"role": "user", "content": prompt_text}]},
    timeout=300 # Даем больше времени
)

if response.status_code == 200:
    data = response.json()
    print("\nПолный ответ JSON:")
    print(data)
    
    print("\n------------------------------")
    print("Текст ответа от модели:")
    print(data["choices"][0]["message"]["content"])
    print("------------------------------")
else:
    print(f"Ошибка: {response.status_code}")
    print(response.text)
