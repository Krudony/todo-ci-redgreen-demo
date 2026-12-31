"""เทสต์การลบรายการ: เปิดหน้าเว็บจริงใน Chromium แล้วกดลบ ตรวจว่าลบเฉพาะรายการนั้นและหายถาวร"""
import os
import unittest

from playwright.sync_api import sync_playwright

PAGE_URL = "file://" + os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
CHROME_PATH = os.environ.get("CHROME_PATH")  # ใช้ในเครื่องที่ไม่มี Chromium ของ Playwright โดยตรง


class DeleteItemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        if CHROME_PATH:
            cls.browser = cls.pw.chromium.launch(executable_path=CHROME_PATH)
        else:
            cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        self.page.goto(PAGE_URL)

    def tearDown(self):
        self.context.close()

    def add_item(self, text):
        self.page.fill("#new-item", text)
        self.page.click("#add-btn")
        try:
            self.page.wait_for_function(
                "(t) => Array.from(document.querySelectorAll('#todo-list li span'))"
                ".some((el) => el.textContent === t)",
                arg=text,
                timeout=3000,
            )
        except Exception:
            seen = self.page.locator("#todo-list li").all_inner_texts()
            raise AssertionError(
                "กดปุ่มเพิ่มแล้วไม่เห็นรายการ %r ในหน้าเว็บ (รายการที่เห็นตอนนี้: %r)" % (text, seen)
            )

    def test_delete_button_removes_only_that_item(self):
        self.add_item("รายการแรก")
        self.add_item("รายการที่สอง")
        self.assertEqual(self.page.locator("#todo-list li").count(), 2)
        self.page.locator("#todo-list li").nth(0).locator(".delete-btn").click()
        self.page.wait_for_function("() => document.querySelectorAll('#todo-list li').length === 1")
        self.assertEqual(self.page.locator("#todo-list li span").all_text_contents(), ["รายการที่สอง"])
        self.page.reload()
        self.page.wait_for_load_state("load")
        self.assertEqual(self.page.locator("#todo-list li span").all_text_contents(), ["รายการที่สอง"])

    def test_delete_last_item_shows_empty_message(self):
        self.add_item("มีรายการเดียว")
        self.page.locator("#todo-list .delete-btn").click()
        self.page.wait_for_function("() => document.querySelectorAll('#todo-list li').length === 0")
        self.assertEqual(self.page.inner_text("#hint"), "ลบรายการแล้ว")
        self.assertTrue(self.page.locator("#empty").is_visible())


if __name__ == "__main__":
    unittest.main()
