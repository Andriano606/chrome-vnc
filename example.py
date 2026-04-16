"""
Два способи відкрити сайт з Cloudflare:

  1. connect_existing  — підключення до Chrome що вже запущений у контейнері
                         (видно через noVNC на :6080)
  2. launch_stealth    — запуск нового Chrome через undetected-chromedriver
                         (найкращий обхід автоматизаційних перевірок)

Запусти контейнер, потім з хосту:
    python3 example.py
"""

import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# ─────────────────────────────────────────────
# Спосіб 1: підключення до існуючого Chrome
# (той самий Chrome що видно через noVNC)
# Плюси: бачиш у браузері що відбувається
# Мінуси: navigator.webdriver може бути виставлений
# ─────────────────────────────────────────────
def connect_existing(host="localhost", port=9222):
    options = Options()
    options.debugger_address = f"{host}:{port}"
    driver = webdriver.Chrome(options=options)
    return driver


# ─────────────────────────────────────────────
# Спосіб 2: undetected-chromedriver
# Найкращий для сайтів з Cloudflare
# Патчить всі automation-маркери в Chrome
# ─────────────────────────────────────────────
def launch_stealth(headless=False):
    import undetected_chromedriver as uc

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    # Реалістичний viewport
    options.add_argument("--window-size=1920,1080")
    # Не змінювати мову — Cloudflare перевіряє
    options.add_argument("--lang=uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7")

    driver = uc.Chrome(
        options=options,
        headless=headless,
        use_subprocess=True,
    )
    return driver


def wait_for_cloudflare(driver, timeout=15):
    """Чекає поки Cloudflare challenge пройде (сторінка перестане бути challenge)."""
    print("  Чекаємо на Cloudflare challenge...")
    deadline = time.time() + timeout
    while time.time() < deadline:
        title = driver.title.lower()
        if "just a moment" not in title and "checking your" not in title:
            print("  Challenge пройдено!")
            return True
        time.sleep(1)
    print("  Challenge не пройдено за таймаут.")
    return False


def main():
    url = "https://example.com"   # ← заміни на сайт з Cloudflare

    # --- Спосіб 1 ---
    print("=== Спосіб 1: existing Chrome (noVNC) ===")
    try:
        driver = connect_existing()
        driver.get(url)
        wait_for_cloudflare(driver, timeout=15)
        print(f"Заголовок: {driver.title}")
        print(f"URL:       {driver.current_url}")
        # НЕ закриваємо — Chrome залишається відкритим у noVNC
    except Exception as e:
        print(f"Помилка: {e}")

    print()

    # --- Спосіб 2 ---
    print("=== Спосіб 2: undetected-chromedriver ===")
    try:
        driver2 = launch_stealth(headless=False)
        driver2.get(url)
        wait_for_cloudflare(driver2, timeout=20)
        print(f"Заголовок: {driver2.title}")
        print(f"URL:       {driver2.current_url}")

        # Далі можна скрейпити як звичайно
        # elem = driver2.find_element(By.CSS_SELECTOR, "h1")

        time.sleep(3)
        driver2.quit()
    except Exception as e:
        print(f"Помилка: {e}")


if __name__ == "__main__":
    main()
