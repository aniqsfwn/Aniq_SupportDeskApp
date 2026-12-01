import re

import streamlit as st

import cases
import desk
import harness
import redaction
import theme
import words

user = st.session_state.user
first = user["first_name"].split()[0]
AVATAR = {"user": ":material/person:", "assistant": ":material/sailing:"}


def plain(text: str) -> str:
    # Show customer text as words only: Markdown and HTML characters are escaped.
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>~<])", r"\\\1", text)


if "chat" not in st.session_state:
    st.session_state.chat = [{"role": "assistant", "text": f"Hi {first}! Ask me about an order, a delivery or a return. "
                                                          "Quick questions I answer here; anything formal comes by e-mail."}]

theme.band(words.CHAT_EYEBROW, f"Hi {first}, how can we help?", words.CHAT_SUB)
chat_col, side_col = st.columns([1.7, 1], gap="large")

with side_col, st.container(key="requests_card"):
    st.subheader("Your requests")
    theme.requests_list(cases.for_customer(user["email"]))

with chat_col, st.container(key="chat_card"):
    history = st.container(height=470, border=False, autoscroll=True)
    with history:
        for message in st.session_state.chat:
            with st.chat_message(message["role"], avatar=AVATAR[message["role"]]):
                st.markdown(plain(message["text"]) if message["role"] == "user" else message["text"])
                if message.get("removed"):
                    st.caption(f":orange[:material/shield: {words.REMOVED_NOTE}]")
                if message.get("email"):
                    with st.expander("See the e-mail"):
                        st.text(message["email"])
    prompt = st.chat_input(words.CHAT_PLACEHOLDER)

if prompt:
    shown = redaction.redact(harness.clean(prompt))
    st.session_state.chat.append({"role": "user", "text": shown, "removed": shown != harness.clean(prompt)})
    with history, st.chat_message("assistant", avatar=AVATAR["assistant"]):
        with st.spinner("Reading your message..."):
            case = desk.handle(user["email"], user["first_name"], prompt)
    if case["status"] == "blocked":
        entry = {"role": "assistant", "text": words.CHAT_BLOCKED.format(reason=case["reasons"][0].lower())}
    else:
        entry = {"role": "assistant", "text": desk.customer_message(case, first)}
        if case["status"] in ("sent", "followup") and case.get("reply"):
            entry["email"] = case["reply"]
    st.session_state.chat.append(entry)
    st.rerun()
