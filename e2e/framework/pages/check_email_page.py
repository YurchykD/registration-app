from __future__ import annotations

import re
from urllib.parse import quote

import allure
from playwright.sync_api import Locator, Page, expect

from framework.pages.base_page import BasePage

CAPTCHA_RE = re.compile(r"(\d+)\s*\+\s*(\d+)")


class CheckEmailPage(BasePage):
    path = "/check-email"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_for(self, email: str) -> CheckEmailPage:
        with allure.step(f"Відкрити «Перевірте пошту» для {email}"):
            self.page.goto(f"{self.path}?email={quote(email)}")
        return self

    # ---------------------------------------------------------------- locators
    @property
    def message(self) -> Locator:
        return self.page.get_by_test_id("check-email-message")

    @property
    def email_address(self) -> Locator:
        return self.page.get_by_test_id("check-email-address")

    @property
    def resend_button(self) -> Locator:
        return self.page.get_by_test_id("resend-button")

    @property
    def resend_timer(self) -> Locator:
        return self.page.get_by_test_id("resend-timer")

    @property
    def resend_seconds(self) -> Locator:
        return self.page.get_by_test_id("resend-seconds")

    @property
    def captcha_block(self) -> Locator:
        return self.page.get_by_test_id("captcha-block")

    @property
    def captcha_question(self) -> Locator:
        return self.page.get_by_test_id("captcha-question")

    @property
    def captcha_input(self) -> Locator:
        return self.page.get_by_test_id("captcha-input")

    @property
    def resend_limit(self) -> Locator:
        return self.page.get_by_test_id("resend-limit")

    # ---------------------------------------------------------------- actions
    @allure.step("Дочекатися, поки кнопка повторного листа стане активною")
    def wait_resend_available(self, cooldown_s: int) -> None:
        # Таймер на сторінці сам розблокує кнопку: чекаємо стан, а не секунди
        expect(self.resend_button).to_be_enabled(timeout=(cooldown_s + 3) * 1000)

    def solve_captcha(self) -> str:
        question = self.captcha_question.inner_text()
        match = CAPTCHA_RE.search(question)
        assert match, f"Unexpected captcha question: {question!r}"
        answer = str(int(match.group(1)) + int(match.group(2)))
        with allure.step(f"Розв'язати капчу «{question}» → {answer}"):
            self.captcha_input.fill(answer)
        return answer

    @allure.step("Натиснути «Надіслати лист повторно»")
    def click_resend(self) -> None:
        self.resend_button.click()

    def resend(self, cooldown_s: int) -> None:
        """Повний сценарій повторного листа: дочекатися кнопки, за потреби капча, натиснути."""
        self.wait_resend_available(cooldown_s)
        if self.captcha_block.is_visible():
            self.solve_captcha()
        self.click_resend()
