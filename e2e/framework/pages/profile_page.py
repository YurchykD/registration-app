from __future__ import annotations

import allure
from playwright.sync_api import Locator

from framework.pages.base_page import BasePage


class ProfilePage(BasePage):
    path = "/profile"

    @property
    def welcome(self) -> Locator:
        return self.page.get_by_test_id("profile-welcome")

    @property
    def email(self) -> Locator:
        return self.page.get_by_test_id("profile-email")

    @property
    def logout_button(self) -> Locator:
        return self.page.get_by_test_id("logout-button")

    @allure.step("Вийти з кабінету")
    def logout(self) -> None:
        self.logout_button.click()
