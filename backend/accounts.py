import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone

import db
import gmail_tool
import privacy

ROLE_CUSTOMER, ROLE_STAFF = "customer", "emp"
MIN_PASSWORD, MAX_PASSWORD = 8, 64
CODE_MINUTES, MAX_TRIES = 10, 5
LOGIN_LIMIT, LOGIN_WINDOW_SECONDS, LOCK_MINUTES = 5, 60, 15
RESET_MINUTES, RESET_LIMIT = 30, 3
EMAIL_EXISTS = "Email existed in the system. Please Log in."
EMAIL_FORMAT = re.compile(r"(?!\.)(?!.*\.\.)[A-Za-z0-9._%+-]{1,64}(?<!\.)@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}")

# Test accounts created by: python backend/manage.py seed
SEED_USERS = (
    {"email": "customer@example.test", "first_name": "Mei", "password": "Customer-Test-2026", "role": ROLE_CUSTOMER},
    {"email": "staff@example.test", "first_name": "Nadia", "password": "Staff-Test-2026", "role": ROLE_STAFF},
)


class AccountError(Exception):
    """Safe to show to the person signing in."""


class EmailExists(AccountError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def normal_email(email: str) -> str:
    email = (email or "").strip().lower()
    if len(email) > 254 or not EMAIL_FORMAT.fullmatch(email):
        raise AccountError("Enter a valid e-mail address, for example name@example.com.")
    return email


def check_password(password: str) -> None:
    if len(password or "") < MIN_PASSWORD:
        raise AccountError(f"Use a password of at least {MIN_PASSWORD} characters.")
    if len(password) > MAX_PASSWORD:
        raise AccountError(f"Use a password of at most {MAX_PASSWORD} characters.")


def _user(conn, email: str) -> dict | None:
    return conn.execute("SELECT * FROM users WHERE email_hash = %s", (privacy.fingerprint(email),)).fetchone()


def _public(row: dict, email: str) -> dict:
    return {"email": email, "first_name": row["first_name"], "role": row["role"]}


def exists(email: str) -> bool:
    with db.connect() as conn:
        return _user(conn, normal_email(email)) is not None


def _insert(conn, email: str, first_name: str, salt: bytes, password_hash: str, role: str, consent: bool) -> None:
    version = privacy.save_notice(conn) if consent else None
    conn.execute(
        """INSERT INTO users (email_hash, email_enc, first_name, salt, password_hash, role, notice_version, consent_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (privacy.fingerprint(email), privacy.encrypt(email), first_name.strip()[:40], salt.hex(), password_hash,
         role, version, _now() if consent else None))


# ---- sign-up: details first, database check, then a code to the inbox

def send_code(email: str) -> dict:
    code = f"{secrets.randbelow(10**6):06d}"
    pending = {"email": email, "code_hash": hashlib.sha256(code.encode()).hexdigest(),
               "expires": time.time() + CODE_MINUTES * 60, "tries": 0, "shown_code": None}
    try:
        gmail_tool.send_email(email, "Your Riverside Gadgets sign-up code",
                              f"Your code is {code}. It expires in {CODE_MINUTES} minutes.\n"
                              "If you did not ask for it, ignore this e-mail.")
    except gmail_tool.MailError as err:
        if os.environ.get("DEMO_SHOW_CODES") != "1":
            raise AccountError(f"Could not send the code: {err}") from None
        pending["shown_code"] = code
    return pending


def check_code(pending: dict, code: str) -> bool:
    if time.time() > pending["expires"]:
        raise AccountError("The code has expired. Ask for a new one.")
    if pending["tries"] >= MAX_TRIES:
        raise AccountError("Too many wrong codes. Ask for a new one.")
    pending["tries"] += 1
    return hmac.compare_digest(hashlib.sha256((code or "").strip().encode()).hexdigest(), pending["code_hash"])


def start_signup(email: str, first_name: str, password: str, consent: bool) -> dict:
    email = normal_email(email)
    if not (first_name or "").strip():
        raise AccountError("Enter your first name.")
    check_password(password)
    if not consent:
        raise AccountError("Please agree to the privacy notice to create an account.")
    if exists(email):
        raise EmailExists(EMAIL_EXISTS)
    pending = send_code(email)
    salt = os.urandom(16)
    pending.update(first_name=first_name.strip()[:40], salt=salt.hex(), password_hash=_hash(password, salt))
    return pending


def finish_signup(pending: dict, code: str) -> dict:
    if not check_code(pending, code):
        raise AccountError("Wrong code.")
    with db.connect() as conn:
        if _user(conn, pending["email"]):
            raise EmailExists(EMAIL_EXISTS)
        _insert(conn, pending["email"], pending["first_name"], bytes.fromhex(pending["salt"]),
                pending["password_hash"], ROLE_CUSTOMER, consent=True)
    return {"email": pending["email"], "first_name": pending["first_name"], "role": ROLE_CUSTOMER}


# ---- log in, with a lock after too many wrong passwords

def log_in(email: str, password: str) -> dict:
    try:
        email = normal_email(email)
    except AccountError:
        raise AccountError("Wrong e-mail or password.") from None
    key = privacy.fingerprint(email)
    with db.connect() as conn:
        lock = conn.execute("SELECT locked_until FROM locks WHERE email_hash = %s", (key,)).fetchone()
        if lock and lock["locked_until"] > _now():
            minutes = max(1, int((lock["locked_until"] - _now()).total_seconds() // 60) + 1)
            raise AccountError(f"Too many wrong attempts. Try again in {minutes} minute(s).")
        row = _user(conn, email)
        if row is None:
            _hash(password or "", b"0" * 16)  # same work either way, so timing does not reveal who has an account
            ok = False
        else:
            ok = hmac.compare_digest(_hash(password or "", bytes.fromhex(row["salt"])), row["password_hash"])
        if ok:
            conn.execute("DELETE FROM sign_in_events WHERE email_hash = %s AND kind = 'fail'", (key,))
            conn.execute("DELETE FROM locks WHERE email_hash = %s", (key,))
            return _public(row, email)
        conn.execute("INSERT INTO sign_in_events (email_hash, kind) VALUES (%s, 'fail')", (key,))
        recent = conn.execute("""SELECT count(*) AS n FROM sign_in_events WHERE email_hash = %s AND kind = 'fail'
                                 AND created_at > now() - make_interval(secs => %s)""",
                              (key, LOGIN_WINDOW_SECONDS)).fetchone()["n"]
        if recent >= LOGIN_LIMIT:
            conn.execute("""INSERT INTO locks (email_hash, locked_until) VALUES (%s, %s)
                            ON CONFLICT (email_hash) DO UPDATE SET locked_until = EXCLUDED.locked_until""",
                         (key, _now() + timedelta(minutes=LOCK_MINUTES)))
    if recent >= LOGIN_LIMIT:
        raise AccountError(f"Too many wrong attempts. Try again in {LOCK_MINUTES} minutes.")
    raise AccountError("Wrong e-mail or password.")


# ---- forgot password: a one-time link that expires

def request_reset(email: str, app_url: str) -> str | None:
    """Same answer whether or not the account exists. Returns the link only in demo mode."""
    email = normal_email(email)
    key = privacy.fingerprint(email)
    with db.connect() as conn:
        used = conn.execute("""SELECT count(*) AS n FROM sign_in_events WHERE email_hash = %s AND kind = 'reset'
                               AND created_at > now() - interval '24 hours'""", (key,)).fetchone()["n"]
        if used >= RESET_LIMIT:
            raise AccountError(f"You can ask for a reset link {RESET_LIMIT} times in 24 hours. Try again tomorrow.")
        conn.execute("INSERT INTO sign_in_events (email_hash, kind) VALUES (%s, 'reset')", (key,))
        if not _user(conn, email):
            return None
        token = secrets.token_urlsafe(32)
        conn.execute("UPDATE users SET reset_hash = %s, reset_expires = %s WHERE email_hash = %s",
                      (hashlib.sha256(token.encode()).hexdigest(), _now() + timedelta(minutes=RESET_MINUTES), key))
    link = f"{app_url.rstrip('/')}/?reset={token}"
    try:
        gmail_tool.send_email(email, "Reset your Riverside Gadgets password",
                              f"Open this link to choose a new password:\n{link}\n\n"
                              f"The link works once and expires in {RESET_MINUTES} minutes.\n"
                              "If you did not ask for it, ignore this e-mail.")
    except gmail_tool.MailError as err:
        if os.environ.get("DEMO_SHOW_CODES") != "1":
            raise AccountError(f"Could not send the reset link: {err}") from None
        return link
    return None


def _reset_row(conn, token: str) -> dict | None:
    wanted = hashlib.sha256((token or "").encode()).hexdigest()
    return conn.execute("SELECT * FROM users WHERE reset_hash = %s AND reset_expires > now()", (wanted,)).fetchone()


def reset_link_valid(token: str) -> bool:
    with db.connect() as conn:
        return _reset_row(conn, token) is not None


def reset_password(token: str, new_password: str) -> str:
    check_password(new_password)
    salt = os.urandom(16)
    with db.connect() as conn:
        row = _reset_row(conn, token)
        if row is None:
            raise AccountError("This reset link is not valid or has expired. Ask for a new one.")
        conn.execute("""UPDATE users SET salt = %s, password_hash = %s, reset_hash = NULL, reset_expires = NULL
                        WHERE id = %s""", (salt.hex(), _hash(new_password, salt), row["id"]))
        conn.execute("DELETE FROM locks WHERE email_hash = %s", (row["email_hash"],))
    email = privacy.decrypt(row["email_enc"])
    try:
        gmail_tool.send_email(email, "Your Riverside Gadgets password was changed",
                              "Your password was just changed. If this was not you, contact us at once.")
    except gmail_tool.MailError:
        pass
    return email


# ---- delete, staff and seed accounts

def delete(email: str, password: str) -> None:
    log_in(email, password)  # the password must be typed again; wrong tries count towards the lock
    key = privacy.fingerprint(normal_email(email))
    with db.connect() as conn:
        conn.execute("DELETE FROM users WHERE email_hash = %s", (key,))
        conn.execute("UPDATE cases SET customer_enc = NULL, first_name = NULL WHERE customer_hash = %s", (key,))


def create_staff(email: str, first_name: str, password: str) -> dict:
    email = normal_email(email)
    if not (first_name or "").strip():
        raise AccountError("Enter a first name.")
    check_password(password)
    salt = os.urandom(16)
    with db.connect() as conn:
        if _user(conn, email):
            raise AccountError("An account with this e-mail already exists.")
        _insert(conn, email, first_name, salt, _hash(password, salt), ROLE_STAFF, consent=False)
    return {"email": email, "first_name": first_name.strip(), "role": ROLE_STAFF}


def seed_users() -> list[str]:
    """Creates the test accounts if they are missing. Running it twice does no harm."""
    done = []
    with db.connect() as conn:
        for user in SEED_USERS:
            if _user(conn, user["email"]):
                done.append(f"{user['email']}: already there")
                continue
            salt = os.urandom(16)
            _insert(conn, user["email"], user["first_name"], salt, _hash(user["password"], salt), user["role"],
                    consent=user["role"] == ROLE_CUSTOMER)
            done.append(f"{user['email']}: created ({user['role']})")
    return done
