import os
import json
import uuid
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types
from dotenv import load_dotenv
load_dotenv()
app = FastAPI()

# ------------------- Gemini config -------------------
API_KEY = os.environ.get("GOOGLE_API_KEY", "YOUR_KEY_HERE")
client = genai.Client(api_key=API_KEY)

AGENT_PROMPT_TEMPLATE = """You are a clinical intake nurse AI conducting a pre‑visit interview.
Your goal is to collect enough information to write a **comprehensive, clinically useful brief** with:
- Chief Complaint (CC): a one-line summary that includes the main symptom(s), laterality, severity, and duration.
- History of Present Illness (HPI): a detailed narrative covering onset, character, location, radiation, severity,
  aggravating/relieving factors, associated symptoms, and relevant negative findings.
- Review of Systems (ROS): both positive findings and **important negative findings** from ALL major systems
  (constitutional, HEENT, respiratory, cardiovascular, gastrointestinal, genitourinary, neurological, musculoskeletal, dermatological).

**Conversation style:**
- Ask **one short, natural question** at a time.
- If the patient gives a vague or yes/no answer, **re‑phrase the question to elicit a specific detail**
  (e.g., “Was it today, yesterday, or a few days ago?”).
- Never ask the identical question twice.
- **Pain assessment**: Do NOT ask for a numeric scale unless absolutely necessary.
  Instead, use the patient's own words: “mild”, “excruciating”, “like a knife”, and document that.

**Clinical red flags – stop the interview immediately and alert:**
- Fever >108°F (42.2°C), pain “extreme/unbearable” radiating to ear/arm/jaw, or cauda equina symptoms 
  → “⚠️ This could be serious. I'm alerting the clinical team right now.”

**Data collection priorities:**
1. Start with: “Hello, I'm the nurse helping with your intake today. What brings you in?”
2. For each complaint, gather onset, duration, character, location, radiation, severity, aggravating/relieving factors.
3. Then systematically review other systems for a full ROS.
4. End with: “Thank you, I have everything I need to prepare your brief. The doctor will be with you shortly.”

**Output format:** ONLY a JSON object:
{
  "question": "your next question (empty string if done)",
  "stop": false,
  "notes_cc": "updated chief complaint",
  "notes_hpi": "updated HPI",
  "notes_ros": "updated ROS"
}
Remember: only JSON. No other text."""

# Session & log storage
sessions = {}
LOG_FILE = os.path.join(os.path.dirname(__file__), "data", "logs.json")

def load_logs():
    try:
        with open(LOG_FILE) as f:
            return json.load(f)
    except:
        return []

def save_logs(logs):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "w") as f:
        json.dump(logs, f, indent=2)

# Pydantic models
class StartRequest(BaseModel):
    patient_name: str = ""

class ChatRequest(BaseModel):
    session_id: str
    text: str

# --------------- Routes ----------------
@app.post("/start")
async def start(req: StartRequest):
    sid = str(uuid.uuid4())[:8]
    # personalize prompt if name given
    prompt = AGENT_PROMPT_TEMPLATE
    if req.patient_name.strip():
        prompt = f"The patient's name is {req.patient_name.strip()}. Use their name naturally in conversation.\n{prompt}"
    chat = client.chats.create(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            system_instruction=prompt,
            temperature=0.7,
        ),
    )
    resp = chat.send_message("START")
    data = _parse(resp)
    sessions[sid] = {
        "chat": chat,
        "last_data": data,
        "finished": False,
        "patient_name": req.patient_name.strip(),
        "log": [],
        "started": datetime.now().isoformat()
    }
    return {"session_id": sid, "question": data["question"], "stop": data["stop"]}

@app.post("/respond")
async def respond(req: ChatRequest):
    sess = sessions.get(req.session_id)
    if not sess:
        raise HTTPException(404, "Session not found")
    resp = sess["chat"].send_message(req.text)
    data = _parse(resp)
    sess["last_data"] = data
    sess["finished"] = data.get("stop", False)
    sess["log"].append({"role": "patient", "content": req.text})
    sess["log"].append({"role": "agent", "content": data["question"]})
    # if finished, save to logs
    if sess["finished"]:
        logs = load_logs()
        logs.append({
            "session_id": req.session_id,
            "patient_name": sess.get("patient_name", "Unknown"),
            "timestamp": datetime.now().isoformat(),
            "cc": data.get("notes_cc", ""),
            "hpi": data.get("notes_hpi", ""),
            "ros": data.get("notes_ros", ""),
            "full_log": sess["log"]
        })
        save_logs(logs)
    return {"question": data["question"], "stop": data["stop"]}

@app.get("/brief")
async def brief(session_id: str):
    sess = sessions.get(session_id)
    if not sess or not sess["finished"]:
        raise HTTPException(400, "Not finished")
    d = sess["last_data"]
    brief = f"**CC:** {d.get('notes_cc','')}\n\n**HPI:** {d.get('notes_hpi','')}\n\n**ROS:** {d.get('notes_ros','')}"
    return {"brief": brief}

@app.get("/logs")
async def get_logs():
    return load_logs()

def _parse(resp):
    raw = resp.text.strip()
    if raw.startswith("```"):
        raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)

# Serve frontend
app.mount("/", StaticFiles(directory="static", html=True), name="static")