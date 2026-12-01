import time
import uuid

from langchain_core.callbacks import get_usage_metadata_callback

import cases
import gmail_tool
import graph as support
import harness
import redaction
import tools
import tracing

_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = support.build_graph()
    return _graph


def plain_case(email: str, order: dict | None, text: str, first_name: str | None = None) -> dict:
    name = first_name or (order["customer_name"].split()[0] if order else "")
    return {"email": email, "order": order, "text": text, "first_name": name}


def model_text(text: str, mine: list[dict]) -> str:
    """What the model may see: personal data removed, order and tracking numbers replaced by codes."""
    return redaction.hide_numbers(redaction.redact(text, redaction.names_of(mine)), mine)


def assess(case: dict, mine: list[dict], screened: dict, config: dict | None = None) -> dict:
    """Runs the agent and returns its decision. Sends nothing and stores nothing."""
    stats, error = harness.no_usage(), None
    state = {"ticket": model_text(screened["text"], mine), "order": case["order"], "orders": mine,
             "injection": bool(screened.get("injection")), "log": []}
    started = time.perf_counter()
    try:
        with get_usage_metadata_callback() as usage:
            values = get_graph().invoke(state, config or {})
        stats["input_tokens"], stats["output_tokens"] = harness.usage_from(usage.usage_metadata)
    except Exception as err:
        values = {**state, "route": "staff", "risk_reasons": ["The agent failed"],
                  "log": [f"Agent failed ({type(err).__name__})."]}
        error = f"{type(err).__name__}: {err}"
    stats["seconds"] = round(time.perf_counter() - started, 3)
    if values.get("summary"):
        values["summary"] = redaction.show_numbers(values["summary"], mine)
    if values.get("draft"):
        values["draft"] = values["draft"].replace(support.GREETING, f"Hi {case['first_name'] or 'there'},")
    return {"route": values["route"], "values": values, "stats": stats, "error": error}


def _send(to: str, order_id: str | None, body: str) -> str:
    """Sends one e-mail. The result is stored, so the address is left out of it."""
    return gmail_tool.send_email(to, _subject(order_id), body).replace(to, "the customer")


def _subject(order_id: str | None) -> str:
    return "Your support request" + (f" - order {order_id}" if order_id else "")


def handle(email: str, first_name: str, text: str, source: str = "chat") -> dict:
    """A customer message, end to end: checks, agent, then reply in chat, e-mail, or wait for staff."""
    screened = harness.check_input(text)
    if screened["blocked"]:
        return {"status": "blocked", "reasons": [screened["blocked"]]}
    mine = tools.orders_for(email)
    order = tools.pick_order(screened["text"], mine)
    case_id = uuid.uuid4().hex
    trace_id = tracing.new_trace_id()
    done = assess(plain_case(email, order, screened["text"], first_name), mine, screened,
                  tracing.trace_config(case_id, trace_id, "assess"))
    tracing.flush()
    values, route = done["values"], done["route"]
    reasons, reply, delivery, draft = list(values.get("risk_reasons", [])), "", "", values.get("draft", "")
    if route == "chat":
        status, reply = "replied", values.get("answer", "")
    elif route in ("auto", "ack"):
        try:
            delivery = _send(email, order and order["order_id"], draft)
            status, reply = ("sent" if route == "auto" else "followup"), draft
            if route == "ack":
                draft, reasons = "", ["Acknowledgement sent: write the follow-up"]
        except gmail_tool.MailError as err:
            status, delivery = "failed", f"NOT SENT: {err}"
            reasons.append(delivery)
    else:
        status = "pending"
    return cases.add(
        case_id, email, first_name, route=route, status=status, source=source,
        order_id=order and order["order_id"], category=values.get("category"), urgency=values.get("urgency"),
        sentiment=values.get("sentiment"), refund_requested=values.get("refund_requested"), reasons=reasons,
        summary=values.get("summary", ""), ticket=redaction.redact(screened["text"]), draft=draft, reply=reply,
        delivery=delivery, log=values.get("log", []), input_tokens=done["stats"]["input_tokens"],
        output_tokens=done["stats"]["output_tokens"])


def decide(case_id: str, action: str, text: str, note: str, staff_email: str) -> dict:
    """Staff decision on an open case: approve (send the text) or reject (escalate)."""
    case = cases.get(case_id)
    if not case or case["status"] not in cases.OPEN:
        raise ValueError("This case is no longer waiting for a decision.")
    fields = {"decided_by": staff_email, "decided_at": cases.now()}
    if action == "reject":
        return cases.update(case_id, status="escalated", delivery=f"Escalated to a team lead. Note: {note or '-'}", **fields)
    if not text.strip():
        raise ValueError("Write the e-mail before sending it.")
    if not case["customer_email"]:
        raise ValueError("The customer deleted their account, so there is no address to reply to.")
    try:
        delivery = _send(case["customer_email"], case["order_id"], text)
        return cases.update(case_id, status="sent", reply=text, delivery=delivery, **fields)
    except gmail_tool.MailError as err:
        return cases.update(case_id, status="failed", reply=text, delivery=f"NOT SENT: {err}",
                            reasons=[f"NOT SENT: {err}"], **fields)


def customer_message(case: dict, first_name: str) -> str:
    status, to = case["status"], case.get("customer_email") or "your e-mail address"
    if status == "replied":
        return case.get("reply") or "Thanks for your message."
    if status == "sent":
        return f"Thanks, {first_name}. I've sent you a full reply by e-mail to {to}."
    if status == "followup":
        return (f"Thanks, {first_name}. We've e-mailed {to} to confirm we received this. "
                "Our team is looking into it and will follow up by e-mail.")
    if status == "pending":
        return f"Thanks, {first_name}. A person on our team needs to check this first. You'll get a reply by e-mail at {to}."
    return f"Thanks, {first_name}. We couldn't send the e-mail just now. Your request is saved and our team will follow up."
