import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
RETURN_WINDOW_DAYS = 30
REFUND_LIMIT_RM = 100
LEGAL = re.compile(r"(?i)\b(lawyers?|legal action|sue|suing|chargeback|tribunal|police|peguam|mahkamah)\b")
NOT_RECEIVED = ("never received", "not received", "didn't receive", "did not receive", "haven't received",
                "have not received", "never got", "never arrived", "not arrived", "missing parcel", "parcel is missing",
                "belum terima", "tidak terima", "tak terima", "belum sampai", "tidak sampai", "tak sampai")
CHANGE_REQUEST = ("change my address", "change the address", "change my email", "change my e-mail", "bank account",
                  "refund to a different", "refund to another", "change my phone", "delete my account",
                  "tukar alamat", "akaun bank")
NEVER_ASK = "IC/MyKad or passport number, card or bank account numbers, passwords, OTP codes, date of birth or home address"

SECTIONS_FOR = {
    "shipping": ["Shipping"],
    "refund": ["Refunds and returns"],
    "product_issue": ["Damaged or faulty items", "Refunds and returns"],
    "account": ["Account and password"],
    "legal": ["Legal threats and chargebacks"],
    "other": [],
}


def all_orders() -> list[dict]:
    return json.loads((DATA / "orders.json").read_text(encoding="utf-8"))


def orders_for(email: str) -> list[dict]:
    email = (email or "").strip().lower()
    return [order for order in all_orders() if order["customer_email"].lower() == email]


def pick_order(text: str, mine: list[dict]) -> dict | None:
    """The order the message is about: one the customer named, else their latest. Never someone else's."""
    named = {found.upper() for found in re.findall(r"(?i)\bRG-\d+\b", text or "")}
    own = [order for order in mine if order["order_id"] in named]
    if len(own) == 1:
        return own[0]
    if named:
        return None
    return min(mine, key=lambda order: order["ordered_days_ago"]) if mine else None


def has(text: str, phrases) -> bool:
    text = (text or "").lower()
    return any(phrase in text for phrase in phrases)


def describe_order(order: dict | None) -> str:
    if order is None:
        return "No order is linked to this message."
    lines = [f"Order {order['order_id']}: {order['item']}, RM{order['amount_rm']:.2f}, status {order['status']}. "
             f"Ordered {order['ordered_days_ago']} days ago."]
    if order.get("tracking"):
        lines.append(f"Tracking number: {order['tracking']}.")
    if order.get("delivered_days_ago") is not None:
        inside = order["delivered_days_ago"] <= RETURN_WINDOW_DAYS
        lines.append(f"Delivered {order['delivered_days_ago']} days ago. "
                     f"Inside the {RETURN_WINDOW_DAYS}-day return window: {'Yes' if inside else 'No'}.")
    return " ".join(lines)


def search_policy(category: str, ticket: str = "") -> str:
    text = (DATA / "knowledge_base.md").read_text(encoding="utf-8")
    sections = {}
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        title, _, body = block.partition("\n")
        sections[title.strip()] = body.strip()
    wanted = list(SECTIONS_FOR.get(category, []))
    if LEGAL.search(ticket or "") and "Legal threats and chargebacks" not in wanted:
        wanted.append("Legal threats and chargebacks")
    return "\n\n".join(f"{name}:\n{sections[name]}" for name in wanted if name in sections)
