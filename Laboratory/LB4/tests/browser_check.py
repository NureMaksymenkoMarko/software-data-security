"""Необов'язкова інтеграційна перевірка: pip install playwright; playwright install chromium."""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
URL="http://localhost:8000"
def main():
    server=subprocess.Popen([sys.executable,str(ROOT/"server.py")],stdout=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(URL,timeout=.5).close()
                break
            except OSError:
                time.sleep(.1)
        with sync_playwright() as p:
            # У контейнері використовуємо встановлений Chromium, на Windows — Playwright Chromium.
            import os
            executable=os.environ.get("CHROMIUM_PATH")
            browser=p.chromium.launch(executable_path=executable, args=["--no-sandbox"] if executable else [])
            context=browser.new_context(viewport={"width":1400,"height":1000})
            pages=[]
            errors=[]
            for name in ["Марко","Олена","Іван"]:
                page=context.new_page()
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.goto(URL)
                page.locator("#name").fill(name)
                page.get_by_role("button",name="Приєднатися").click()
                expect(page.locator("#room")).to_be_visible()
                pages.append(page)
            for page in pages:
                expect(page.locator("#count")).to_have_text("3")
                expect(page.locator("#keys li")).to_have_count(2)
            def fingerprint(page,name):
                return page.locator("#keys li").filter(has_text=name+" · ").inner_text().split(" · ")[1]
            for i,j,ni,nj in [(0,1,"Марко","Олена"),(0,2,"Марко","Іван"),(1,2,"Олена","Іван")]:
                assert fingerprint(pages[i],nj)==fingerprint(pages[j],ni)
            print("PASS: 3 вкладки, 3 попарні відбитки збігаються.")
            for idx,text in enumerate(["Привіт від Марка! 🔐","Вітаю від Олени!","Повідомлення Івана"]):
                page=pages[idx]
                page.locator("#message").fill(text)
                page.locator("#sendButton").click()
                for recipient in pages:
                    expect(recipient.locator("#messages .message").filter(has_text=text)).to_have_count(1)
                expect(page.locator("#sendStatus")).to_contain_text("2 отримувачів")
            expect(pages[0].locator("#packets .packet")).to_have_count(6)
            assert "Привіт від Марка" not in pages[0].locator("#packets").inner_text()
            print("PASS: кожен з 3 учасників надсилає повідомлення двом іншим; 6 пакетів без відкритого тексту.")
            expect(pages[0].locator("#calculation")).to_contain_text("K₁ = 19^6 mod 23 = 2")
            print("PASS: навчальний приклад K = 2.")
            output=ROOT/"test-output"
            output.mkdir(exist_ok=True)
            for i,page in enumerate(pages,1):
                page.screenshot(path=str(output/f"chat-{i}.png"),full_page=True)
            fourth=context.new_page()
            fourth.goto(URL)
            fourth.locator("#name").fill("Анна")
            fourth.get_by_role("button",name="Приєднатися").click()
            expect(fourth.locator("#count")).to_have_text("4")
            expect(fourth.locator("#keys li")).to_have_count(3)
            for page in pages:
                expect(page.locator("#count")).to_have_text("4")
                expect(page.locator("#keys li")).to_have_count(3)
            fourth.locator("#message").fill("Четвертий учасник")
            fourth.locator("#sendButton").click()
            for page in pages:
                expect(page.locator("#messages .message").filter(has_text="Четвертий учасник")).to_have_count(1)
            fourth.get_by_role("button",name="Вийти").click()
            for page in pages:
                expect(page.locator("#count")).to_have_text("3")
            print("PASS: четвертий учасник надсилає трьом іншим, вихід оновлює список.")
            assert not errors,errors
            print("PASS: помилок JavaScript немає.")
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)

if __name__=="__main__":
    main()
