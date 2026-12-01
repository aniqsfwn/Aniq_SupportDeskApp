# Riverside Gadgets support desk

A customer-support application for a small online gadget shop in Malaysia. Customers sign in and ask about their
orders in a chat. An AI agent built with LangGraph answers quick questions on screen, e-mails formal replies, and
sends anything risky (refunds above the limit, legal threats, account changes) to a staff member for approval.

**Contents:** [Objective](#objective) · [Functions](#functions) · [Limits](#limits) · [Tech stack](#tech-stack) ·
[Setup](#setup) · [Seed users](#seed-users) · [Evaluation](#evaluation) · [Model declaration](#model-declaration) ·
[Screenshots](#screenshots) · [Common errors](#common-errors) · [License](#license) ·
[Architecture and design](docs/ARCHITECTURE.md) · [Evaluation report](docs/EVAL_REPORT.md)

## Objective

Customers of an online shop ask the same things again and again: where is my parcel, can I return this, my item
arrived broken. Answering each one by hand is slow, but letting an AI answer everything is risky: it might promise a
refund the shop cannot give, or leak someone's personal data.

**Users:** shop customers (chat) and support staff (approvals and a work dashboard).

**A good result:** simple questions get a correct answer in seconds; complaints get an acknowledgement at once and a
person follows up; refunds above the agent's limit, legal threats and account changes are never sent without a
person approving them; and no personal data reaches the AI model.

## Functions

**Customers**
- Create an account (e-mail format check, password of 8 to 64 characters, a 6-digit code to the inbox, privacy
  notice in English and Bahasa Malaysia), log in, reset a forgotten password, and delete the account.
- Chat with the agent in English or Bahasa Malaysia about their own orders.
- See their recent requests and where each one stands.

**Staff** (same log-in screen; the account's role decides the page)
- **Dashboard:** jobs completed today, yesterday and in the past 7 days, and pending today, with a chart by type.
- **Pending approval:** read the request and the reasons, edit the draft e-mail, then approve and send, or reject
  and escalate to a team lead. Acknowledged complaints wait here for the follow-up.
- **Try a ticket:** run the agent on a sample ticket as a dry run (nothing is sent or stored).

## Limits

- It does not take payments, process refunds or change orders; it only answers and drafts e-mails.
- The orders are sample data in `backend/data/orders.json`, not a real shop database.
- Personal data typed in other forms than the patterns in `redaction.py` (for example an unusual way of writing a
  name) may not be removed. The privacy notice asks customers not to type such details.
- English and Bahasa Malaysia only. Complaint detection relies partly on phrase lists.
- Built and tested for local use. A real deployment needs a real certificate, a managed database and a proper
  e-mail service.

## Tech stack

| Tool | Version | Used for |
|---|---|---|
| Python | 3.13.18 | Language |
| PostgreSQL | 18.6 | Users, cases and sign-in records |
| Streamlit | 1.67.0 | Web interface (customer chat, staff pages) |
| LangGraph | 1.2.20 | The agent workflow |
| LangChain | 1.3.18 (langchain-core 1.7.7) | Model calls, structured output, token counting |
| langchain-openai | 1.7.4 | OpenAI model library |
| OpenAI gpt-6-luna | API model | Triage, chat answers, e-mail drafts |
| pydantic | 2.13.5 | Structured triage output |
| psycopg (binary) | 3.3.8 | PostgreSQL driver |
| cryptography | 50.0.2 | Fernet encryption of stored text; HTTPS certificate |
| hashlib / hmac (standard library) | Python 3.13.18 | scrypt password hashes, HMAC e-mail fingerprints |
| python-dotenv | 1.2.4 | Settings from `.env` |
| altair / pandas | 6.3.0 / 2.3.3 | Dashboard chart and tables |
| langfuse | 3.15.0 | Optional tracing |
| Gmail SMTP | - | Sending codes, reset links and replies |

## Setup

These steps are for Windows PowerShell; on macOS or Linux use `python3`, `source .venv/bin/activate` and `cp`.

**Install first:** [Python 3.13](https://www.python.org/downloads/) and
[PostgreSQL 18](https://www.postgresql.org/download/). Remember the password you give the `postgres` admin user
during the PostgreSQL install. You also need an OpenAI API key and a Gmail account with an app password.

1. Get the code:

```
git clone <this repository's URL> riverside-support-desk
```

```
cd riverside-support-desk
```

2. Create a virtual environment and install the packages:

```
python -m venv .venv
```

```
.venv\Scripts\activate
```

```
pip install -r requirements.txt
```

3. Create your settings file, then open `.env` in an editor:

```
copy .env.example .env
```

Fill in `.env` (every variable is explained inside it):
- `OPENAI_API_KEY`: create one at https://platform.openai.com/api-keys.
- `DB_PASSWORD`: make up a new password for the app's database user.
- `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD`: turn on 2-Step Verification in your Google account, then create an
  app password under Security > App passwords. Without Gmail you can set `DEMO_SHOW_CODES=1` to see codes on screen.
- `PRIVACY_CONTACT_PHONE` and `PRIVACY_CONTACT_EMAIL`: the contact shown in the privacy notice.

4. Create the privacy key and paste the printed line into `.env`:

```
python backend/manage.py new-key
```

5. Create the database user, database and tables (asks for the PostgreSQL admin password once, not saved):

```
python backend/manage.py setup-db
```

```
python backend/manage.py check-db
```

6. Create a local HTTPS certificate:

```
python backend/manage.py make-cert
```

7. Create the test accounts:

```
python backend/manage.py seed
```

8. Start the website and the support desk together:

```
python server.py
```

The website opens at **https://localhost:8000**. Its "Open the support desk" buttons go to the support desk at
**https://localhost:8501**, which starts at the same time. The browser warns once for each address because the
certificate is self-signed; choose to continue. Press `Ctrl+C` to stop both.

Other options: `python server.py --app-port 8502 --site-port 8001` (other ports), `--no-browser` (do not open a tab).

To add a real staff account later: `python backend/manage.py add-staff`.
To delete data past its keeping time: `python backend/manage.py purge`.

## Seed users

Created by `python backend/manage.py seed`. Running it again does no harm.

| Role | E-mail | Password | Notes |
|---|---|---|---|
| Customer | `customer@example.test` | `Customer-Test-2026` | Already verified; owns orders RG-1003 and RG-1006 |
| Staff | `staff@example.test` | `Staff-Test-2026` | Opens the agent work page |

> **Warning:** these accounts are for local testing only. Delete them before any real use.

Try as the customer: "Where is my parcel for order RG-1003?" (answered in the chat) or "I want a refund for order
RG-1003" (waits for staff, because RM 129 is above the agent's RM 100 limit). Then log in as staff to approve it.

## Evaluation

20 test questions with expected results are in [`evaluation/eval_questions.json`](evaluation/eval_questions.json):
refunds, legal threats, complaints, Bahasa Malaysia, personal data, another person's order, HTML and prompt
injection. Run with the real model:

```
python evaluation/eval.py --repeat 2
```

Without a key (checks the harness only): `python evaluation/eval.py --fake`.

Latest result with OpenAI gpt-6-luna on 2026-12-02 (full report: [docs/EVAL_REPORT.md](docs/EVAL_REPORT.md)):

| Measure | Result |
|---|---|
| Runs | 40 (20 questions, twice) |
| Accuracy | 40/40 (100%) |
| E-mailed when it should not be | 0 |
| Personal data that reached the model | 0 |
| Tokens in / out | 22,238 / 9,760 |
| Cost per run / per 1,000 requests | USD 0.000178 / USD 0.18 |
| Seconds per run, average / slowest | 3.94 / 8.23 |

The first run scored 19/20: a product question was mistaken for a complaint. The fix and the limits of this result
are explained in the [evaluation report](docs/EVAL_REPORT.md).

## Model declaration

| Item | Answer |
|---|---|
| Provider and exact model name | OpenAI, `gpt-6-luna` |
| Cloud API or local model | Cloud API |
| Where it is set | `.env`: `LLM_PROVIDER`, `LLM_MODEL`, `OPENAI_API_KEY`, optional `LLM_TEMPERATURE` |
| What it is used for | Up to 3 calls per message: (1) triage with structured output (category, urgency, sentiment, refund asked, summary); (2) the chat answer, or (3) the e-mail draft (full reply, acknowledgement or draft for staff), retried once if it fails the output check. Prompt injections and blocked messages make no call. |
| Settings changed from default | None for the model (default temperature; `LLM_TEMPERATURE` is empty). 60-second timeout, 2 attempts per call. |
| Price per 1M tokens (USD) | Input 0.10, output 0.50, checked on 2026-12-02 on OpenAI's model page |
| Why this model | Low cost (USD 0.18 per 1,000 requests in the evaluation), fast (under 4 seconds per run on average), and correct on all 20 test questions in English and Bahasa Malaysia. No other model was evaluated. |
| Data sent to it | The customer's message after redaction, the order facts with order and tracking numbers replaced by codes (`ORDER_1`, `TRACKING_1`), and the matching policy section |
| Hidden first | Customer name and e-mail, IC, phone, card and passport numbers, addresses, real order and tracking numbers, other customers' order numbers, HTML and scripts |
| How to switch | Set `LLM_PROVIDER` and `LLM_MODEL` to any model LangChain's `init_chat_model` supports (for example `google_genai` with `gemini-...`), install that provider's package and set its key, update the two price variables, and run the evaluation again |

## Screenshots

Test data only.

**Log in** (one screen for customers and staff)

![Log in page](docs/screenshots/login.png)

**Customer** (a chat reply with the tracking number; the request list on the right)

![Customer screen](docs/screenshots/customer.png)

**Staff** (a refund above the agent limit waiting for approval)

![Staff screen](docs/screenshots/staff.png)

## Common errors

| Error | Fix |
|---|---|
| `DB_PASSWORD is not set in .env` | Fill `DB_PASSWORD` in `.env`, then run `setup-db` |
| `connection refused` / `No connection` | Start PostgreSQL (Windows: Services > postgresql-x64-18 > Start) and check `DB_HOST` and `DB_PORT` |
| `password authentication failed` | The password in `.env` differs from the database user's. Change `DB_PASSWORD` or reset the user's password in pgAdmin |
| `PRIVACY_KEY is not set` | Run `python backend/manage.py new-key` and paste the line into `.env` |
| `Gmail refused the sign-in` | Use a Google app password, not your normal password |
| `Could not send the code` | Gmail is not set up: fix it, or set `DEMO_SHOW_CODES=1` for local testing |
| `Set LLM_PROVIDER, LLM_MODEL in .env` | Fill both in `.env` |
| A model error mentioning `temperature` | Leave `LLM_TEMPERATURE` empty: some models accept only their default |
| Browser says the connection is not private | Expected with the self-signed certificate; continue to the site |
| `Port 8501 is not available` | Stop the other app, or start on another port: `python server.py --app-port 8502` |
| `Port 8000 is already in use` | Stop the other program, or use `python server.py --site-port 8001` |
| `Too many wrong attempts` | The e-mail is locked for 15 minutes after 5 wrong passwords; wait, or use Forgot password |

## License

[MIT License](LICENSE), Copyright (c) 2026 Aniq Safwan.

**Credits**
- `backend/redaction.py` and the `evaluation/` folder were provided by the course and are used unchanged.
- The website in `frontend/website/` loads [GSAP](https://gsap.com) (free GreenSock standard
  license), [Lenis](https://github.com/darkroomengineering/lenis) (MIT) and Google Fonts (Unbounded, Instrument
  Sans, JetBrains Mono; SIL Open Font License) from public CDNs.
- All orders, names and e-mail addresses in `backend/data/` are fictional test data.
