"""เทสต์การเพิ่มรายการ: เปิดหน้าเว็บจริงใน Chromium แล้วพิมพ์ + กดเพิ่ม"""
import os
import unittest

from playwright.sync_api import sync_playwright

PAGE_URL = "file://" + os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "index.html"))
CHROME_PATH = os.environ.get("CHROME_PATH")  # ใช้ในเครื่องที่ไม่มี Chromium ของ Playwright โดยตรง


class AddItemTest(unittest.TestCase):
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

    def test_add_item_shows_in_list(self):
        self.add_item("ซื้อนม")
        self.assertEqual(self.page.locator("#todo-list li").count(), 1)

    def test_empty_input_does_not_add(self):
        self.page.fill("#new-item", "   ")
        self.page.click("#add-btn")
        self.page.wait_for_timeout(200)
        self.assertEqual(self.page.locator("#todo-list li").count(), 0)
        self.assertEqual(self.page.inner_text("#hint"), "พิมพ์รายการก่อนกดเพิ่ม")
        self.assertTrue(self.page.locator("#empty").is_visible())

    def test_reload_keeps_items(self):
        self.add_item("ส่งการบ้าน")
        self.page.reload()
        self.page.wait_for_load_state("load")
        self.assertEqual(self.page.locator("#todo-list li span").all_text_contents(), ["ส่งการบ้าน"])

    def test_html_text_is_shown_literally(self):
        payload = '<img src=x onerror="window.__xss=1"><b>หนา</b>'
        self.add_item(payload)
        self.assertEqual(self.page.locator("#todo-list li span").all_text_contents(), [payload])
        self.assertEqual(self.page.locator("#todo-list img, #todo-list b").count(), 0)
        self.assertTrue(self.page.evaluate("() => typeof window.__xss === 'undefined'"))


if __name__ == "__main__":
    unittest.main()
