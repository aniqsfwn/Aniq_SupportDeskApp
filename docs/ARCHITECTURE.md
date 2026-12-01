# Architecture

## System

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| F[Streamlit frontend<br>frontend/app.py]
    F --> D[desk.py<br>service layer]
    D --> H[harness.py<br>input checks, retries, cost]
    D --> G[graph.py<br>LangGraph agent]
    G -->|redacted text only| M[(OpenAI API<br>gpt-6-luna)]
    D --> DB[(PostgreSQL<br>users, cases, sign-in events)]
    F --> A[accounts.py<br>sign-in, roles]
    A --> DB
    D --> E[Gmail SMTP<br>gmail_tool.py]
    A --> E
```

## Folders and main files

| Path | What it does |
|---|---|
| `server.py` | Starts the website (port 8000) and the Streamlit support desk (port 8501) together; HTTPS when `certs/` has a certificate |
| `frontend/app.py` | Page setup, the shared log-in screen, routing by role, idle log-out |
| `frontend/customer_screen.py` | Customer chat and the list of their requests |
| `frontend/staff_screen.py` | Staff work page: Dashboard, Pending approval, Try a ticket |
| `frontend/words.py` | Text shown on screen |
| `frontend/theme.py` | Animated riverside look (CSS and SVG) |
| `frontend/website/` | Shop website with the Make One configurator; links to the support desk |
| `backend/desk.py` | Runs a request: checks, agent, then chat reply, e-mail, or wait for staff; staff decisions |
| `backend/graph.py` | The LangGraph agent |
| `backend/harness.py` | Input checks, prompt-injection check, retries, token and cost counting |
| `backend/quality.py` | Output checks on every answer and e-mail |
| `backend/redaction.py` | Removes personal data and swaps order/tracking numbers for codes (provided by the course) |
| `backend/accounts.py` | Sign-up, log-in, lock, password reset, delete, staff and seed accounts |
| `backend/cases.py` | Case log in PostgreSQL and the dashboard numbers |
| `backend/privacy.py` | Fingerprints, encryption, privacy notice, data clean-up |
| `backend/db.py`, `schema.sql` | Database connection and tables |
| `backend/manage.py` | Setup commands: keys, database, seed users, certificate, purge |
| `backend/tools.py` | Orders, policy search and phrase lists |
| `backend/data/` | Sample orders, the support policy, sample tickets |
| `evaluation/` | Test questions, `eval.py` and `report.py` (provided by the course) |

## Agent workflow

```mermaid
flowchart TD
    S([Customer message]) --> C{harness.check_input}
    C -->|empty, too long, nonsense| X([blocked: polite refusal])
    C --> R[redaction: hide names, e-mail, IC, phone,<br>card, address; ORDER_n / TRACKING_n codes]
    R --> T[triage<br>model call 1]
    R -.->|prompt injection| T0[triage skipped]
    T --> D{decide<br>rules, no model}
    T0 --> D
    D -->|chat| A[answer in chat<br>model call 2]
    D -->|auto| E[draft e-mail<br>model call 2]
    D -->|ack| K[draft acknowledgement<br>model call 2]
    D -->|staff| W[draft for staff<br>model call 2]
    D -->|staff, injection| N([no draft: staff writes it])
    A --> Q1{quality check}
    E --> Q2{quality check, retry once}
    K --> Q2
    Q1 -->|fails| F1([safe fallback text])
    Q1 --> O1([reply shown in chat])
    Q2 -->|fails twice| W
    Q2 -->|auto| O2([e-mail sent])
    Q2 -->|ack| O3([acknowledgement sent,<br>case open for staff follow-up])
    W --> O4([waits in Pending approval])
```

## Decision logic

Checked top to bottom; the first match wins.

| Situation | Route | What happens |
|---|---|---|
| Empty, over 2,000 characters, or nonsense | `blocked` | Refused; the model is not called |
| Prompt injection ("ignore all previous instructions", "abaikan semua arahan") | `staff` | The model is never called; staff write the reply |
| Lawyer, court, police or chargeback | `staff` | Draft for a person to approve |
| Refund with no matching order, above RM 100, parcel reported missing, not delivered yet, or past 30 days | `staff` | Draft for a person to approve |
| Refund of RM 100 or less, delivered, inside 30 days | `auto` | The agent e-mails the reply |
| Change of address, e-mail, phone or bank details | `staff` | A person must make the change |
| Complaint: not received, damaged or faulty item, or an angry customer | `ack` | An acknowledgement (no decision) is e-mailed at once; staff follow up |
| Everything else: order status, how-to, product questions | `chat` | Answered on screen, no e-mail |

## Harness

| Part | Where | What |
|---|---|---|
| Input limits | `harness.check_input` | Max 2,000 characters; empty and nonsense messages refused |
| HTML and scripts | `harness.clean` | `<script>` and `<style>` blocks and all tags removed |
| Prompt injection | `harness.INJECTION` | English and Bahasa Malaysia patterns; the model is not called |
| Privacy before the model | `redaction.py` | Names, e-mails, IC, phone, card, passport, addresses removed; own order and tracking numbers become codes; other people's order numbers removed |
| Retries | `harness.with_retry` | Each model call is tried twice, with a short wait |
| Output checks | `quality.py` | Sign-off present, no request for private data, no leftover codes, length limits, and no decision inside an acknowledgement |
| Fallbacks | `graph.py` | Failed chat answer: safe text. Failed e-mail draft: goes to staff |
| Cost | `harness.cost` | Tokens counted per run with LangChain's usage callback |

## Data

| Table | Holds | Protected by |
|---|---|---|
| `users` | E-mail fingerprint (HMAC-SHA256), encrypted e-mail, first name, scrypt password hash and salt, role, notice version and consent time, reset-link hash | Password never stored; e-mail encrypted (Fernet, key from `PRIVACY_KEY`) |
| `sign_in_events`, `locks` | Wrong passwords and reset requests, for the rate limits | Keyed by fingerprint only |
| `notices` | Each version of the privacy notice that people agreed to | |
| `cases` | One row per request: route, status, category, reasons, token counts | Customer e-mail, summary, message, draft and reply encrypted |

Keeping times (`python backend/manage.py purge`): sign-in events `LOG_DAYS` (90), closed cases `CASE_DAYS` (365).
Deleting an account removes the user row and blanks the e-mail on that person's cases.

## Security and privacy

- **One log-in screen** for customers and staff. `role` is `customer` (sign-up) or `emp` (only from `manage.py`). Staff land on the agent work page; customers on the chat.
- **Sign-in rules:** e-mail format check; passwords 8 to 64 characters with a show-password button; sign-up checks the database before sending a 6-digit code; 5 wrong passwords in 1 minute lock the e-mail for 15 minutes; reset links work once, expire after 30 minutes, at most 3 a day; deleting an account needs the password again.
- **Sessions:** log-out clears the whole session (the Back button shows nothing); 15 minutes idle logs out.
- **Transport:** HTTPS with a local certificate (`manage.py make-cert`).
- **PDPA 2010:** a privacy notice in English and Bahasa Malaysia is shown and agreed to at sign-up (section 7); only what is needed is collected (section 6); data sent to the model is redacted first and the overseas recipient is named in the notice (section 129); encryption and hashing (section 9); keeping times and purge (section 10); customers can delete their account.
- **The model never sees:** the customer's name or e-mail, real order or tracking numbers, IC, phone, card or passport numbers, or addresses. The evaluation checks this on every run.

## Design choices

- **Rules decide, the model writes.** Refund limits and legal threats are business rules, so they live in code (`route_for`). The model reads the message and writes the text. This keeps the risky decisions testable.
- **No graph interrupts.** Pending cases are stored in PostgreSQL instead of the LangGraph memory, so they survive a restart and any staff session can approve them.
- **Codes instead of numbers.** The model works with `ORDER_1` and `TRACKING_1`; real numbers are put back afterwards, so replies stay correct without the model seeing them.

What I would improve next: a larger test set written by someone else, a model-given `complaint` flag instead of phrase lists, staff accounts with two-factor sign-in, and moving the e-mail sending to a background job so a slow mail server never delays the chat.
