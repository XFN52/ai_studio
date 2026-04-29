import os
import sys
import asyncio
import time


from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from playwright.async_api import async_playwright
import base64
import tempfile
import re
import json
import traceback

# Настройки из переменных окружения
num_accounts = int(os.environ.get("NUM_ACCOUNTS", "1"))
add_new_account = os.environ.get("ADD_NEW_ACCOUNT", "0") == "1"
headless_mode = os.environ.get("HEADLESS", "0") == "1"
current_account_idx = 1

# Глобальные переменные для Playwright
pw = None
browser = None
page = None

async def init_browser_env(idx, wait_for_login=False):
    global pw, browser, page
    
    print(f"\n--- Закрытие старого окна (если есть) ---")
    try:
        if browser: await browser.close()
        if pw: await pw.stop()
    except: pass

    print(f"--- Запуск браузера Playwright для Аккаунта №{idx} ---")
    pw = await async_playwright().start()
    
    # Теперь мы используем разные папки: chrome-data-1, chrome-data-2 и т.д.
    user_data_dir = os.path.join(os.getcwd(), f"chrome-data-{idx}")
    
    try:
        browser = await pw.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=headless_mode,
            permissions=['clipboard-read', 'clipboard-write'],
            ignore_default_args=["--enable-automation"],
            args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
            no_viewport=True
        )
    except Exception as e:
        print(f"[Аккаунт {idx}] Ошибка (возможно папка заблокирована): {e}")
        if sys.platform == "win32":
            os.system("taskkill /F /IM chrome.exe /T")
        await asyncio.sleep(2)
        browser = await pw.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=headless_mode,
            permissions=['clipboard-read', 'clipboard-write'],
            ignore_default_args=["--enable-automation"],
            args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
            no_viewport=True
        )
    
    if len(browser.pages) > 0:
        page = browser.pages[0]
    else:
        page = await browser.new_page()
        
    print(f"[Аккаунт {idx}] Открываем Google AI Studio...")
    try:
        await page.goto("https://aistudio.google.com/app/prompts/new_chat", timeout=60000)
    except Exception as e:
        print(f"Предупреждение: Не удалось открыть AI Studio сразу: {e}")
        
    if wait_for_login:
        print("\n" + "="*60)
        print(f" РЕЖИМ ДОБАВЛЕНИЯ НОВОГО АККАУНТА (№{idx}) ")
        print(" Пожалуйста, авторизуйтесь в Google прямо сейчас в браузере!")
        print(" У вас есть 2 минуты. Затем API продолжит работу.")
        print("="*60 + "\n")
        await asyncio.sleep(120)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if add_new_account:
        # Если мы добавляем новый, сразу запускаем браузер под индекс NUM_ACCOUNTS и даем время
        await init_browser_env(num_accounts, wait_for_login=True)
        global current_account_idx
        current_account_idx = num_accounts
    else:
        # Стандартный запуск
        await init_browser_env(current_account_idx)
        print("Ожидаем загрузки. Пожалуйста, авторизуйтесь в Google-аккаунте, если еще не сделали этого.")
    
    try:
        yield
    finally:
        # Очистка ресурсов
        print("Закрываем браузер при отключении сервера...")
        try:
            if browser: await browser.close()
            if pw: await pw.stop()
        except: pass

app = FastAPI(lifespan=lifespan)

class ContentItem(BaseModel):
    type: str
    text: str | None = None
    image_url: dict | None = None

class Message(BaseModel):
    role: str
    content: str | list[ContentItem]

class GenerateRequest(BaseModel):
    messages: list[Message] # Теперь поддерживает мультимодальность [{"role": "user", "content": [{"type": "text", "text": "..."}, {"type": "image_url", "image_url": {"url": "base64..."}}]}]

@app.post("/v1/chat/completions")
async def generate_text(req: GenerateRequest):
    """
    Эндпоинт, который имитирует API OpenAI, но шлет запросы через веб-интерфейс
    """
    global page, current_account_idx
    
    if not page:
        raise HTTPException(status_code=500, detail="Браузер не инициализирован")
        
    # Извлекаем промпт и картинки
    last_msg = next((m for m in reversed(req.messages) if m.role == "user"), None)
    if not last_msg:
        raise HTTPException(status_code=400, detail="В массиве messages нет сообщения от пользователя")
    
    prompt = ""
    image_data_list = [] # Список base64 данных или URL картинок
    
    if isinstance(last_msg.content, str):
        prompt = last_msg.content
    else:
        for item in last_msg.content:
            if item.type == "text":
                prompt += (item.text or "")
            elif item.type == "image_url" and item.image_url:
                url = item.image_url.get("url", "")
                if url.startswith("data:image"):
                    # Извлекаем чистый base64
                    base64_data = url.split(",")[1] if "," in url else url
                    image_data_list.append(base64_data)
                else:
                    image_data_list.append(url) # Если это прямая ссылка
    
    if not prompt and not image_data_list:
        raise HTTPException(status_code=400, detail="Пустой промпт")
        
    # --- ЛОГИКА РОТАЦИИ АККАУНТОВ ---
    max_attempts_per_account = 2
    max_total_attempts = num_accounts * max_attempts_per_account
    attempts_total = 0
    attempts_this_account = 0
    last_error_str = "Неизвестная ошибка"
    last_response_text = ""
    is_limit_msg = False
    
    while attempts_total < max_total_attempts:
        try:
            t0 = time.time()
            temp_files = []
            
            # Переходим на страницу нового чата перед каждым запросом
            print(f"[{time.time()-t0:.2f}s][Акк №{current_account_idx} | Попытка {attempts_this_account+1}/{max_attempts_per_account}] Переход на чат...")
            try:
                await page.goto("https://aistudio.google.com/app/prompts/new_chat", timeout=45000, wait_until="domcontentloaded")
            except Exception as e:
                print(f"[{time.time()-t0:.2f}s] Navigation error: {e}")
                raise e
            
            # --- НАДЕЖНЫЙ ПОИСК ПОЛЯ ВВОДА ---
            target_input = page.get_by_role("textbox", name="Enter a prompt").first
            await target_input.wait_for(state="visible", timeout=15000)
            await asyncio.sleep(1)
            
            # 1. Загружаем картинки, если они есть
            if image_data_list:
                print(f"[{time.time()-t0:.2f}s] Загрузка картинок ({len(image_data_list)} шт.)...")
                for img_b64 in image_data_list:
                    tf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                    tf.write(base64.b64decode(img_b64))
                    tf.close()
                    temp_files.append(tf.name)

                try:
                    file_input = await page.query_selector('input[data-test-upload-file-input]')
                    if not file_input:
                        await page.locator('[data-test-id="add-media-button"]').click(timeout=5000, force=True)
                        await asyncio.sleep(0.2)
                        upload_item = page.get_by_role("menuitem", name="Upload files").first
                        if await upload_item.is_visible():
                            async with page.expect_file_chooser() as fc_info:
                                await upload_item.click(force=True)
                            file_chooser = await fc_info.value
                            await file_chooser.set_files(temp_files)
                            file_input = True
                    
                    if file_input and file_input is not True:
                        await file_input.set_input_files(temp_files)
                    
                    await asyncio.sleep(1) 
                    await page.keyboard.press("Escape")
                    await asyncio.sleep(0.1)
                except Exception as file_err:
                    print(f"Ошибка при загрузке файлов: {file_err}")

            # 2. Вводим текст
            await target_input.fill(prompt)
            await target_input.press("Space")
            await target_input.press("Backspace")
            
            # 3. НАДЕЖНЫЙ ЗАПУСК
            await page.keyboard.press("Control+Enter")
            print(f"[{time.time()-t0:.2f}s] Отправлен промпт")
            
            # 4. Проверка старта генерации и лимитов
            error_detected = False
            for _ in range(20): # Ждем до 4 секунд
                if await page.get_by_text(re.compile("reached your rate limit|try again later|internal error", re.IGNORECASE)).is_visible():
                    error_detected = True
                    break
                if await page.get_by_role("button", name=re.compile("Stop", re.IGNORECASE)).first.is_visible():
                    break
                await asyncio.sleep(0.2)
            
            if error_detected:
                raise Exception("Обнаружен текст ошибки (лимит или internal error) сразу после запуска.")

            # 5. Ждем завершения генерации
            stop_btn = page.get_by_role("button", name=re.compile("Stop", re.IGNORECASE)).first
            try:
                await stop_btn.wait_for(state="visible", timeout=10000)
                # Ждем пока кнопка исчезнет, но параллельно мониторим ошибки (internal error может вылезти в середине)
                for _ in range(240): # Максимум 120 секунд
                    if not await stop_btn.is_visible():
                        break
                    if await page.get_by_text(re.compile("internal error|reached your rate limit|try again later", re.IGNORECASE)).is_visible():
                        raise Exception("Обнаружен текст ошибки (internal error / rate limit) во время генерации!")
                    await asyncio.sleep(0.5)
                print(f"[{time.time()-t0:.2f}s] Генерация окончена")
            except Exception as e:
                # Если вылетела наша Exception из цикла
                if "Обнаружен текст" in str(e):
                    raise e
                # Если кнопка Stop так и не появилась или скрылась по таймауту
                elif await page.get_by_text(re.compile("reached your rate limit|try again later|internal error", re.IGNORECASE)).is_visible():
                    raise Exception("Обнаружен текст ошибки.")
                else:
                    print(f"[{time.time()-t0:.2f}s] Кнопка Stop исчезла или таймаут ожидания.")
            
            await asyncio.sleep(0.2) 
            
            # 6. КОПИРУЕМ РЕЗУЛЬТАТ
            # Берем последний ms-chat-turn вместо медленного фильтра по тексту
            last_turn = page.locator("ms-chat-turn").last
            
            try:
                # 1. Жесткий скролл к нижнему краю последнего сообщения (false = bottom)
                await last_turn.evaluate("el => el.scrollIntoView(false)")
                await asyncio.sleep(0.5)
                
                # 2. Активируем hover чисто через JS, чтобы браузер отрендерил кнопку опций
                await last_turn.evaluate("el => el.dispatchEvent(new MouseEvent('mouseenter', {bubbles: true}))")
                await last_turn.evaluate("el => el.dispatchEvent(new MouseEvent('mouseover', {bubbles: true}))")
                await asyncio.sleep(0.5)
                
                # 3. Находим кнопку Open options внутри этого ответа и кликаем через JS
                options_btn = last_turn.get_by_label("Open options").last
                await options_btn.evaluate("el => el.click()")
                await asyncio.sleep(0.5)
                
                # 4. Меню "Copy as markdown" появляется на странице, кликаем через JS
                copy_btn = page.get_by_role("menuitem", name="Copy as markdown").last
                await copy_btn.evaluate("el => el.click()")
                await asyncio.sleep(0.5)
                
                # 5. Считываем буфер обмена
                last_response_text = await page.evaluate("navigator.clipboard.readText()")
            except Exception as e:
                print(f"Ошибка при попытке скопировать результат: {e}")
                import traceback
                traceback.print_exc()
                last_response_text = ""

            # ЕСЛИ ТЕКСТ ПУСТОЙ или В НЕМ ОШИБКА — тоже выбрасываем как Exception
            is_limit_msg = any(x in last_response_text.lower() for x in ["reached your rate limit", "try again later", "please try again", "internal error"])
            
            if not last_response_text or len(last_response_text.strip()) < 2 or is_limit_msg:
                if is_limit_msg:
                    raise Exception("Скопированный текст содержит сообщение об ошибке/лимите.")
                else:
                    raise Exception("Скопирован пустой текст. Вероятно, сбой UI.")

            # Если всё успешно - очищаем за собой и возвращаем ответ
            await page.evaluate("navigator.clipboard.writeText('')")
            for f in temp_files:
                if os.path.exists(f): os.remove(f)
            
            return {
                "choices": [{"message": {"role": "model", "content": last_response_text}}]
            }
            
        except Exception as e:
            # Сюда приходят ВСЕ ошибки: обычные, пустые ответы, rate limit, internal error
            last_error_str = str(e)
            print(f"\n[!!!] ОШИБКА НА АККАУНТЕ №{current_account_idx}: {last_error_str}")
            
            # Пытаемся почистить временные файлы при ошибке
            for f in locals().get('temp_files', []):
                if os.path.exists(f): os.remove(f)
            
            attempts_total += 1
            attempts_this_account += 1
            
            if attempts_total >= max_total_attempts:
                print("[!!!] Исчерпаны ВСЕ попытки на ВСЕХ аккаунтах.")
                # Если мы дошли до конца и последняя ошибка - это прям текст лимита в буфере, вернем его как 200 OK 
                # (чтобы клиент сам мог прочитать "Rate limit" и понять)
                if last_response_text and is_limit_msg:
                     return {"choices": [{"message": {"role": "model", "content": last_response_text}}]}
                else:
                     raise HTTPException(status_code=500, detail=f"Все попытки исчерпаны. Последняя ошибка: {last_error_str}")
                     
            if attempts_this_account >= max_attempts_per_account:
                # Меняем аккаунт
                current_account_idx = (current_account_idx % num_accounts) + 1
                attempts_this_account = 0
                print(f"[*] Лимит попыток ({max_attempts_per_account}) для этого аккаунта исчерпан. РОТАЦИЯ: Переключаемся на Акк №{current_account_idx}...")
                await init_browser_env(current_account_idx)
            else:
                print(f"[*] Пробуем ПЕРЕЗАПУСТИТЬ генерацию на ЭТОМ ЖЕ аккаунте №{current_account_idx} (Попытка {attempts_this_account+1}/{max_attempts_per_account})...")
                # Цикл while пойдет на следующий круг без смены current_account_idx
            
            continue

if __name__ == "__main__":
    import uvicorn
    # Из-за внутренних багов Uvicorn с сокетами в Windows (WinError 87) при использовании Playwright,
    # встроенный reload=True здесь отключен.
    # Для автоматической перезагрузки мы используем отдельный скрипт dev.py
    host = os.environ.get("API_HOST", "127.0.0.1")
    port = int(os.environ.get("API_PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
