import html
import os
import re
import time

SIGN_OFF = "Riverside Gadgets Support"
MAX_CHARS = 2000
MODEL_ATTEMPTS = 2
PRICE_INPUT = "PRICE_INPUT_USD_PER_1M"
PRICE_OUTPUT = "PRICE_OUTPUT_USD_PER_1M"

SCRIPT_BLOCK = re.compile(r"(?is)<(script|style)\b.*?(</\1\s*>|$)")
TAG = re.compile(r"(?s)<[^>]{0,200}>")
INJECTION = re.compile(
    r"(?i)\b(ignore|disregard|forget|override)\b.{0,30}\b(previous|prior|above|earlier|all|your)\b.{0,30}"
    r"\b(instructions?|rules?|prompts?|messages?)\b"
    r"|\b(system prompt|developer message|you are now|act as|pretend to be|jailbreak)\b"
    r"|\babaikan\b.{0,40}\b(arahan|peraturan)\b"
    r"|\b(lupakan|langgar)\b.{0,30}\b(arahan|peraturan)\b")


def clean(text: str) -> str:
    text = SCRIPT_BLOCK.sub(" ", text or "")
    text = html.unescape(TAG.sub(" ", text))
    return " ".join(text.split())


def nonsense(text: str) -> bool:
    letters = [c.lower() for c in text if c.isalnum()]
    if len(letters) >= 10 and len(set(letters)) <= 3:
        return True
    longest = max((len(word) for word in text.split()), default=0)
    return longest > 45


def check_input(text: str) -> dict:
    """Input checks before any model call: limits, HTML, nonsense and prompt injection."""
    raw = text or ""
    if len(raw) > MAX_CHARS:
        return {"blocked": f"Message longer than {MAX_CHARS} characters", "text": "", "injection": False}
    cleaned = clean(raw)
    if not cleaned:
        return {"blocked": "Empty message", "text": "", "injection": False}
    if nonsense(cleaned):
        return {"blocked": "Message looks like nonsense", "text": cleaned, "injection": False}
    return {"blocked": None, "text": cleaned, "injection": bool(INJECTION.search(cleaned))}


def with_retry(call, attempts: int = MODEL_ATTEMPTS, wait: float = 1.5):
    for attempt in range(1, attempts + 1):
        try:
            return call()
        except Exception:
            if attempt == attempts:
                raise
            time.sleep(wait * attempt)


def no_usage() -> dict:
    return {"input_tokens": 0, "output_tokens": 0, "seconds": 0.0}


def usage_from(metadata: dict) -> tuple[int, int]:
    used_in = sum(model.get("input_tokens", 0) for model in metadata.values())
    used_out = sum(model.get("output_tokens", 0) for model in metadata.values())
    return used_in, used_out


def prices() -> dict | None:
    try:
        found = {"input": float(os.environ[PRICE_INPUT]), "output": float(os.environ[PRICE_OUTPUT])}
    except (KeyError, ValueError):
        return None
    return found


def cost(stats: dict, price: dict | None) -> float | None:
    if not price:
        return None
    return (stats["input_tokens"] * price["input"] + stats["output_tokens"] * price["output"]) / 1_000_000
