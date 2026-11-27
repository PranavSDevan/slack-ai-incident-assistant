import os
import requests
import uuid

def create_ticket(incident):
    """Create a real ServiceNow incident when configured; otherwise create a demo ticket."""
    instance = os.getenv("SERVICENOW_INSTANCE", "").rstrip("/")
    username = os.getenv("SERVICENOW_USERNAME")
    password = os.getenv("SERVICENOW_PASSWORD")

    if not (instance and username and password):
        return {
            "ticket_id": f"DEMO-{uuid.uuid4().hex[:8].upper()}",
            "mode": "demo",
            "message": "Demo ticket created locally. Add ServiceNow credentials to create a real ticket."
        }

    url = f"{instance}/api/now/table/incident"
    payload = {
        "short_description": incident["title"],
        "description": incident["summary"] + "\n\nOriginal message: " + incident["message"],
        "category": "software",
        "impact": {"HIGH": "1", "MEDIUM": "2", "LOW": "3"}.get(incident["impact"], "2"),
        "urgency": {"HIGH": "1", "MEDIUM": "2", "LOW": "3"}.get(incident["urgency"], "2")
    }
    response = requests.post(url, json=payload, auth=(username, password),
                             headers={"Accept": "application/json"}, timeout=20)
    response.raise_for_status()
    result = response.json()["result"]
    return {"ticket_id": result.get("number", result.get("sys_id")),
            "mode": "servicenow", "message": "ServiceNow incident created."}
