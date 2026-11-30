from __future__ import annotations

from typing import Self

import allure
from playwright.sync_api import Locator

from framework.data.models import User
from framework.pages.base_page import BasePage


class RegisterPage(BasePage):
    path = "/register"

    # ---------------------------------------------------------------- locators
    @property
    def email_input(self) -> Locator:
        return self.page.get_by_test_id("email-input")

    @property
    def password_input(self) -> Locator:
        return self.page.get_by_test_id("password-input")

    @property
    def confirm_password_input(self) -> Locator:
        return self.page.get_by_test_id("confirm-password-input")

    @property
    def toggle_password(self) -> Locator:
        return self.page.get_by_test_id("toggle-password")

    @property
    def submit_button(self) -> Locator:
        return self.page.get_by_test_id("register-submit")

    @property
    def email_error(self) -> Locator:
        return self.page.get_by_test_id("email-error")

    @property
    def password_error(self) -> Locator:
        return self.page.get_by_test_id("password-error")

    @property
    def confirm_password_error(self) -> Locator:
        return self.page.get_by_test_id("confirm-password-error")

    # ---------------------------------------------------------------- actions
    @allure.step("Заповнити форму реєстрації: email={email}")
    def fill_form(self, email: str, password: str, confirm_password: str) -> Self:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.confirm_password_input.fill(confirm_password)
        return self

    @allure.step("Натиснути «Зареєструватися»")
    def submit(self) -> None:
        self.submit_button.click()

    def register(self, user: User) -> None:
        self.fill_form(user.email, user.password, user.confirm_password).submit()

    @allure.step("Перемкнути видимість пароля")
    def click_toggle_password(self) -> None:
        self.toggle_password.click()
