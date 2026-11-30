"""HTTP-клієнт сайту для швидкого Arrange (передумови без браузера).

Правило: UI-тест перевіряє те, що в його назві. Все інше (створити користувача,
підтвердити email) робимо через HTTP: так тести у 5-10 разів швидші і менш крихкі.
"""

from __future__ import annotations

import allure
import requests

from framework.data.models import User


class AppClient:
    def __init__(self, base_url: str, *, timeout_s: float = 10.0) -> None:
        self._base = base_url.rstrip("/")
        self._http = requests.Session()
        self._timeout = timeout_s

    def close(self) -> None:
        self._http.close()

    def health(self) -> bool:
        try:
            return self._http.get(f"{self._base}/login", timeout=3).ok
        except requests.RequestException:
            return False

    def register(self, user: User) -> requests.Response:
        with allure.step(f"API: зареєструвати {user.email}"):
            return self._register(user)

    def _register(self, user: User) -> requests.Response:
        resp = self._http.post(
            f"{self._base}/register",
            data={"email": user.email, "password": user.password, "confirm_password": user.password},
            allow_redirects=False,
            timeout=self._timeout,
        )
        location = resp.headers.get("Location", "")
        if resp.status_code != 302 or "/check-email" not in location:
            raise AssertionError(f"Registration via HTTP failed for {user.email}: HTTP {resp.status_code}")
        return resp

    @allure.step("API: відкрити посилання підтвердження")
    def open_confirm_link(self, link: str) -> requests.Response:
        return self._http.get(link, timeout=self._timeout)

    @allure.step("API: повторно надіслати лист на {email}")
    def resend(self, email: str) -> requests.Response:
        return self._http.post(f"{self._base}/resend", data={"email": email}, timeout=self._timeout)
