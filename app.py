"""Демо-сайт з флоу реєстрації для навчання автотестуванню.

Вимоги: REQ-1..REQ-5 (див. README.md).
Запуск: python app.py  (Mailpit має бути запущений: docker compose up -d mailpit)
"""
import os
import random
import re
import secrets
import smtplib
import sqlite3
import time
from email.message import EmailMessage

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

# ---------------- Налаштування (можна змінювати через змінні оточення) ----------------
DB_PATH = os.getenv("DB_PATH", "app.db")
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
MAIL_FROM = os.getenv("MAIL_FROM", "no-reply@demo.local")
TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", "3600"))          # REQ-3: 1 година
RESEND_COOLDOWN_SECONDS = int(os.getenv("RESEND_COOLDOWN_SECONDS", "60"))  # REQ-5: 60 с
RESEND_MAX_PER_HOUR = int(os.getenv("RESEND_MAX_PER_HOUR", "5"))           # REQ-5: 5 / год
CAPTCHA_AFTER = int(os.getenv("CAPTCHA_AFTER", "3"))                       # REQ-5: після 3-ї
ENABLE_TEST_API = os.getenv("ENABLE_TEST_API", "0") == "1"

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-me")


# ---------------- База даних ----------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    is_confirmed INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tokens (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'   -- active | superseded | used
);
CREATE TABLE IF NOT EXISTS email_sends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    kind TEXT NOT NULL,                     -- initial | resend
    created_at REAL NOT NULL
);
"""


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.close()


# ---------------- Допоміжне ----------------
def normalize_email(value):
    return (value or "").strip().lower()


def validate_password(pw):
    return (len(pw) >= 8 and re.search(r"[A-Z]", pw) and re.search(r"[a-z]", pw)
            and re.search(r"\d", pw))


def get_user_by_email(email):
    return db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def send_confirmation_email(user, kind):
    """Створює новий токен (старі стають недійсними) і надсилає лист."""
    now = time.time()
    conn = db()
    conn.execute("UPDATE tokens SET status = 'superseded' WHERE user_id = ? AND status = 'active'",
                 (user["id"],))
    token = secrets.token_urlsafe(32)
    conn.execute("INSERT INTO tokens (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                 (token, user["id"], now, now + TOKEN_TTL_SECONDS))
    conn.execute("INSERT INTO email_sends (email, kind, created_at) VALUES (?, ?, ?)",
                 (user["email"], kind, now))
    conn.commit()

    link = url_for("confirm", token=token, _external=True)
    msg = EmailMessage()
    msg["Subject"] = "Підтвердіть ваш email"
    msg["From"] = MAIL_FROM
    msg["To"] = user["email"]
    msg.set_content(
        f"Вітаємо!\n\nЩоб підтвердити email, перейдіть за посиланням:\n{link}\n\n"
        f"Посилання дійсне {TOKEN_TTL_SECONDS // 60} хв.\n")
    msg.add_alternative(
        f'<p>Вітаємо!</p><p>Щоб підтвердити email, натисніть: '
        f'<a href="{link}" data-testid="confirm-link">Підтвердити email</a></p>'
        f'<p>Посилання дійсне {TOKEN_TTL_SECONDS // 60} хв.</p>', subtype="html")
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as smtp:
        smtp.send_message(msg)


def resend_state(email):
    """Повертає стан антиспаму для email: скільки секунд чекати, скільки повторів, чи потрібна капча."""
    now = time.time()
    conn = db()
    last = conn.execute("SELECT MAX(created_at) AS t FROM email_sends WHERE email = ?",
                        (email,)).fetchone()["t"]
    cooldown_left = 0
    if last is not None:
        cooldown_left = max(0, int(round(last + RESEND_COOLDOWN_SECONDS - now)))
    resends_last_hour = conn.execute(
        "SELECT COUNT(*) AS c FROM email_sends WHERE email = ? AND kind = 'resend' AND created_at > ?",
        (email, now - 3600)).fetchone()["c"]
    return {
        "cooldown_left": cooldown_left,
        "resends_last_hour": resends_last_hour,
        "limit_reached": resends_last_hour >= RESEND_MAX_PER_HOUR,
        "captcha_required": resends_last_hour >= CAPTCHA_AFTER,
    }


def new_captcha():
    a, b = random.randint(1, 9), random.randint(1, 9)
    session["captcha_answer"] = str(a + b)
    return f"Скільки буде {a} + {b}?"


# ---------------- Сторінки ----------------
@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    errors, form = {}, {"email": ""}
    if request.method == "POST":
        email = normalize_email(request.form.get("email"))
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form["email"] = request.form.get("email", "")

        # REQ-1: email
        if not email:
            errors["email"] = "Введіть email"
        elif not EMAIL_RE.match(email):
            errors["email"] = "Невірний формат email"
        elif get_user_by_email(email):
            errors["email"] = "Користувач з таким email вже існує"

        # REQ-2: пароль
        if not password:
            errors["password"] = "Введіть пароль"
        elif not validate_password(password):
            errors["password"] = ("Пароль має містити щонайменше 8 символів, "
                                  "велику й малу літеру та цифру")
        if not confirm_password:
            errors["confirm_password"] = "Підтвердіть пароль"
        elif password and confirm_password != password:
            errors["confirm_password"] = "Паролі не співпадають"

        if not errors:
            conn = db()
            conn.execute("INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
                         (email, generate_password_hash(password), time.time()))
            conn.commit()
            send_confirmation_email(get_user_by_email(email), "initial")
            return redirect(url_for("check_email", email=email))
    return render_template("register.html", errors=errors, form=form)


@app.route("/check-email")
def check_email():
    email = normalize_email(request.args.get("email"))
    if not email:
        return redirect(url_for("register"))
    state = resend_state(email)
    captcha_question = new_captcha() if state["captcha_required"] and not state["limit_reached"] else None
    return render_template("check_email.html", email=email, state=state,
                           captcha_question=captcha_question)


@app.route("/resend", methods=["POST"])
def resend():
    email = normalize_email(request.form.get("email"))
    if not email:
        return redirect(url_for("register"))
    user = get_user_by_email(email)
    back = redirect(url_for("check_email", email=email))

    if user and user["is_confirmed"]:
        flash("Email вже підтверджено. Можете увійти.", "info")
        return back

    state = resend_state(email)
    if state["limit_reached"]:
        flash("Ліміт повторних листів вичерпано. Спробуйте пізніше.", "error")
        return back
    if state["cooldown_left"] > 0:
        flash(f"Зачекайте {state['cooldown_left']} с перед повторним надсиланням.", "error")
        return back
    if state["captcha_required"]:
        expected = session.pop("captcha_answer", None)
        if not expected or request.form.get("captcha", "").strip() != expected:
            flash("Невірна відповідь на капчу.", "error")
            return back

    if user:
        send_confirmation_email(user, "resend")
    else:
        # Не розкриваємо, чи існує акаунт, але ліміти рахуємо так само
        conn = db()
        conn.execute("INSERT INTO email_sends (email, kind, created_at) VALUES (?, 'resend', ?)",
                     (email, time.time()))
        conn.commit()
    flash("Лист надіслано повторно. Попереднє посилання більше не дійсне.", "success")
    return back


@app.route("/confirm/<token>")
def confirm(token):
    conn = db()
    row = conn.execute(
        "SELECT t.*, u.email, u.is_confirmed FROM tokens t JOIN users u ON u.id = t.user_id "
        "WHERE t.token = ?", (token,)).fetchone()
    if row is None:
        return render_template("confirm.html", status="invalid"), 404
    if row["status"] == "used" or row["is_confirmed"]:
        return render_template("confirm.html", status="already_confirmed")
    if row["status"] == "superseded":
        return render_template("confirm.html", status="superseded", email=row["email"]), 410
    if time.time() > row["expires_at"]:
        return render_template("confirm.html", status="expired", email=row["email"]), 410

    conn.execute("UPDATE tokens SET status = 'used' WHERE token = ?", (token,))
    conn.execute("UPDATE users SET is_confirmed = 1 WHERE id = ?", (row["user_id"],))
    conn.commit()
    return render_template("confirm.html", status="confirmed")


@app.route("/login", methods=["GET", "POST"])
def login():
    error, unconfirmed_email, form = None, None, {"email": ""}
    if request.method == "POST":
        email = normalize_email(request.form.get("email"))
        password = request.form.get("password", "")
        form["email"] = request.form.get("email", "")
        user = get_user_by_email(email) if email else None
        if not email or not password:
            error = "Введіть email і пароль"
        elif not user or not check_password_hash(user["password_hash"], password):
            error = "Невірний email або пароль"
        elif not user["is_confirmed"]:  # REQ-4
            error = "Спочатку підтвердіть email. Перевірте пошту."
            unconfirmed_email = email
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("profile"))
    return render_template("login.html", error=error, form=form,
                           unconfirmed_email=unconfirmed_email)


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    user = db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone() if user_id else None
    if not user or not user["is_confirmed"]:
        session.clear()
        flash("Увійдіть, щоб переглянути кабінет.", "error")
        return redirect(url_for("login"))
    return render_template("profile.html", user=user)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- Тестове API (тільки якщо ENABLE_TEST_API=1) ----------------
@app.route("/__test__/reset", methods=["POST"])
def test_reset():
    if not ENABLE_TEST_API:
        abort(404)
    conn = db()
    conn.executescript("DELETE FROM users; DELETE FROM tokens; DELETE FROM email_sends;")
    conn.commit()
    return {"status": "ok"}


init_db()

if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=True)
