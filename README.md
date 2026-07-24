# Multi-Agent Manager

A supervisor-based multi-agent system built with LangChain/LangGraph that orchestrates specialized sub-agents for **Calendar**, **Email**, and **Task (Jira)** management — with built-in **human-in-the-loop approvals** for sensitive actions and a **Streamlit UI** for testing conversation flows.

A top-level **Supervisor Agent** interprets natural-language requests, routes work to the right domain agent (via tool-calling), and returns a consolidated response to the user.

---

## Architecture

```
User ──▶ Supervisor Agent ──▶ schedule_event ──▶ Calendar Agent ──▶ Calendar Tools
                            │
                            ├──▶ manage_email  ──▶ Email Agent    ──▶ Email Tools
                            │
                            └──▶ manage_tasks   ──▶ Jira Agent     ──▶ Tasks Tools
```

Each domain agent is invoked as a **tool** from the supervisor (see `wrappers/subagent_tools.py`). Every sub-agent call is passed the original user message plus a scoped sub-request, so it has full conversational context without needing the entire message history.

Sensitive write-actions (creating events, sending emails, creating Jira issues) are intercepted by `HumanInTheLoopMiddleware` and require explicit human approval before execution.

---

## Features

### 📅 Calendar Agent
- Google Calendar integration (create, view, and manage events)
- Google Meet link generation for scheduled events
- Natural-language date/time parsing and availability checks

### 📧 Email Agent
- SMTP/IMAP-based email operations
- Send and receive email
- Filter and search mailbox content

### ✅ Tasks Agent (Jira)
- Create issues and add comments
- List/filter issues by type, assignee, status, etc.
- General Jira issue management

### 🛑 Human-in-the-Loop Approvals
Every irreversible or outbound action is gated behind an approval step before it executes:

| Domain   | Action(s) requiring approval                                                   |
|----------|----------------------------------------------------------------------------------|
| Calendar | `create_calendar_event`, `create_google_calendar_event`, `create_google_meet_event` |
| Email    | `send_email`                                                                      |
| Tasks    | `create_issue`                                                                    |

Approval logic lives in `middleware/approvals.py` and is implemented with `langchain.agents.middleware.HumanInTheLoopMiddleware`.

### 🧪 Streamlit Test UI
`UI/streamlit_app.py` provides a simple chat interface to exercise the supervisor and sub-agents end-to-end, including stepping through approval interrupts, without needing a separate frontend.

---

## Project Structure

```
.
├── agents/
│   ├── __init__.py
│   ├── calendar_agent.py       # Calendar domain agent
│   ├── email_agent.py          # Email domain agent
│   ├── supervisor.py           # Top-level supervisor/orchestrator agent
│   └── tasks_agent.py          # Jira/task domain agent
│
├── config/                     # Configuration (settings, env loading, constants)
│
├── middleware/
│   ├── __init__.py
│   └── approvals.py            # HumanInTheLoopMiddleware definitions
│
├── prompts/                    # System/agent prompt templates
│
├── tests/                      # Unit / integration tests
│
├── tools/
│   ├── __init__.py
│   ├── calendar_tools.py       # Google Calendar / Meet tool implementations
│   ├── email_tools.py          # SMTP/IMAP tool implementations
│   ├── helpers.py              # Shared helper utilities
│   └── tasks_tools.py          # Jira tool implementations
│
├── UI/
│   ├── google_credentials.json # Google OAuth client credentials (not committed)
│   ├── streamlit_app.py        # Streamlit chat UI for testing
│   └── token.json              # Cached Google OAuth token (not committed)
│
├── wrappers/
│   ├── __init__.py
│   └── subagent_tools.py       # Tool wrappers exposing each sub-agent to the supervisor
│
├── .env                        # Local environment variables (not committed)
├── .env.example                # Example environment variable template
├── .gitignore
├── LICENSE
├── main.py                     # Entry point
└── requirements.txt
```

---

## Prerequisites

- Python 3.10+
- A Google Cloud project with the **Calendar API** enabled and OAuth credentials (`google_credentials.json`)
- An email account with SMTP/IMAP access (or app password, if using Gmail)
- A Jira instance with an API token
- Any LLM provider API key for the underlying LangChain models

---

## Setup

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd <repo-directory>
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   Then fill in `.env` with your credentials, for example:
   ```env
   # LLM
   ANTHROPIC_API_KEY=your_anthropic_api_key

   # Email
   SMTP_HOST=smtp.example.com
   SMTP_PORT=587
   IMAP_HOST=imap.example.com
   EMAIL_ADDRESS=you@example.com
   EMAIL_PASSWORD=your_app_password

   # Jira
   JIRA_URL=https://your-domain.atlassian.net
   JIRA_EMAIL=you@example.com
   JIRA_API_TOKEN=your_jira_api_token

   # Google Calendar
   GOOGLE_CREDENTIALS_PATH=UI/google_credentials.json
   GOOGLE_TOKEN_PATH=UI/token.json
   ```

4. **Set up Google OAuth**
   - Place your downloaded OAuth client secret as `UI/google_credentials.json`.
   - On first run, a browser window will prompt you to authenticate; a `token.json` will be cached for subsequent runs.

---

## Usage

### Run via CLI / entry point
```bash
python main.py
```

### Run the Streamlit test UI
```bash
streamlit run UI/streamlit_app.py
```
This opens a chat window where you can converse with the supervisor agent, watch it route requests to the calendar, email, or tasks agents, and approve or reject pending actions (e.g., sending an email, creating a calendar event, or creating a Jira issue).

---

## How Human-in-the-Loop Approvals Work

Sub-agent tools that perform write/side-effect operations are wrapped with `HumanInTheLoopMiddleware`, defined in `middleware/approvals.py`:

```python
from langchain.agents.middleware import HumanInTheLoopMiddleware

calendar_approval = HumanInTheLoopMiddleware(
    interrupt_on={
        "create_calendar_event": True,
        "create_google_calendar_event": True,
        "create_google_meet_event": True,
    },
    description_prefix="Calendar event pending approval",
)

email_approval = HumanInTheLoopMiddleware(
    interrupt_on={"send_email": True},
    description_prefix="Outbound email pending approval",
)

tasks_approval = HumanInTheLoopMiddleware(
    interrupt_on={"create_issue": True},
    description_prefix="Jira Tasks creation pending approval",
)
```

When a matching tool call is about to run, execution pauses (an interrupt is raised) and the pending action — along with a human-readable description — is surfaced to the user (e.g., in the Streamlit UI) for approval, edit, or rejection before it proceeds.

---

## How Supervisor → Sub-Agent Routing Works

The supervisor exposes each domain agent as a callable tool (see `wrappers/subagent_tools.py`). Each wrapper:

1. Pulls the original human message from the conversation state.
2. Combines it with the specific sub-request the supervisor wants handled.
3. Invokes the relevant sub-agent (`calendar_agent`, `email_agent`, or `jira_agent`) with that combined prompt, preserving thread/session context via `runtime.config`.
4. Returns the sub-agent's final response back to the supervisor to incorporate into its reply.

Example tools exposed to the supervisor:
- `schedule_event(request)` → routes to the **Calendar Agent**
- `manage_email(request)` → routes to the **Email Agent**
- `manage_tasks(request)` → routes to the **Jira/Tasks Agent**

---

## Testing

```bash
pytest tests/
```

---

## Security Notes

- Never commit `.env`, `google_credentials.json`, or `token.json` — these are already excluded via `.gitignore`.
- Rotate Jira API tokens and email app passwords periodically.
- Review the human-in-the-loop approval prompts carefully before approving any outbound email, calendar event, or Jira issue creation.

---

## License

See [LICENSE](./LICENSE) for details.