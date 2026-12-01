import json
from datetime import datetime, timedelta

import db
import privacy

DONE = ("replied", "sent", "escalated")
OPEN = ("pending", "followup", "failed")
KINDS = ("Chat reply", "E-mail sent by agent", "E-mail sent by staff", "Escalated")
ENCRYPTED = {"summary": "summary_enc", "ticket": "ticket_enc", "draft": "draft_enc", "reply": "reply_enc"}


def now() -> datetime:
    return datetime.now().astimezone()


def _row(row: dict | None) -> dict | None:
    if row is None:
        return None
    case = {k: v for k, v in row.items() if not k.endswith("_enc") and k != "customer_hash"}
    case["customer_email"] = privacy.decrypt(row["customer_enc"]) if row["customer_enc"] else ""
    for name, column in ENCRYPTED.items():
        case[name] = privacy.decrypt(row[column])
    return case


def add(case_id: str, email: str, first_name: str, **fields) -> dict:
    status = fields["status"]
    values = {
        "id": case_id, "customer_hash": privacy.fingerprint(email), "customer_enc": privacy.encrypt(email),
        "first_name": first_name, "order_id": fields.get("order_id"), "source": fields.get("source", "chat"),
        "route": fields["route"], "status": status, "category": fields.get("category"),
        "urgency": fields.get("urgency"), "sentiment": fields.get("sentiment"),
        "refund_requested": bool(fields.get("refund_requested")), "reasons": json.dumps(fields.get("reasons", [])),
        "delivery": fields.get("delivery"), "log": json.dumps(fields.get("log", [])),
        "input_tokens": fields.get("input_tokens", 0), "output_tokens": fields.get("output_tokens", 0),
        "closed_at": now() if status in DONE else None,
    }
    for name, column in ENCRYPTED.items():
        values[column] = privacy.encrypt(fields.get(name) or "")
    columns = ", ".join(values)
    with db.connect() as conn:
        conn.execute(f"INSERT INTO cases ({columns}) VALUES ({', '.join(['%s'] * len(values))})", list(values.values()))
    return get(case_id)


def update(case_id: str, **fields) -> dict | None:
    values = {}
    for name, value in fields.items():
        if name in ENCRYPTED:
            values[ENCRYPTED[name]] = privacy.encrypt(value or "")
        elif name in ("reasons", "log"):
            values[name] = json.dumps(value)
        else:
            values[name] = value
    if values.get("status") in DONE:
        values["closed_at"] = now()
    sets = ", ".join(f"{column} = %s" for column in values)
    with db.connect() as conn:
        conn.execute(f"UPDATE cases SET {sets} WHERE id = %s", [*values.values(), case_id])
    return get(case_id)


def get(case_id: str) -> dict | None:
    with db.connect() as conn:
        return _row(conn.execute("SELECT * FROM cases WHERE id = %s", (case_id,)).fetchone())


def for_customer(email: str, limit: int = 8) -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM cases WHERE customer_hash = %s ORDER BY created_at DESC LIMIT %s",
                            (privacy.fingerprint(email), limit)).fetchall()
    return [_row(row) for row in rows]


def pending() -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM cases WHERE status = ANY(%s) ORDER BY created_at", (list(OPEN),)).fetchall()
    return [_row(row) for row in rows]


def recent(limit: int = 12) -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM cases ORDER BY created_at DESC LIMIT %s", (limit,)).fetchall()
    return [_row(row) for row in rows]


def _kind(row: dict) -> str:
    if row["status"] == "replied":
        return KINDS[0]
    if row["status"] == "escalated":
        return KINDS[3]
    return KINDS[2] if row["decided_by"] else KINDS[1]


def stats(today=None) -> dict:
    today = today or now().date()
    week = [today - timedelta(days=i) for i in range(6, -1, -1)]
    per_day = {day: dict.fromkeys(KINDS, 0) for day in week}
    with db.connect() as conn:
        done = conn.execute("""SELECT status, decided_by, closed_at FROM cases
                               WHERE status = ANY(%s) AND closed_at >= now() - interval '8 days'""",
                            (list(DONE),)).fetchall()
        open_rows = conn.execute("SELECT created_at FROM cases WHERE status = ANY(%s)", (list(OPEN),)).fetchall()
    for row in done:
        day = row["closed_at"].astimezone().date()
        if day in per_day:
            per_day[day][_kind(row)] += 1
    yesterday = today - timedelta(days=1)
    return {
        "today": sum(per_day[today].values()),
        "yesterday": sum(per_day[yesterday].values()),
        "week": sum(sum(kinds.values()) for kinds in per_day.values()),
        "pending_today": sum(1 for row in open_rows if row["created_at"].astimezone().date() == today),
        "pending_total": len(open_rows),
        "per_day": per_day,
    }
