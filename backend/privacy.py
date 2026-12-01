import base64
import hashlib
import hmac
import os

from cryptography.fernet import Fernet, InvalidToken

import db

NEEDED = ("COMPANY_NAME", "PRIVACY_CONTACT_ROLE", "PRIVACY_CONTACT_PHONE", "PRIVACY_CONTACT_EMAIL", "AI_RECIPIENT")


def days(name: str, default: int) -> int:
    return int(os.environ.get(name) or default)


def problems() -> list[str]:
    missing = [name for name in NEEDED if not os.environ.get(name, "").strip()]
    if len(os.environ.get("PRIVACY_KEY", "")) < 32:
        missing.append("PRIVACY_KEY (run: python backend/manage.py new-key)")
    return missing


def _key() -> bytes:
    key = os.environ.get("PRIVACY_KEY", "")
    if len(key) < 32:
        raise RuntimeError("PRIVACY_KEY is not set. Run: python backend/manage.py new-key")
    return key.encode()


def fingerprint(value: str) -> str:
    # keyed one-way hash, so the address is never stored in clear
    return hmac.new(_key(), value.strip().lower().encode(), hashlib.sha256).hexdigest()


def _fernet() -> Fernet:
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"encrypt:" + _key()).digest()))


def encrypt(text: str | None) -> str | None:
    return None if text is None else _fernet().encrypt(text.encode()).decode()


def decrypt(token: str | None) -> str:
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        return "(cannot be read: PRIVACY_KEY changed)"


def _values() -> dict:
    if missing := problems():
        raise RuntimeError("Missing settings: " + ", ".join(missing))
    return {"company": os.environ["COMPANY_NAME"], "ai_recipient": os.environ["AI_RECIPIENT"],
            "contact_role": os.environ["PRIVACY_CONTACT_ROLE"], "contact_phone": os.environ["PRIVACY_CONTACT_PHONE"],
            "contact_email": os.environ["PRIVACY_CONTACT_EMAIL"], "log_days": days("LOG_DAYS", 90),
            "case_days": days("CASE_DAYS", 365)}


def notice(language: str = "en") -> str:
    text = (db.BACKEND / "privacy_notice.md").read_text(encoding="utf-8")
    english, malay = text.split("## Bahasa Malaysia")
    part = english.replace("## English", "") if language == "en" else malay
    return part.strip().format_map(_values())


def notice_version() -> str:
    body = notice("en") + notice("ms")
    return hashlib.sha256(body.encode()).hexdigest()[:16]


def save_notice(conn) -> str:
    version = notice_version()
    conn.execute("INSERT INTO notices (version, body) VALUES (%s, %s) ON CONFLICT (version) DO NOTHING",
                 (version, notice("en") + "\n\n" + notice("ms")))
    return version


def purge() -> dict[str, int]:
    # Deletes what is past its keeping time. Safe to run at any time.
    with db.connect() as conn:
        return {
            "sign-in events": conn.execute(
                "DELETE FROM sign_in_events WHERE created_at < now() - make_interval(days => %s)",
                (days("LOG_DAYS", 90),)).rowcount,
            "expired locks": conn.execute("DELETE FROM locks WHERE locked_until < now()").rowcount,
            "closed cases": conn.execute(
                "DELETE FROM cases WHERE closed_at < now() - make_interval(days => %s)",
                (days("CASE_DAYS", 365),)).rowcount,
        }
