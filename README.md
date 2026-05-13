# TOTP Authentication POC (Flask UI)

Production-style **session-based** web app demonstrating **Google Authenticator–compatible TOTP** with **bcrypt** password hashing and **Fernet-encrypted** TOTP secrets at rest. The **UI and HTTP layer use Flask** (blueprints, Jinja2, signed cookie sessions); business logic stays in services, SQLAlchemy, and security utilities.

## Prerequisites

- **Python 3.12+** (tested on 3.12 and 3.13)
- A TOTP app on your phone (Google Authenticator, Authy, etc.)

## Quick start

From the project root (`TOTP verification POC`):

```bash
python3.12 -m venv .venv   # or: python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# equivalent: pip install -r app/requirements.txt
```

1. Copy environment template and set secrets:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env`:

   - `SECRET_KEY` — long random string used to sign session cookies (Flask).
   - `FERNET_KEY` — Fernet key for encrypting TOTP secrets in the database. Generate with:

     ```bash
     python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
     ```

   - `DATABASE_URL` — default `sqlite:///./totp_auth.db` creates `totp_auth.db` in the **current working directory** when you start the app.
   - `APP_NAME` — issuer name shown in authenticator apps.

3. Run the server **from the project root** (so SQLite path and imports resolve as expected):

   ```bash
   flask --app app.main:app run --debug --port 8000
   ```

   Or with the development reloader:

   ```bash
   flask --app app.main:app run --debug --reload --port 8000
   ```

4. Open **http://127.0.0.1:8000** — you will be redirected to `/login`.

## HTTP routes

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/register` | Registration form |
| POST | `/register` | Create account |
| GET | `/login` | Login form |
| POST | `/login` | Validate password; if 2FA on, go to OTP step |
| GET | `/verify-login-otp` | Login OTP form |
| POST | `/verify-login-otp` | Complete login with TOTP |
| GET | `/dashboard` | Protected dashboard |
| GET | `/enable-2fa` | QR + enrollment (requires login) |
| POST | `/verify-2fa` | Confirm OTP and save encrypted secret |
| GET | `/logout` | Clear session |

## Project layout

```
TOTP verification POC/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── app/
    ├── __init__.py
    ├── main.py
    ├── config.py
    ├── database.py
    ├── decorators.py
    ├── models/
    │   ├── __init__.py
    │   └── user.py
    ├── routers/
    │   ├── __init__.py
    │   ├── auth.py
    │   └── two_factor.py
    ├── schemas/
    │   ├── __init__.py
    │   └── forms.py
    ├── services/
    │   ├── __init__.py
    │   ├── user_service.py
    │   └── two_factor_service.py
    ├── security/
    │   ├── __init__.py
    │   ├── password.py
    │   ├── encryption.py
    │   └── csrf.py
    ├── utils/
    │   ├── __init__.py
    │   ├── auth.py
    │   ├── totp.py
    │   └── qr.py
    ├── templates/
    │   ├── base.html
    │   ├── register.html
    │   ├── login.html
    │   ├── dashboard.html
    │   ├── enable_2fa.html
    │   └── verify_login_otp.html
    └── static/
        └── .gitkeep
```

> Note: Dependencies are listed in **`requirements.txt`** at the project root. The file **`app/requirements.txt`** only includes `-r ../requirements.txt` so the layout matches a nested `app/` package while keeping a single dependency list.

## Flow summary

1. **Register** — create `User` with bcrypt-hashed password.
2. **Login** — verify password; if `is_2fa_enabled`, store `pending_2fa_user_id` in session and show OTP page; else set `user_id` in session.
3. **Enable 2FA** — generate `pyotp.random_base32()` secret, keep plaintext in session until first successful OTP; show **QR** (PNG as base64 data URL); on success, **encrypt** secret with Fernet and set `is_2fa_enabled`.
4. **Verify login OTP** — decrypt secret, `pyotp.TOTP(secret).verify(...)`.

## Security notes (POC vs production)

- Passwords: **bcrypt** via passlib.
- TOTP secrets: **Fernet** (symmetric) with key from `FERNET_KEY`; ciphertext stored in `users.totp_secret`.
- Forms: **CSRF** token in session compared to hidden field on POST.
- Sessions: **signed cookies** via Flask (`SECRET_KEY`), `HttpOnly` and `SameSite=Lax` configured in `create_app`.

This is still a **POC**: use HTTPS, `SESSION_COOKIE_SECURE=True` behind TLS, rate limiting, audit logging, and key rotation before any real deployment.

## Production improvement ideas

- Move to PostgreSQL and connection pooling; use Alembic migrations.
- Add rate limiting on login and OTP endpoints; backoff on failures.
- Hardware security module (HSM) or cloud KMS for Fernet key material.
- Optional WebAuthn / FIDO2 as a second factor.
- Centralized logging, metrics, and health checks behind a reverse proxy (nginx, Caddy).
- Rotate `FERNET_KEY` with dual-read re-encryption strategy for stored secrets.
