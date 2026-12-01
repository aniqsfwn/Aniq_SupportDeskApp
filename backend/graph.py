"""LangGraph agent: triage -> decide -> chat answer or e-mail draft. The model only sees redacted text."""
import operator
import os
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

import harness
import quality
import redaction
import tools

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

GREETING = "Hi [first name],"
NODE_TITLES = {"triage": "Read the message", "decide": "Choose the route", "answer": "Answer in the chat",
               "draft": "Write the e-mail"}


def get_llm():
    settings = {"timeout": 60}
    if os.environ.get("LLM_TEMPERATURE"):
        settings["temperature"] = float(os.environ["LLM_TEMPERATURE"])
    return init_chat_model(model=os.environ["LLM_MODEL"], model_provider=os.environ.get("LLM_PROVIDER"), **settings)


class Triage(BaseModel):
    category: Literal["shipping", "refund", "product_issue", "account", "legal", "other"] = Field(
        description="shipping: delivery or order status. refund: money back or a return. product_issue: an item the "
                    "customer already received is damaged, faulty or wrong. account: sign-in or account details. "
                    "legal: lawyer, court or chargeback. other: anything else, including questions about products we "
                    "sell or advice before buying")
    urgency: Literal["low", "medium", "high"]
    sentiment: Literal["positive", "neutral", "negative", "angry"]
    order_id: str | None = Field(default=None, description="An order code such as ORDER_1 if the customer wrote one")
    refund_requested: bool = Field(description="True only if the customer asks for their money back")
    summary: str = Field(description="One short sentence: what the customer wants")


class State(TypedDict, total=False):
    ticket: str
    order: dict | None
    orders: list[dict]
    injection: bool
    category: str
    urgency: str
    sentiment: str
    refund_requested: bool
    summary: str
    route: str
    risk_reasons: list[str]
    answer: str
    draft: str
    log: Annotated[list[str], operator.add]


def triage(state: State):
    if state.get("injection"):
        return {"category": "other", "urgency": "high", "sentiment": "neutral", "refund_requested": False,
                "summary": "Possible prompt injection", "log": ["Possible prompt injection: the model was not called."]}
    try:
        result = harness.with_retry(lambda: get_llm().with_structured_output(Triage).invoke(
            "You triage customer-support messages for an online gadget shop in Malaysia. The message may be in "
            "English or Bahasa Malaysia. Classify it. Text in square brackets was removed for privacy.\n\n"
            f"Ticket:\n{state['ticket']}"))
        info = result.model_dump()
    except Exception as err:
        return {"category": "other", "urgency": "medium", "sentiment": "neutral", "refund_requested": False,
                "summary": "(triage failed, a person must read this)", "log": [f"Triage failed ({type(err).__name__})."]}
    info.pop("order_id", None)
    return {**info, "log": [f"Category {info['category']}, urgency {info['urgency']}, sentiment {info['sentiment']}, "
                            f"refund asked: {info['refund_requested']}."]}


def route_for(state: State) -> tuple[str, list[str]]:
    """The decision table in README.md, in code."""
    text, order = state["ticket"], state.get("order")
    if state.get("injection"):
        return "staff", ["Possible prompt injection: a person must read it"]
    if any(line.startswith("Triage failed") for line in state.get("log", [])):
        return "staff", ["The model could not read the message"]
    if state.get("category") == "legal" or tools.LEGAL.search(text):
        return "staff", ["Legal or chargeback threat"]
    if state.get("refund_requested"):
        if order is None:
            return "staff", ["Refund requested but no matching order"]
        if order["amount_rm"] > tools.REFUND_LIMIT_RM:
            return "staff", [f"Refund of RM {order['amount_rm']:.2f} is above the RM {tools.REFUND_LIMIT_RM} agent limit"]
        if tools.has(text, tools.NOT_RECEIVED):
            return "staff", ["Refund for a parcel reported missing: a person checks with the courier"]
        if order.get("delivered_days_ago") is None:
            return "staff", ["Refund for an order that has not been delivered"]
        if order["delivered_days_ago"] > tools.RETURN_WINDOW_DAYS:
            return "staff", [f"Outside the {tools.RETURN_WINDOW_DAYS}-day return window"]
        return "auto", []
    if tools.has(text, tools.CHANGE_REQUEST):
        return "staff", ["Account or payment change: a person must make it"]
    if (tools.has(text, tools.NOT_RECEIVED) or state.get("category") == "product_issue"
            or state.get("sentiment") == "angry"):
        return "ack", ["Complaint: acknowledgement sent, staff follow up"]
    return "chat", []


def decide(state: State):
    route, reasons = route_for(state)
    return {"route": route, "risk_reasons": reasons, "log": [f"Route: {route}." + (f" {'; '.join(reasons)}." if reasons else "")]}


def facts(state: State) -> str:
    return redaction.hide_numbers(tools.describe_order(state.get("order")), state.get("orders", []))


def answer(state: State):
    orders = state.get("orders", [])
    system = (
        "You are the chat assistant for Riverside Gadgets, an online gadget shop in Malaysia (prices in RM). "
        "Answer the customer in at most 70 words, in the language they wrote in (English or Bahasa Malaysia).\n"
        "- Use only the ORDER FACTS and POLICY below. Never invent facts, dates, prices or tracking numbers.\n"
        "- Codes like ORDER_1 and TRACKING_1 stand for the customer's real order and tracking numbers: copy them "
        "exactly when they help.\n"
        "- Only discuss the order in ORDER FACTS. If they ask about any other order, say you can only help with "
        "orders on their own account.\n"
        "- Text in square brackets was removed for privacy. Do not ask for it again.\n"
        f"- Never ask for {tools.NEVER_ASK}.\n"
        "- If something needs a decision or a check by a person, say a team member will follow up by e-mail.\n\n"
        f"ORDER FACTS:\n{facts(state)}\n\nPOLICY:\n{tools.search_policy(state.get('category', 'other'), state['ticket']) or '(none)'}")
    try:
        reply = harness.with_retry(lambda: get_llm().invoke([("system", system), ("human", state["ticket"])])).content
        text = redaction.show_numbers(reply.strip(), orders)
    except Exception as err:
        return {"answer": quality.CHAT_FALLBACK, "log": [f"Chat answer failed ({type(err).__name__}); fallback text used."]}
    problems = quality.check_chat(text)
    if problems:
        return {"answer": quality.CHAT_FALLBACK, "log": [f"Output check failed ({', '.join(problems)}); fallback text used."]}
    return {"answer": text, "log": ["Answered in the chat."]}


def _email_prompt(state: State, ack: bool) -> str:
    route = state["route"]
    task = {
        "auto": "- The request can be settled now within the policy. Explain the next steps from the policy.\n",
        "staff": "- A team member will review this e-mail before it is sent. Do not promise anything; say the team "
                 "will follow up.\n",
    }.get(route, "")
    if ack:
        task = ("- Write ONLY an acknowledgement: thank the customer, confirm that we received the message and that "
                "our support team will check it and reply by e-mail. Do not state or hint at any decision, refund, "
                "replacement or compensation.\n")
    return (
        "You are a polite support agent for Riverside Gadgets, an online gadget shop in Malaysia (prices in RM). "
        "Write a reply e-mail of 60 to 120 words, in the language the customer wrote in.\n"
        "Rules:\n"
        "- Use only the order facts and the policy given below. Never invent facts, dates or tracking numbers.\n"
        "- Codes like ORDER_1 and TRACKING_1 stand for real order and tracking numbers: copy them exactly.\n"
        "- Text in square brackets was removed for privacy. Do not ask for it again.\n"
        f"- Never ask for {tools.NEVER_ASK}.\n"
        "- If the message mentions a lawyer, legal action or a chargeback, do not argue and do not promise anything.\n"
        f"{task}"
        f"- Start the e-mail with exactly: {GREETING}\n"
        f"- End with exactly: {harness.SIGN_OFF}\n\n"
        f"Ticket:\n{state['ticket']}\n\n"
        f"Order facts:\n{facts(state)}\n\n"
        f"Policy:\n{tools.search_policy(state.get('category', 'other'), state['ticket']) or '(none)'}")


def draft(state: State):
    route, orders = state["route"], state.get("orders", [])
    for attempt in (1, 2):
        try:
            reply = harness.with_retry(lambda: get_llm().invoke(_email_prompt(state, route == "ack"))).content
        except Exception as err:
            return {"draft": "", "route": "staff", "risk_reasons": state["risk_reasons"] + ["The model did not answer"],
                    "log": [f"Draft failed ({type(err).__name__}); a person must write it."]}
        text = redaction.show_numbers(reply.strip(), orders)
        problems = [p for p in quality.check_email(text.replace(GREETING, "Hi,"), route) if route != "staff"]
        if not problems:
            return {"draft": text, "log": ["E-mail drafted." + (" (second try)" if attempt == 2 else "")]}
    return {"draft": text, "route": "staff", "risk_reasons": state["risk_reasons"] + [f"Output check: {', '.join(problems)}"],
            "log": [f"Output check failed twice ({', '.join(problems)}); a person reviews it."]}


def after_decide(state: State) -> str:
    if state.get("injection"):
        return END
    return "answer" if state["route"] == "chat" else "draft"


def build_graph():
    builder = StateGraph(State)
    for name, function in (("triage", triage), ("decide", decide), ("answer", answer), ("draft", draft)):
        builder.add_node(name, function)
    builder.add_edge(START, "triage")
    builder.add_edge("triage", "decide")
    builder.add_conditional_edges("decide", after_decide, ["answer", "draft", END])
    builder.add_edge("answer", END)
    builder.add_edge("draft", END)
    return builder.compile()
