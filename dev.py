import os
import sys
import time
import subprocess

def start_server():
    print("\n--- Запуск сервера main.py ---")
    
    # Читаем флаги прямо из этого файла (пользователь может менять их тут)
    # По умолчанию ищем их в переменных среды (переданных из консоли или измененных ниже)
    env = os.environ.copy()
    
    # --- НАСТРОЙКИ МУЛЬТИ-АККАУНТОВ ---
    NUM_ACCOUNTS = 5         # 1. Сколько всего аккаунтов использовать?
    ADD_NEW_ACCOUNT = False  # 2. Установите True для авторизации в новом профиле
    HEADLESS = False         # 3. Запускать в фоновом режиме?
    API_HOST = "127.0.0.1"   # 4. Хост сервера (127.0.0.1 для безопасности)
    API_PORT = "8000"        # 5. Порт сервера
    # ----------------------------------
    
    # ВНИМАНИЕ: Папки chrome-data-* содержат ваши сессии Google. 
    # НЕ ПУБЛИКУЙТЕ ИХ В ОТКРЫТЫЙ ДОСТУП!
    
    env["NUM_ACCOUNTS"] = str(NUM_ACCOUNTS)
    env["ADD_NEW_ACCOUNT"] = "1" if ADD_NEW_ACCOUNT else "0"
    env["HEADLESS"] = "1" if HEADLESS else "0"
    env["API_HOST"] = API_HOST
    env["API_PORT"] = API_PORT
    
    return subprocess.Popen([sys.executable, "main.py"], env=env)

def watch():
    script_to_watch = "main.py"
    if not os.path.exists(script_to_watch):
        print(f"Ошибка: {script_to_watch} не найден.")
        return

    last_mtime = os.path.getmtime(script_to_watch)
    process = start_server()

    try:
        while True:
            time.sleep(1) # Проверяем изменения каждую секунду
            
            # Если процесс упал, перезапускаем сами
            if process.poll() is not None:
                print("\n[DEV] Процесс сервера упал. Ждем изменений в коде для перезапуска...")
                
            current_mtime = os.path.getmtime(script_to_watch)
            if current_mtime != last_mtime:
                print("\n[DEV] Изменение в main.py обнаружено! Останавливаем старый сервер...")
                if process.poll() is None:
                    try:
                        # На Windows p.terminate() жестко завершит процесс
                        process.terminate()
                        process.wait(timeout=5)
                    except Exception:
                        os.system(f"taskkill /F /PID {process.pid}")
                
                # Ждем чуть-чуть для освобождения портов
                time.sleep(1) 
                
                last_mtime = current_mtime
                process = start_server()
                
    except KeyboardInterrupt:
        print("\nОстановка DEV-сервера...")
        if process.poll() is None:
            process.terminate()

if __name__ == "__main__":
    print("=== АВТО-ПЕРЕЗАГРУЗКА ДЛЯ WINDOWS ВКЛЮЧЕНА ===")
    print("Dev сервер следит за изменениями в main.py\n")
    watch()
