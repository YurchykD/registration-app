from __future__ import annotations

import allure
from playwright.sync_api import Locator

from framework.data.models import User
from framework.pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    @property
    def email_input(self) -> Locator:
        return self.page.get_by_test_id("email-input")

    @property
    def password_input(self) -> Locator:
        return self.page.get_by_test_id("password-input")

    @property
    def submit_button(self) -> Locator:
        return self.page.get_by_test_id("login-submit")

    @property
    def error(self) -> Locator:
        return self.page.get_by_test_id("login-error")

    @property
    def resend_link(self) -> Locator:
        return self.page.get_by_test_id("link-resend")

    @allure.step("Увійти як {email}")
    def login_with(self, email: str, password: str) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()

    def login(self, user: User) -> None:
        self.login_with(user.email, user.password)
