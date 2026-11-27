import os
import json
from openai import OpenAI

def local_analysis(message: str):
    text = message.lower()
    if any(w in text for w in ["down", "outage", "cannot login", "can't login", "unavailable", "500 error", "not working"]):
        priority, impact, urgency = "P1", "HIGH", "HIGH"
    elif any(w in text for w in ["slow", "latency", "delayed", "degraded"]):
        priority, impact, urgency = "P2", "MEDIUM", "MEDIUM"
    else:
        priority, impact, urgency = "P3", "LOW", "MEDIUM"
    if any(w in text for w in ["database", "sql", "query"]):
        category = "Database"
    elif any(w in text for w in ["network", "dns", "connection", "latency"]):
        category = "Network"
    elif any(w in text for w in ["login", "auth", "password", "token"]):
        category = "Authentication"
    else:
        category = "Application"
    return {
        "title": message.strip().replace("\\n", " ")[:75],
        "summary": f"Incident reported: {message.strip()}",
        "category": category, "priority": priority, "impact": impact, "urgency": urgency,
        "recommendations": [
            "Acknowledge the incident and identify an owner.",
            "Check application logs and recent deployments for related errors.",
            "Update the incident channel with findings and the next update time."
        ]
    }

def analyze_incident(message: str):
    """Uses Groq's free-tier API with OpenAI-compatible function calling; falls back locally."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return local_analysis(message), "local-fallback"
    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    classify_tool = {
        "type": "function",
        "function": {
            "name": "classify_incident",
            "description": "Extract and classify the IT incident.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"}, "summary": {"type": "string"},
                    "category": {"type": "string", "enum": ["Application", "Database", "Network", "Authentication", "Infrastructure", "Security", "Other"]},
                    "priority": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
                    "impact": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
                    "urgency": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]}
                },
                "required": ["title", "summary", "category", "priority", "impact", "urgency"]
            }
        }
    }
    recommend_tool = {
        "type": "function",
        "function": {
            "name": "recommend_actions",
            "description": "Suggest three safe first-response actions.",
            "parameters": {
                "type": "object",
                "properties": {"recommendations": {"type": "array", "items": {"type": "string"}}},
                "required": ["recommendations"]
            }
        }
    }
    try:
        system = "You are an IT incident triage assistant. Extract only information supported by the report. Do not claim a root cause is confirmed unless the message proves it."
        classified = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": message}],
            tools=[classify_tool],
            tool_choice={"type": "function", "function": {"name": "classify_incident"}}
        )
        classification = json.loads(classified.choices[0].message.tool_calls[0].function.arguments)
        recommended = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": "Incident report:\\n" + message + "\\nSuggest exactly three safe first-response actions."}],
            tools=[recommend_tool],
            tool_choice={"type": "function", "function": {"name": "recommend_actions"}}
        )
        actions = json.loads(recommended.choices[0].message.tool_calls[0].function.arguments)
        classification["recommendations"] = actions.get("recommendations", local_analysis(message)["recommendations"])
        return classification, "groq-tool-calling"
    except Exception as e:
        print("GROQ API ERROR:", repr(e))
        return local_analysis(message), "local-fallback"
