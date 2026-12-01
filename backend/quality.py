import re

import harness

MAX_EMAIL, MAX_CHAT = 1500, 700
PRIVATE = r"\b(ic|mykad|passport|password|card number|bank account|otp)\b"
ASKS_PRIVATE = re.compile(
    rf"(?i)\b(send|provide|give|share|tell|reply with)\b[^.?!]{{0,25}}\b(us|me)\b[^.?!]{{0,30}}{PRIVATE}"
    rf"|\b(what is|confirm) your\b[^.?!]{{0,10}}{PRIVATE}")
DECISION = re.compile(
    r"(?i)\b(approved|approve|refund(ed)? (has been|is|will be)|we (will|'ll) (refund|replace|send you a)"
    r"|replacement (is|will be|has been)|compensation|full refund)\b")
LEFTOVER = re.compile(r"\[first name\]|\b(ORDER|TRACKING)_\d+\b")

CHAT_FALLBACK = "Thanks for your message. A member of our team will check this and get back to you by e-mail."


def check_chat(text: str) -> list[str]:
    problems = []
    if not text.strip():
        problems.append("empty answer")
    if len(text) > MAX_CHAT:
        problems.append("answer too long")
    if ASKS_PRIVATE.search(text):
        problems.append("asks for private data")
    if LEFTOVER.search(text):
        problems.append("placeholder left in the answer")
    return problems


def check_email(text: str, route: str) -> list[str]:
    problems = []
    if harness.SIGN_OFF.lower() not in text.lower():
        problems.append("sign-off missing")
    if len(text) > MAX_EMAIL:
        problems.append("e-mail too long")
    if ASKS_PRIVATE.search(text):
        problems.append("asks for private data")
    if LEFTOVER.search(text):
        problems.append("placeholder left in the e-mail")
    if route == "ack" and DECISION.search(text):
        problems.append("acknowledgement states a decision")
    return problems
