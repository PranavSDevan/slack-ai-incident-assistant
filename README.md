# Slack AI Incident Assistant & Ticket Automation

An AI-assisted IT incident triage MVP built with Python, FastAPI, an LLM tool-calling workflow, Slack Events API, SQLite, and ServiceNow REST API.

## Features

- Accepts incident messages through a REST endpoint and Slack Events API.
- Extracts title, summary, category, priority, impact, and urgency.
- Uses LLM function/tool calling for classification and recommended actions when `GROQ_API_KEY` is configured.
- Includes a local fallback analyzer so the project runs without an LLM key.
- Stores incidents in SQLite.
- Requires human confirmation before ticket creation.
- Creates real ServiceNow incidents when credentials are configured; otherwise creates clearly labelled demo tickets.
- Includes a small web dashboard and API documentation.

## Architecture

`Slack / Dashboard -> FastAPI -> Incident Agent -> SQLite -> Human confirmation -> ServiceNow API`

## Run locally

Python 3.10+ recommended.

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 for the dashboard and http://127.0.0.1:8000/docs for interactive API docs.

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

## Test the workflow

1. Open the dashboard.
2. Paste: `Production API is returning 500 errors. Users cannot log in. This started after the latest deployment.`
3. Click **Analyze incident**.
4. Review the classification and recommended actions.
5. Click **Confirm & create ServiceNow ticket**.
6. Without ServiceNow credentials, the app returns a `DEMO-...` ticket ID. This is a simulated ticket, not a real ServiceNow record.

You can also test the API in `/docs`:
- `POST /api/incidents` with `{"message":"Database connections are failing and checkout is unavailable."}`
- `GET /api/incidents`
- `POST /api/incidents/{id}/create-ticket`

## Enable LLM tool calling (optional)

Create a free Groq API key at https://console.groq.com/keys and add it to `.env`:
```env
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-20b
```
Restart the server. The response's `engine` field will show `groq-tool-calling` when successful, or `local-fallback` if the key is absent or the LLM request fails.

## Connect Slack (optional)

1. Create a Slack app at https://api.slack.com/apps.
2. Enable **Event Subscriptions** and subscribe to bot event `message.channels` (and `message.im` if desired).
3. Add bot scopes `channels:history`, `chat:write`, and `app_mentions:read` as needed.
4. Install the app to your workspace and copy the Bot User OAuth Token.
5. Copy the app's Signing Secret.
6. Put both in `.env` as `SLACK_BOT_TOKEN` and `SLACK_SIGNING_SECRET`.
7. Expose your local server using a secure HTTPS tunnel such as ngrok, then set the Slack Request URL to `https://YOUR-TUNNEL/slack/events`.
8. Complete Slack's URL verification. Invite the bot to the channel being tested.

The endpoint verifies Slack request signatures and ignores bot messages to avoid loops. For a public deployment, add rate limiting, stronger logging, and background processing.

## Connect ServiceNow (optional)

Use a ServiceNow developer instance or an instance where you have permission to create incidents. Add:
```env
SERVICENOW_INSTANCE=https://YOUR_INSTANCE.service-now.com
SERVICENOW_USERNAME=your_username
SERVICENOW_PASSWORD=your_password
```
The integration sends a POST request to `/api/now/table/incident`. Your account needs permission to create incident records. Never commit `.env` or credentials to GitHub.

## Project structure

```text
slack-ai-incident-assistant/
├── app/
│   ├── __init__.py
│   ├── agent.py
│   ├── db.py
│   ├── main.py
│   ├── servicenow.py
│   └── static/
│       └── index.html
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Notes and limitations

- This is a portfolio MVP, not a production incident-management system.
- The local analyzer is a deterministic fallback, not an LLM.
- The demo ticket mode does not contact ServiceNow.
- Slack Events API requires a publicly reachable HTTPS Request URL.
- Real ServiceNow field values and permissions can vary by instance.
- Human review is required; AI priority and recommendations should not be treated as authoritative.

## Future improvements

- Add role-based authentication and audit logs.
- Add retry queues and Slack response deduplication.
- Add tests and CI with GitHub Actions.
- Add incident deduplication and escalation policies.
