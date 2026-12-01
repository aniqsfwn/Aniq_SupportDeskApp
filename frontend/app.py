import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import streamlit as st  # noqa: E402

import accounts  # noqa: E402
import gmail_tool  # noqa: E402
import privacy  # noqa: E402
import theme  # noqa: E402
import words  # noqa: E402

st.set_page_config(page_title=words.APP_TITLE, page_icon=":material/support_agent:", layout="wide")
theme.style()
IDLE_MINUTES = 15


def log_out(message: str = words.LOGGED_OUT):
    # clear everything, so Back shows nothing of the signed-in page
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state.notice = message
    st.rerun()


def app_url() -> str:
    return os.environ.get("APP_URL") or (st.context.url or "http://localhost:8501").split("?")[0]


def signed_in(user: dict):
    st.session_state.user = user
    st.session_state.last_seen = time.time()
    st.rerun()


def show_reset(token: str):
    st.subheader("Choose a new password")
    if not accounts.reset_link_valid(token):
        st.error("This reset link is not valid or has expired. Ask for a new one.")
        if st.button("Back to log in", width="stretch"):
            st.query_params.clear()
            st.rerun()
        return
    with st.form("reset", clear_on_submit=True):
        new_pw = st.text_input(f"New password (at least {accounts.MIN_PASSWORD} characters)", type="password",
                               help=words.SHOW_PASSWORD_TIP)
        again = st.text_input("New password again", type="password", help=words.SHOW_PASSWORD_TIP)
        if st.form_submit_button("Save new password", type="primary", width="stretch"):
            try:
                if new_pw != again:
                    raise accounts.AccountError("The two passwords are not the same.")
                accounts.reset_password(token, new_pw)
                st.query_params.clear()
                st.session_state.notice = "Password changed. Log in with your new password."
                st.rerun()
            except accounts.AccountError as err:
                st.error(str(err))


def send_reset(email: str, success: str):
    try:
        link = accounts.request_reset(email, app_url())
        st.success(success)
        if link:
            st.warning(f"Demo mode (Gmail not working): [open the reset link]({link})")
    except (accounts.AccountError, gmail_tool.MailError) as err:
        st.error(str(err))


def show_signup():
    pending = st.session_state.get("signup")
    if pending:
        st.caption(f"We sent a 6-digit code to {pending['email']}.")
        if pending.get("shown_code"):
            st.warning(f"Demo mode (Gmail not working): your code is {pending['shown_code']}")
        with st.form("signup_code"):
            code = st.text_input("Code", max_chars=6)
            if st.form_submit_button("Create account", type="primary", width="stretch"):
                try:
                    user = accounts.finish_signup(pending, code)
                    st.session_state.signup = None
                    signed_in(user)
                except accounts.AccountError as err:
                    st.error(str(err))
        if st.button("Start again", width="stretch"):
            st.session_state.signup = None
            st.rerun()
        return
    with st.form("signup_form"):
        email = st.text_input("E-mail", key="signup_email")
        first_name = st.text_input("First name")
        password = st.text_input(f"Password (at least {accounts.MIN_PASSWORD} characters)", type="password",
                                 help=words.SHOW_PASSWORD_TIP)
        st.caption(words.ACCOUNT_NOTICE)
        with st.expander("Read the full privacy notice"):
            language = st.radio("Language", ["English", "Bahasa Malaysia"], horizontal=True, key="notice_lang")
            st.markdown(privacy.notice("en" if language == "English" else "ms"))
        consent = st.checkbox("I agree to the privacy notice")
        if st.form_submit_button("Send me a 6-digit code", type="primary", width="stretch"):
            st.session_state.pop("signup_exists", None)
            try:
                st.session_state.signup = accounts.start_signup(email, first_name, password, consent)
                st.rerun()
            except accounts.EmailExists:
                st.session_state.signup_exists = accounts.normal_email(email)
            except (accounts.AccountError, gmail_tool.MailError) as err:
                st.error(str(err))
    taken = st.session_state.get("signup_exists")
    if taken:
        st.error(accounts.EMAIL_EXISTS)
        st.write("Forgot password?")
        if st.button("Click here to reset password", key="reset_from_signup", width="stretch"):
            send_reset(taken, f"We sent a reset link to {taken}. It expires in {accounts.RESET_MINUTES} minutes.")


def login_page():
    art, form_col = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with art:
        theme.hero(eyebrow=words.LOGIN_EYEBROW, title=words.LOGIN_TITLE, lead=words.LOGIN_LEAD,
                   steps_on=False, compact=True)
    with form_col, st.container(key="login_card"):
        if token := st.query_params.get("reset"):
            show_reset(token)
            return
        st.subheader("Welcome back")
        if st.session_state.get("notice"):
            st.success(st.session_state.pop("notice"))
        log_tab, new_tab, forgot_tab = st.tabs(["Log in", "Create account", "Forgot password"])
        with log_tab:
            with st.form("login", clear_on_submit=True):
                email = st.text_input("E-mail")
                password = st.text_input("Password", type="password", help=words.SHOW_PASSWORD_TIP)
                if st.form_submit_button("Log in", type="primary", width="stretch"):
                    try:
                        signed_in(accounts.log_in(email, password))
                    except accounts.AccountError as err:
                        st.error(str(err))
            st.caption(words.LOGIN_HINT)
        with forgot_tab:
            with st.form("forgot", clear_on_submit=True):
                email = st.text_input("E-mail", key="forgot_email")
                if st.form_submit_button("Send me a reset link", width="stretch"):
                    send_reset(email, f"If an account uses this e-mail, we sent a link. "
                                      f"It expires in {accounts.RESET_MINUTES} minutes.")
        with new_tab:
            show_signup()


user = st.session_state.get("user")
if user:
    if time.time() - st.session_state.get("last_seen", 0) > IDLE_MINUTES * 60:
        log_out(words.IDLE_OUT.format(minutes=IDLE_MINUTES))
    st.session_state.last_seen = time.time()

# One log-in screen; the role decides the page.
here = Path(__file__).resolve().parent
if not user:
    page = st.Page(login_page, title="Log in", icon=":material/login:", default=True)
elif user["role"] == accounts.ROLE_STAFF:
    page = st.Page(here / "staff_screen.py", title="Agent work", icon=":material/support_agent:", default=True)
else:
    page = st.Page(here / "customer_screen.py", title="Chat with us", icon=":material/chat:", default=True)
current = st.navigation([page], position="hidden")

with st.sidebar:
    theme.sidebar_brand()
    if user:
        staff = user["role"] == accounts.ROLE_STAFF
        st.markdown(f"**{user['first_name']}**  \n{user['email']}")
        st.badge("Staff" if staff else "Customer", icon=":material/badge:" if staff else ":material/person:",
                 color="orange" if staff else "blue")
        if st.button("Log out", icon=":material/logout:", width="stretch"):
            log_out()
        if not staff:
            with st.expander("Delete my account"):
                st.caption("Removes your name, e-mail and password. Your orders are kept for accounting.")
                with st.form("delete_account", clear_on_submit=True):
                    confirm_pw = st.text_input("Type your password to confirm", type="password",
                                               help=words.SHOW_PASSWORD_TIP)
                    if st.form_submit_button("Delete my account", type="primary", width="stretch"):
                        try:
                            accounts.delete(user["email"], confirm_pw)
                            log_out(words.DELETED)
                        except accounts.AccountError as err:
                            st.error(str(err).replace("Wrong e-mail or password.",
                                                      "Wrong password. The account was not deleted."))
    st.divider()
    theme.safeguards(https=(st.context.url or "").startswith("https://"), signed_in=bool(user))

current.run()
