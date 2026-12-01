import json

import altair as alt
import pandas as pd
import streamlit as st

import cases
import desk
import harness
import theme
import tools
import words

user = st.session_state.user
first = user["first_name"].split()[0]
samples = json.loads((tools.DATA / "sample_tickets.json").read_text(encoding="utf-8"))

if flash := st.session_state.pop("flash", None):
    st.toast(flash[1], icon=flash[0])

stats = cases.stats()
waiting = cases.pending()
hour = cases.now().hour
hello = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
theme.band(words.STAFF_EYEBROW, f"{hello}, {first}", words.STAFF_SUB,
           pill=f"{len(waiting)} waiting for you" if waiting else "Nothing waiting", calm=not waiting)

dash_tab, pending_tab, try_tab = st.tabs(["Dashboard", f"Pending approval ({len(waiting)})", "Try a ticket"])

with dash_tab:
    totals = [sum(kinds.values()) for kinds in stats["per_day"].values()]
    row = st.columns(4)
    with row[0], st.container(key="metric_today"):
        st.metric("Completed today", stats["today"], delta=stats["today"] - stats["yesterday"],
                  delta_description="vs yesterday", help="Answered in chat, e-mailed, or escalated today.")
    with row[1], st.container(key="metric_yesterday"):
        st.metric("Completed yesterday", stats["yesterday"])
    with row[2], st.container(key="metric_week"):
        st.metric("Completed past 7 days", stats["week"], chart_data=totals, chart_type="bar")
    with row[3], st.container(key="metric_pending"):
        st.metric("Pending today", stats["pending_today"], help=f"{stats['pending_total']} open in total.")

    labels = [day.strftime("%a %d") for day in stats["per_day"]]
    rows = [{"Day": day.strftime("%a %d"), "Kind": kind, "Jobs": count}
            for day, kinds in stats["per_day"].items() for kind, count in kinds.items()]
    st.subheader("The past week")
    st.altair_chart(
        alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("Day:N", sort=labels, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Jobs:Q", title="Jobs completed", axis=alt.Axis(tickMinStep=1)),
            color=alt.Color("Kind:N", title=None, legend=alt.Legend(orient="bottom")),
            tooltip=["Day", "Kind", "Jobs"]).properties(height=280),
        width="stretch")
    if latest := cases.recent():
        st.subheader("Latest requests")
        st.dataframe(pd.DataFrame([{
            "Time": case["created_at"].astimezone().strftime("%m-%d %H:%M"),
            "Customer": case["customer_email"] or "(deleted)",
            "Request": (case["summary"] or case["ticket"])[:70],
            "Route": words.ROUTE_LABELS.get(case["route"], case["route"]),
            "Status": theme.STATUS_LABELS.get(case["status"], case["status"]),
        } for case in latest]), width="stretch", hide_index=True)


def act(case_id: str, action: str):
    text = st.session_state.get(f"draft_{case_id}", "")
    note = st.session_state.get(f"note_{case_id}", "")
    try:
        case = desk.decide(case_id, action, text, note, user["email"])
        if case["status"] == "sent":
            st.session_state.flash = (":material/send:", f"Sent to {case['customer_email']}.")
        elif case["status"] == "escalated":
            st.session_state.flash = (":material/call_split:", "Escalated to a team lead. No reply was sent.")
        else:
            st.session_state.flash = (":material/error:", case["delivery"] or "The e-mail was not sent.")
    except ValueError as err:
        st.session_state.flash = (":material/info:", str(err))


with pending_tab:
    if not waiting:
        st.success(words.NOTHING_WAITING, icon=":material/task_alt:")
    for case in waiting:
        cid = case["id"]
        followup = case["status"] == "followup"
        with st.container(key=f"pending_{cid}"):
            top, when = st.columns([4, 1], vertical_alignment="center")
            top.markdown(f"**{case['summary'] or 'Customer request'}**")
            when.caption(case["created_at"].astimezone().strftime("%m-%d %H:%M"))
            st.caption(f"{case['customer_email'] or '(deleted account)'} · {case['category']} · urgency {case['urgency']} · "
                       f"sentiment {case['sentiment']}" + (f" · order {case['order_id']}" if case["order_id"] else ""))
            with st.container(horizontal=True):
                for reason in case["reasons"]:
                    st.badge(reason, icon=":material/flag:", color="orange")
            st.markdown("**Customer wrote**")
            st.text(case["ticket"])
            if followup:
                with st.expander("Acknowledgement already sent"):
                    st.text(case["reply"])
            label = "Follow-up e-mail" if followup else "Draft e-mail (edit before you approve if needed)"
            st.text_area(label, value=case["draft"], key=f"draft_{cid}", height=220)
            st.text_input("Note for the team lead (used when you reject)", key=f"note_{cid}")
            with st.container(horizontal=True):
                st.button("Send follow-up" if followup else "Approve & send", key=f"ok_{cid}", type="primary",
                          icon=":material/send:", on_click=act, args=(cid, "approve"))
                st.button("Reject & escalate", key=f"no_{cid}", icon=":material/call_split:", on_click=act,
                          args=(cid, "reject"))


def load_sample():
    sample = samples[st.session_state.sample_idx]
    st.session_state.try_text, st.session_state.try_email = sample["text"], sample["email"]


if "try_text" not in st.session_state:
    st.session_state.sample_idx = 0
    load_sample()

with try_tab:
    st.caption("A dry run: the agent reads the ticket and shows what it would do. Nothing is sent or stored.")
    left, right = st.columns([1, 1.1], gap="large")
    with left, st.container(key="try_card"):
        st.selectbox("Sample tickets", range(len(samples)), format_func=lambda i: samples[i]["title"],
                     key="sample_idx", on_change=load_sample)
        st.text_area("Customer ticket", key="try_text", height=170)
        st.text_input("Customer e-mail (must own the order)", key="try_email")
        run = st.button("Run the agent", type="primary", icon=":material/play_arrow:", width="stretch")
    with right, st.container(key="try_result"):
        st.subheader("What the agent would do")
        if run:
            screened = harness.check_input(st.session_state.try_text)
            if screened["blocked"]:
                st.session_state.try_result = {"route": "blocked", "values": {"risk_reasons": [screened["blocked"]]}}
            else:
                mine = tools.orders_for(st.session_state.try_email)
                order = tools.pick_order(screened["text"], mine)
                with st.spinner("Agent is running..."):
                    st.session_state.try_result = desk.assess(
                        desk.plain_case(st.session_state.try_email, order, screened["text"]), mine, screened)
        result = st.session_state.get("try_result")
        if not result:
            st.caption("Pick a sample ticket and press Run the agent.")
        else:
            values = result["values"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Route", words.ROUTE_LABELS[result["route"]])
            c2.metric("Category", (values.get("category") or "-").replace("_", " "))
            c3.metric("Tokens", sum(result.get("stats", {}).get(k, 0) for k in ("input_tokens", "output_tokens")))
            for reason in values.get("risk_reasons", []):
                st.badge(reason, icon=":material/flag:", color="orange")
            body = values.get("answer") or values.get("draft")
            if body:
                st.text_area("Reply", value=body, height=220, disabled=True)
            with st.expander("Agent log"):
                for line in values.get("log", []):
                    st.write("- " + line)
