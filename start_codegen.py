import os
from playwright.sync_api import sync_playwright

CHROME_DATA_PATH = os.path.abspath("chrome-data-1")

with sync_playwright() as p:
    # Запускаем браузер с отключенными флагами автоматизации (режим "человека")
    context = p.chromium.launch_persistent_context(
        user_data_dir=CHROME_DATA_PATH,
        headless=False,
        ignore_default_args=["--enable-automation"],
        args=[
            "--disable-blink-features=AutomationControlled", 
            "--start-maximized"
        ]
    )
    
    page = context.pages[0] if context.pages else context.new_page()
    page.goto("https://aistudio.google.com/app/prompts/new_chat")
    
    print("Открываю Inspector (Codegen)...")
    # Эта команда ставит скрипт на паузу и открывает то самое окно записи Codegen!
    page.pause() 
