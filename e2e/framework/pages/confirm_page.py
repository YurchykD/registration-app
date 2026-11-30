from __future__ import annotations

from enum import StrEnum

import allure
from playwright.sync_api import Locator, Response

from framework.pages.base_page import BasePage


class ConfirmStatus(StrEnum):
    CONFIRMED = "confirmed"
    ALREADY_CONFIRMED = "already_confirmed"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"
    INVALID = "invalid"


class ConfirmPage(BasePage):
    path = "/confirm"

    def open_link(self, link: str) -> Response | None:
        with allure.step("Перейти за посиланням з листа"):
            return self.page.goto(link)

    def open_token(self, token: str) -> Response | None:
        with allure.step(f"Перейти на /confirm/{token}"):
            return self.page.goto(f"{self.path}/{token}")

    @property
    def status_container(self) -> Locator:
        return self.page.get_by_test_id("confirm-status")

    @property
    def message(self) -> Locator:
        return self.page.get_by_test_id("confirm-message")

    @property
    def login_link(self) -> Locator:
        return self.page.get_by_test_id("link-login")

    @property
    def resend_link(self) -> Locator:
        return self.page.get_by_test_id("link-resend")
