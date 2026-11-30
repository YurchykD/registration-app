# Demo Registration Site

Маленький навчальний сайт, де є **тільки флоу реєстрації**: реєстрація → лист із підтвердженням → підтвердження email → вхід у кабінет.
Зроблений для того, щоб тренуватися писати автотести (Playwright + Python) на реальні вимоги.

Стек: **Python + Flask + SQLite + звичайний HTML**. Листи ловить **Mailpit** (фейковий поштовий сервер), тому справжня пошта не потрібна.

---

## Вимоги, які реалізовано

| ID | Вимога |
|----|--------|
| REQ-1 | Реєстрація через email + пароль. Існуючий email → помилка. Порожні / невалідні поля → помилки біля полів. |
| REQ-2 | Пароль: від 8 символів, велика й мала літера, цифра. Поле «Підтвердження пароля» має збігатися. Кнопка «Показати / Сховати» пароль. |
| REQ-3 | Після реєстрації надходить лист із посиланням, дійсним 1 годину. Можна надіслати повторно; новий лист робить старе посилання недійсним. Повторний перехід за використаним посиланням → «Email вже підтверджено». |
| REQ-4 | Без підтвердження email увійти в кабінет не можна. |
| REQ-5 | Захист від спаму повторними листами: пауза 60 с між листами (з таймером), максимум 5 повторних листів на годину на один email, після 3-го повторного листа потрібна капча (простий приклад «Скільки буде 3 + 4?»). |

---

## Запуск

### Варіант A. Усе в Docker (найпростіше)

Потрібен [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
docker compose up --build
```

- Сайт: http://localhost:5000
- Пошта (Mailpit): http://localhost:8025

Зупинити: `Ctrl+C`, потім `docker compose down`.

### Варіант B. Python локально + Mailpit у Docker

```bash
# 1. Запустити тільки Mailpit
docker compose up -d mailpit

# 2. Створити віртуальне оточення і поставити залежності
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

# 3. Запустити сайт
python app.py
```

Сайт буде на http://localhost:5000. База `app.db` створиться сама. Щоб почати з чистого аркуша, просто видаліть `app.db`.

---

## Як пройти флоу руками

1. Відкрийте http://localhost:5000/register і зареєструйтеся (наприклад, `test@example.com` / `Passw0rd`).
2. Відкрийте http://localhost:8025, там буде лист «Підтвердіть ваш email».
3. Натисніть посилання в листі → «Email підтверджено».
4. Увійдіть на http://localhost:5000/login → потрапите в кабінет.

---

## Сторінки

| URL | Що робить |
|-----|-----------|
| `/register` | Форма реєстрації |
| `/check-email?email=...` | «Перевірте пошту» + кнопка повторного листа, таймер, капча |
| `/confirm/<token>` | Підтвердження email (стани: `confirmed`, `already_confirmed`, `expired`, `superseded`, `invalid`) |
| `/login` | Вхід |
| `/profile` | Кабінет (тільки для підтверджених) |

---

## Для автотестів

### Чи важко тестувати, якщо потрібна пошта?

Ні, якщо пошта фейкова. Mailpit приймає всі листи і має **REST API**, тож тест може сам забрати лист і витягнути з нього посилання:

| Запит | Що повертає |
|-------|-------------|
| `GET http://localhost:8025/api/v1/messages` | Список листів |
| `GET http://localhost:8025/api/v1/search?query=to:test@example.com` | Листи на конкретну адресу |
| `GET http://localhost:8025/api/v1/message/<ID>` | Один лист (поля `Text`, `HTML`) |
| `DELETE http://localhost:8025/api/v1/messages` | Очистити всю пошту |

Порада: у кожному тесті використовуйте унікальний email, наприклад `user_<uuid>@example.com`, тоді тести не заважатимуть один одному.

Посилання в листі має вигляд `http://localhost:5000/confirm/<token>`, а в HTML-версії листа воно має `data-testid="confirm-link"`.

### Налаштування через змінні оточення

Щоб не чекати годину на прострочення посилання чи 60 секунд на таймер, ці значення можна зменшити для тестового запуску:

| Змінна | За замовчуванням | Опис |
|--------|------------------|------|
| `TOKEN_TTL_SECONDS` | `3600` | Скільки живе посилання (REQ-3) |
| `RESEND_COOLDOWN_SECONDS` | `60` | Пауза між листами (REQ-5) |
| `RESEND_MAX_PER_HOUR` | `5` | Ліміт повторних листів на годину (REQ-5) |
| `CAPTCHA_AFTER` | `3` | Після скількох повторних листів просити капчу (REQ-5) |
| `ENABLE_TEST_API` | `0` | `1` вмикає `POST /__test__/reset` (очищає базу) |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Куди слати листи |
| `DB_PATH` | `app.db` | Файл бази |

Приклад (macOS/Linux):

```bash
TOKEN_TTL_SECONDS=5 RESEND_COOLDOWN_SECONDS=2 ENABLE_TEST_API=1 python app.py
```

Windows PowerShell:

```powershell
$env:TOKEN_TTL_SECONDS="5"; $env:RESEND_COOLDOWN_SECONDS="2"; $env:ENABLE_TEST_API="1"; python app.py
```

### Селектори

Усі важливі елементи мають `data-testid`, а поля мають `<label>`, тож можна писати і `page.get_by_test_id("email-input")`, і `page.get_by_label("Email")`.

| Сторінка | data-testid |
|----------|-------------|
| Реєстрація | `email-input`, `password-input`, `confirm-password-input`, `toggle-password`, `toggle-confirm-password`, `register-submit`, `email-error`, `password-error`, `confirm-password-error` |
| Перевірте пошту | `check-email-message`, `check-email-address`, `resend-button`, `resend-timer`, `resend-seconds`, `captcha-block`, `captcha-question`, `captcha-input`, `resend-limit`, `flash-success`, `flash-error`, `flash-info` |
| Підтвердження | `confirm-status` (атрибут `data-status`), `confirm-message`, `link-login`, `link-resend` |
| Вхід | `email-input`, `password-input`, `login-submit`, `login-error`, `link-resend` |
| Кабінет | `profile-welcome`, `profile-email`, `logout-button` |

---

## Як залити на GitHub

1. Створіть новий **порожній** репозиторій на https://github.com/new (без README, без .gitignore), наприклад `demo-registration-site`.
2. У папці проєкту виконайте:

```bash
git init
git add .
git commit -m "Initial commit: demo registration site"
git branch -M main
git remote add origin https://github.com/<ваш-логін>/demo-registration-site.git
git push -u origin main
```

Файл `.gitignore` уже не пускає в репозиторій базу `app.db` і віртуальне оточення.

---

## Структура

```
demo-registration-site/
├── app.py               # увесь бекенд (маршрути, валідація, листи, антиспам)
├── templates/           # HTML-сторінки
├── static/style.css     # стилі
├── requirements.txt
├── Dockerfile
├── docker-compose.yml   # сайт + Mailpit
└── README.md
```
