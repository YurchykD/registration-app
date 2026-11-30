"""Базовий Page Object. Правила:
- page object знає локатори і дії, але НЕ робить перевірок бізнес-логіки (assert живе в тестах);
- локатори: get_by_test_id / get_by_role / get_by_label, ніяких XPath і CSS-ланцюжків;
- ніяких time.sleep / wait_for_timeout: тільки auto-wait Playwright і expect().
"""

from __future__ import annotations

from typing import ClassVar, Self

import allure
from playwright.sync_api import Locator, Page


class BasePage:
    path: ClassVar[str] = "/"

    def __init__(self, page: Page) -> None:
        self.page = page

    def open(self) -> Self:
        with allure.step(f"Відкрити {type(self).__name__} ({self.path})"):
            self.page.goto(self.path)
        return self

    # Спільні елементи layout (base.html)
    @property
    def flash_success(self) -> Locator:
        return self.page.get_by_test_id("flash-success")

    @property
    def flash_error(self) -> Locator:
        return self.page.get_by_test_id("flash-error")

    @property
    def flash_info(self) -> Locator:
        return self.page.get_by_test_id("flash-info")
