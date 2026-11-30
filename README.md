# Demo Registration Site

A small training website that contains **only a registration flow**: sign up → confirmation email → confirm email → log in to the profile page.
It is built for practicing automated tests (Playwright + Python) against real requirements.

Stack: **Python + Flask + SQLite + plain HTML**. Emails are caught by **Mailpit** (a fake mail server), so no real mailbox is needed.

---

## Implemented requirements

| ID | Requirement |
|----|-------------|
| REQ-1 | Sign up with email + password. An already registered email shows an error. Empty / invalid fields show errors next to the fields. |
| REQ-2 | Password: at least 8 characters, one uppercase letter, one lowercase letter, one digit. The "Confirm password" field must match. A "Show / Hide" password toggle. |
| REQ-3 | After sign-up the user receives an email with a link valid for 1 hour. The email can be resent; a new email invalidates the old link. Opening an already used link shows "Email already confirmed". |
| REQ-4 | The user cannot log in to the profile page until the email is confirmed. |
| REQ-5 | Resend anti-spam protection: 60 s cooldown between emails (with a timer), at most 5 resends per hour per email, a CAPTCHA after the 3rd resend (a simple mock like "What is 3 + 4?"). |

> Note: the UI texts and error messages on the site are in Ukrainian.

---

## Running the app

### Option A. Everything in Docker (easiest)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
docker compose up --build
```

- Site: http://localhost:5000
- Mail (Mailpit): http://localhost:8025

Stop: `Ctrl+C`, then `docker compose down`.

> **macOS tip: port 5000 is busy.** On macOS, port 5000 is often taken by AirPlay Receiver.
> Either disable it (System Settings → General → AirDrop & Handoff → AirPlay Receiver),
> or run the site on another port, e.g. 5050. In `docker-compose.yml` change the `app` ports to:
>
> ```yaml
>     ports:
>       - "5050:5000"
> ```
>
> The site will then be at http://localhost:5050. For a local run (Option B) use `PORT=5050 python app.py`.

### Option B. Python locally + Mailpit in Docker

```bash
# 1. Start only Mailpit
docker compose up -d mailpit

# 2. Create a virtual environment and install dependencies
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

# 3. Start the site
python app.py            # or: PORT=5050 python app.py
```

The site will be at http://localhost:5000 (or the port you set). The `app.db` database is created automatically. To start from scratch, just delete `app.db`.

---

## Walking through the flow manually

1. Open http://localhost:5000/register and sign up (e.g. `test@example.com` / `Passw0rd`).
2. Open http://localhost:8025, you will see the "Підтвердіть ваш email" (Confirm your email) message.
3. Click the link in the email → "Email confirmed".
4. Log in at http://localhost:5000/login → you land on the profile page.

---

## Pages

| URL | What it does |
|-----|--------------|
| `/register` | Sign-up form |
| `/check-email?email=...` | "Check your inbox" page + resend button, timer, CAPTCHA |
| `/confirm/<token>` | Email confirmation (states: `confirmed`, `already_confirmed`, `expired`, `superseded`, `invalid`) |
| `/login` | Log in |
| `/profile` | Profile page (confirmed users only) |

---

## For automated tests

### Is it hard to test when email is involved?

No, as long as the mail server is fake. Mailpit accepts every email and has a **REST API**, so a test can fetch the email itself and extract the link from it:

| Request | Returns |
|---------|---------|
| `GET http://localhost:8025/api/v1/messages` | List of messages |
| `GET http://localhost:8025/api/v1/search?query=to:test@example.com` | Messages sent to a specific address |
| `GET http://localhost:8025/api/v1/message/<ID>` | A single message (fields `Text`, `HTML`) |
| `DELETE http://localhost:8025/api/v1/messages` | Delete all messages |

Tip: use a unique email in every test, e.g. `user_<uuid>@example.com`, so tests don't interfere with each other.

The link in the email looks like `http://localhost:5000/confirm/<token>`, and in the HTML version of the email it has `data-testid="confirm-link"`.

### Configuration via environment variables

To avoid waiting an hour for a link to expire or 60 seconds for the timer, these values can be reduced for a test run:

| Variable | Default | Description |
|----------|---------|-------------|
| `TOKEN_TTL_SECONDS` | `3600` | Link lifetime (REQ-3) |
| `RESEND_COOLDOWN_SECONDS` | `60` | Cooldown between emails (REQ-5) |
| `RESEND_MAX_PER_HOUR` | `5` | Max resends per hour (REQ-5) |
| `CAPTCHA_AFTER` | `3` | Number of resends after which a CAPTCHA is required (REQ-5) |
| `ENABLE_TEST_API` | `0` | `1` enables `POST /__test__/reset` (clears the database) |
| `SMTP_HOST` / `SMTP_PORT` | `localhost` / `1025` | Where emails are sent |
| `DB_PATH` | `app.db` | Database file |
| `PORT` | `5000` | Port of the site (local run) |

Example (macOS/Linux):

```bash
TOKEN_TTL_SECONDS=5 RESEND_COOLDOWN_SECONDS=2 ENABLE_TEST_API=1 python app.py
```

Windows PowerShell:

```powershell
$env:TOKEN_TTL_SECONDS="5"; $env:RESEND_COOLDOWN_SECONDS="2"; $env:ENABLE_TEST_API="1"; python app.py
```

With Docker, add these variables under `environment:` of the `app` service in `docker-compose.yml`.

### Selectors

All important elements have a `data-testid`, and inputs have a `<label>`, so you can use either `page.get_by_test_id("email-input")` or `page.get_by_label("Email")`.

| Page | data-testid |
|------|-------------|
| Sign up | `email-input`, `password-input`, `confirm-password-input`, `toggle-password`, `toggle-confirm-password`, `register-submit`, `email-error`, `password-error`, `confirm-password-error` |
| Check your inbox | `check-email-message`, `check-email-address`, `resend-button`, `resend-timer`, `resend-seconds`, `captcha-block`, `captcha-question`, `captcha-input`, `resend-limit`, `flash-success`, `flash-error`, `flash-info` |
| Confirmation | `confirm-status` (attribute `data-status`), `confirm-message`, `link-login`, `link-resend` |
| Log in | `email-input`, `password-input`, `login-submit`, `login-error`, `link-resend` |
| Profile | `profile-welcome`, `profile-email`, `logout-button` |

---

## Automated tests (`e2e/`)

The `e2e/` folder contains E2E and API tests (Python + Playwright + pytest + Allure) covering REQ-1…REQ-5.
Quick start:

```bash
docker compose up -d mailpit
TOKEN_TTL_SECONDS=10 RESEND_COOLDOWN_SECONDS=3 ENABLE_TEST_API=1 PORT=5050 python app.py

# in another terminal
cd e2e
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && playwright install chromium
cp .env.example .env
pytest -m smoke
```

Full instructions (reports, CI, adding tests) are in [`e2e/README.md`](e2e/README.md).
CI runs from [`.github/workflows/e2e.yml`](.github/workflows/e2e.yml): smoke on every pull request,
full regression on `main`, nightly and on demand.

---

## Pushing to GitHub

1. Create a new **empty** repository at https://github.com/new (no README, no .gitignore).
2. In the project folder run:

```bash
git init
git add .
git commit -m "Initial commit: demo registration site"
git branch -M main
git remote add origin https://github.com/<your-username>/<repo-name>.git
git push -u origin main
```

The `.gitignore` file already keeps the `app.db` database and the virtual environment out of the repository.

---

## Project structure

```
demo-registration-site/
├── app.py               # the whole backend (routes, validation, emails, anti-spam)
├── templates/           # HTML pages
├── static/style.css     # styles
├── requirements.txt
├── Dockerfile
├── docker-compose.yml   # site + Mailpit
├── README.md
├── e2e/                 # automated tests (own README, requirements, pyproject)
├── .github/workflows/   # CI for the tests
└── .pre-commit-config.yaml
```
