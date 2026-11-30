# Автотести для Demo Registration Site

E2E та API автотести на **Python + Playwright + pytest** зі звітами **Allure**.
Покривають вимоги REQ-1…REQ-5 демо-сайту реєстрації (реєстрація → лист → підтвердження → вхід, антиспам).

> Проєкт зроблено так, як його будують на реальній роботі: Page Object, фікстури, фабрики даних,
> конфіг через `.env`, лінтери, CI на GitHub Actions і звіт Allure з історією на GitHub Pages.

---

## 1. Що всередині

Тести лежать у папці `e2e/` всередині репозиторію сайту:

```
demo-registration-site/         # корінь репо: сайт (app.py, templates/, docker-compose.yml …)
├── .github/workflows/e2e.yml   # CI: лінт → тести → Allure → GitHub Pages (GitHub бачить workflow лише в корені)
├── .github/dependabot.yml      # автооновлення залежностей (і тестів, і сайту)
├── .pre-commit-config.yaml     # перевірки перед комітом (у т.ч. пошук секретів gitleaks)
└── e2e/
    ├── framework/                  # «двигун» тестів: тут немає жодного тесту
    │   ├── config.py               # усі налаштування (URL, таймаути, паролі) з .env / змінних оточення
    │   ├── pages/                  # Page Objects: одна сторінка сайту = один клас
    │   ├── clients/                # mailpit.py (забрати лист), app_api.py (швидкі передумови через HTTP)
    │   ├── data/                   # фабрики користувачів, набори даних для параметризації
    │   └── utils/                  # очікування (polling), допоміжне для Allure
    ├── tests/
    │   ├── conftest.py             # фікстури: користувачі, сторінки, клієнти, вкладення у звіт
    │   ├── ui/                     # тести через браузер
    │   └── api/                    # тести без браузера
    ├── ci/docker-compose.sut.override.yml   # короткі таймери сайту для CI
    ├── .env.example                # шаблон налаштувань (копіюється в .env)
    ├── pyproject.toml              # налаштування pytest, ruff, mypy
    ├── requirements.txt / requirements-dev.txt
    └── Makefile                    # короткі команди
```

### Головні правила цього проєкту

| Правило | Навіщо |
|---------|--------|
| Тест не містить URL, паролів, селекторів | Все це в `config.py`, `.env` і page objects: змінив в одному місці, а не в 40 тестах |
| Локатори тільки `get_by_test_id` / `get_by_role` / `get_by_label` | Не ламаються від зміни верстки |
| Ніяких `time.sleep` (крім свідомого очікування TTL) | Playwright сам чекає елементи, `expect()` сам повторює перевірку |
| Кожен тест створює свого користувача (`user_<uuid>@example.com`) | Тести незалежні, їх можна ганяти паралельно (`-n auto`) і в будь-якому порядку |
| Передумови через HTTP, перевірка через UI | Тест на логін не реєструє користувача кліками: так швидше і стабільніше |
| Один тест = одна перевірювана поведінка, назва каже, що перевіряємо | Звіт читається без коду |
| Маркери `smoke` / `regression` / `slow` | На PR іде швидкий smoke, вночі повний регрес |

---

## 2. Запуск локально

### Крок 1. Запустити сайт з короткими таймерами

Тести на прострочення посилання і антиспам потребують коротких таймерів, інакше вони чекали б годину.
У **корені репозиторію** (папка сайту):

```bash
docker compose up -d mailpit

# macOS / Linux
TOKEN_TTL_SECONDS=10 RESEND_COOLDOWN_SECONDS=3 ENABLE_TEST_API=1 PORT=5050 python app.py
```

```powershell
# Windows PowerShell
$env:TOKEN_TTL_SECONDS="10"; $env:RESEND_COOLDOWN_SECONDS="3"; $env:ENABLE_TEST_API="1"; $env:PORT="5050"; python app.py
```

Сайт: http://localhost:5050, пошта: http://localhost:8025.

> Якщо запускаєте сайт з дефолтними таймерами (1 година / 60 с), просто вкажіть ці ж значення в `.env`
> (`APP_TOKEN_TTL_SECONDS=3600`, `APP_RESEND_COOLDOWN_SECONDS=60`). Тест на прострочення тоді буде
> пропущено (skip), а антиспам-тести чекатимуть довше.

### Крок 2. Встановити тести (один раз)

У папці **e2e**:

```bash
cd e2e
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
playwright install chromium
cp .env.example .env                 # Windows: copy .env.example .env
```

### Крок 3. Запустити

```bash
pytest                               # усі тести
pytest -m smoke                      # тільки критичний шлях (~10 с)
pytest -m "regression and not slow"  # регрес без тестів на таймери
pytest -n auto                       # паралельно на всіх ядрах
pytest -m smoke --headed --slowmo 300   # подивитися браузер очима
pytest tests/ui/test_login_access.py -k unconfirmed   # один тест
pytest --browser firefox             # інший браузер (спершу: playwright install firefox)
```

Якщо сайт чи Mailpit не запущені, pytest одразу скаже про це і зупиниться, замість 30 червоних тестів.

---

## 3. Звіти

### Allure (головний звіт)

Після будь-якого прогону результати лежать у `allure-results/`. Подивитися звіт:

```bash
# Потрібна Java 11+ і Allure CLI:
#   macOS:    brew install allure
#   Windows:  scoop install allure
#   будь-де:  npm install -g allure-commandline
allure serve allure-results
```

Що є у звіті:
- дерево **Epic → Feature → Story** (Реєстрація → Форма реєстрації → REQ-2 Правила пароля);
- кроки кожного тесту («Заповнити форму…», «Чекаємо лист…»), текст отриманого листа;
- для впалих тестів: **скриншот, HTML сторінки, URL, Playwright trace** (відкривається на https://trace.playwright.dev);
- теги `REQ-n` і пріоритет, вкладка Environment (URL, браузер, таймери), категорії падінь
  (дефект продукту / таймаут / проблема середовища);
- у CI: графік трендів і виявлення flaky-тестів між прогонами (history).

### Playwright trace

Для впалого тесту в `test-results/<назва-тесту>/trace.zip`. Відкрити:

```bash
playwright show-trace test-results/<папка>/trace.zip
```

Там покроково видно DOM, мережу, консоль і скриншот на кожну дію. Найкорисніший інструмент для розбору падінь.

---

## 4. CI/CD (GitHub Actions)

Файл `.github/workflows/e2e.yml` (у корені репо) робить:

1. **lint**: `ruff` (стиль і типові баги) + `mypy` (типи).
2. **e2e**: піднімає сайт + Mailpit у Docker з короткими таймерами, ставить Playwright,
   запускає `smoke` на Pull Request або `regression` на `main` / вночі / вручну. Паралельно, з 1 повтором
   для flaky. При падінні зберігає traces, скриншоти, відео і логи сайту як artifacts.
3. **report**: генерує Allure-звіт з історією і публікує на **GitHub Pages**
   (`https://<логін>.github.io/<репозиторій>/`). Для PR звіт доступний як artifact.

### Як підключити

Сайт і тести в одному репозиторії, тож CI сам бере сайт з кореня, а тести з `e2e/`
(у workflow стоїть `defaults.run.working-directory: e2e`). Окремий checkout сайту і токени не потрібні.

- Settings → Pages → Source: **Deploy from a branch**, гілка `gh-pages` (з'явиться після першого прогону на `main`).
- (необов'язково) Secret `DEFAULT_USER_PASSWORD`: пароль для тестових користувачів.

---

## 5. Безпека і секрети

- `.env` у `.gitignore`: реальні значення ніколи не комітяться. У репозиторії лише `.env.example` без секретів.
- У CI секрети тільки через **GitHub Secrets** (автоматично маскуються `***` у логах).
- Паролі в коді мають тип `SecretStr`, а в `User` поле пароля прибране з `repr`: вони не потрапляють у логи і звіт.
- У звіт Allure (Environment) пишуться тільки несекретні значення.
- `pre-commit` з `gitleaks` і `detect-private-key` не дасть закомітити ключ чи токен:
  `pip install pre-commit && pre-commit install` (з кореня репо).
- Workflow має мінімальні права (`contents: read`), запис дозволено тільки job-у публікації звіту.
- Тестові email на домені `example.com` (зарезервований, листи нікуди реально не підуть).

---

## 6. Як додавати нові тести

1. Нова сторінка? Створіть клас у `framework/pages/` за зразком `login_page.py`
   (локатори як `@property`, дії як методи з `@allure.step`), додайте його в `framework/pages/__init__.py`
   і фікстуру в `tests/conftest.py`.
2. Нова передумова (наприклад «користувач з профілем»)? Фікстура в `conftest.py`, бажано через HTTP-клієнт.
3. Тест кладіть у файл за фічею: `tests/ui/test_<фіча>.py`. Шаблон:

```python
@allure.story("REQ-7 Що перевіряємо")
@allure.tag("REQ-7", "P1")
@pytest.mark.regression
def test_<що_відбувається>_<за_якої_умови>(login_page: LoginPage, confirmed_user: User) -> None:
    # Arrange: передумови (фікстури)
    # Act: одна дія користувача
    login_page.open().login(confirmed_user)
    # Assert: web-first перевірка
    expect(login_page.page).to_have_url(re.compile(r"/profile$"))
```

4. Перед комітом: `make lint` і `pytest -m smoke`.

Найзручніше це робити зі скілом **qa-automation** у режимі *Extend*: дайте йому тест-кейси від qa-agent,
і він допише тести в цьому ж стилі.

---

## 7. Покриття вимог

| Вимога | Тести |
|--------|-------|
| REQ-1 Реєстрація, дублікати, порожні/невалідні поля | `test_registration.py`: successful_registration, existing_email (×2), empty_form, invalid_email (×5) |
| REQ-2 Правила пароля, підтвердження, показати/сховати | `test_registration.py`: weak_password (×4), boundary_valid_password (×2), confirmation_mismatch, toggle |
| REQ-3 Лист, TTL, повторний лист, повторний клік | `test_email_confirmation.py`: link_confirms, used_link, resend_invalidates, expired_link, unknown_token |
| REQ-4 Без підтвердження немає входу | `test_login_access.py`: full_flow (E2E), unconfirmed_cannot_login, profile_requires_auth, login_logout, wrong_password |
| REQ-5 Cooldown, капча, ліміт | `test_resend_antispam.py` (UI): timer, captcha_after_N, wrong_captcha, limit_per_hour; `test_resend_api.py` (API): server_cooldown, unknown_email |

Разом: **33 тести** (з параметризацією), з них smoke: 5.
