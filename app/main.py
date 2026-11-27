import os, hashlib, hmac, json, time
import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from app.db import init_db, save_incident, get_incident, list_incidents, mark_ticket
from app.agent import analyze_incident
from app.servicenow import create_ticket

load_dotenv()
app = FastAPI(title="Slack AI Incident Assistant", version="1.0.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

class IncidentInput(BaseModel):
    message: str = Field(min_length=5, max_length=5000)

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def home():
    return FileResponse("app/static/index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Slack AI Incident Assistant"}

def process_message(message):
    analysis, engine = analyze_incident(message)
    analysis["message"] = message
    incident_id = save_incident(analysis)
    return {"id": incident_id, **analysis, "engine": engine, "status": "ANALYZED"}

@app.post("/api/incidents")
def analyze(payload: IncidentInput):
    return process_message(payload.message)

@app.get("/api/incidents")
def incidents():
    return list_incidents()

@app.get("/api/incidents/{incident_id}")
def incident_detail(incident_id: int):
    item = get_incident(incident_id)
    if not item:
        raise HTTPException(404, "Incident not found")
    item["recommendations"] = item["recommendations"].splitlines()
    return item

@app.post("/api/incidents/{incident_id}/create-ticket")
def ticket(incident_id: int):
    item = get_incident(incident_id)
    if not item:
        raise HTTPException(404, "Incident not found")
    if item["ticket_id"]:
        return {"ticket_id": item["ticket_id"], "message": "Ticket already exists."}
    try:
        result = create_ticket(item)
        mark_ticket(incident_id, result["ticket_id"])
        return result
    except requests.RequestException as exc:
        raise HTTPException(502, f"ServiceNow request failed: {exc}")
    except Exception as exc:
        raise HTTPException(500, f"Ticket creation failed: {exc}")

def verify_slack_request(body: bytes, timestamp: str, signature: str):
    secret = os.getenv("SLACK_SIGNING_SECRET")
    if not secret:
        return False
    if abs(time.time() - int(timestamp)) > 60 * 5:
        return False
    base = b"v0:" + timestamp.encode() + b":" + body
    digest = "v0=" + hmac.new(secret.encode(), base, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, signature)


@app.post("/slack/events")
async def slack_events(request: Request):
    body = await request.body()
    data = json.loads(body or b"{}")

    # Handle Slack URL verification
    if data.get("type") == "url_verification":
        return {"challenge": data.get("challenge")}

    # Verify signatures for all normal Slack events
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")

    if not verify_slack_request(body, timestamp, signature):
        raise HTTPException(401, "Invalid Slack signature.")

    event = data.get("event", {})

    if event.get("type") == "message" and not event.get("bot_id") and not event.get("subtype"):
        message = event.get("text", "")
        channel = event.get("channel")

        if message and channel:
            result = process_message(message)
            token = os.getenv("SLACK_BOT_TOKEN")

            if token:
                text = (
                    f"*Incident #{result['id']} analyzed*\n"
                    f"*Priority:* {result['priority']} | *Category:* {result['category']}\n"
                    f"*Summary:* {result['summary']}\n"
                    "Use the dashboard to review and confirm ticket creation."
                )

                requests.post(
                    "https://slack.com/api/chat.postMessage",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"channel": channel, "text": text},
                    timeout=10
                )

    return {"ok": True}

