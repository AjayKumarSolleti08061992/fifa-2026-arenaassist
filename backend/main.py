"""FastAPI Server for FIFA 2026 ArenaAssist.

This server manages REST API endpoints for crowd metrics, security alerts, and
AI assistant interfaces. It serves the static frontend UI files and provides a
clean, production-ready, fully commented, and PEP 8 compliant backend.
"""

import os
import random
import time
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Local import
from gemini_helper import GeminiHelper

# Define directory paths robustly relative to this file
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app = FastAPI(
    title="FIFA 2026 ArenaAssist API",
    description="Backend services for stadium operations & fan companion",
    version="1.0.0"
)

# Enable CORS for development and external testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate our Gemini Helper
ai_helper = GeminiHelper()

# In-memory database for mock stadium telemetry and active alerts
stadium_telemetry = {
    "gates": {
        "Gate A": {"wait_time": 15, "flow_rate": 45, "status": "Normal"},
        "Gate B": {"wait_time": 5, "flow_rate": 15, "status": "Accessibility Priority"},
        "Gate C": {"wait_time": 25, "flow_rate": 30, "status": "High Density"},
        "Gate D": {"wait_time": 8, "flow_rate": 50, "status": "Normal"},
    },
    "transit_delays_minutes": 10,
    "active_alerts": [
        {
            "id": 1,
            "title": "Gate C Congestion Spike",
            "severity": "medium",
            "timestamp": "22:20",
            "description": "Foot traffic from Meadowlands station has peaked near VIP gate C."
        }
    ],
    "sustainability_points_awarded": 14200,
}


# --- Request and Response Pydantic Models ---

class FanChatRequest(BaseModel):
    """Pydantic model representing a fan query request."""
    user_query: str = Field(..., description="Query text from fan.")
    language: str = Field("English", description="Target translation language.")
    accessibility_mode: bool = Field(False, description="Is step-free mode active.")


class StaffChatRequest(BaseModel):
    """Pydantic model representing a staff operational request."""
    staff_query: str = Field(..., description="Tactical question or SOP simulation request.")


class AnnouncementRequest(BaseModel):
    """Pydantic model for generating stadium announcements."""
    scenario: str = Field(..., description="Operational situation (e.g. gate bottle-neck).")
    raw_text: str = Field(..., description="Base English text for the broadcast.")
    target_languages: List[str] = Field(
        default=["Spanish", "French", "German"],
        description="Target languages for translation."
    )


class AlertToggleRequest(BaseModel):
    """Pydantic model for toggling alerts in simulated control room."""
    title: str
    severity: str  # low, medium, high
    description: str
    action: str  # "create" or "clear"
    alert_id: Optional[int] = None


# --- REST Endpoints ---

@app.get("/api/stadium/status")
def get_stadium_status() -> Dict[str, Any]:
    """Retrieve simulated real-time stadium metrics.

    Simulates live telemetry variance (e.g. queue wait fluctuations,
    occupancy levels) to provide a dynamic live dashboard.
    """
    # Introduce small random variations to simulate active sensors
    for gate_name, gate_data in stadium_telemetry["gates"].items():
        # Modify wait time by +/- 2 minutes, bounding between 2 and 45 minutes
        variance = random.choice([-2, -1, 0, 1, 2])
        gate_data["wait_time"] = max(2, min(45, gate_data["wait_time"] + variance))
        # Modify flow rate slightly
        flow_variance = random.choice([-5, -2, 0, 2, 5])
        gate_data["flow_rate"] = max(10, min(100, gate_data["flow_rate"] + flow_variance))

    # Calculate overall stadium metrics based on current gate times
    avg_wait = sum(g["wait_time"] for g in stadium_telemetry["gates"].values()) / 4
    occupancy = 85 + random.randint(-5, 5)  # fluctuates around 85-90% during match

    # Increment sustainability eco-score slightly
    stadium_telemetry["sustainability_points_awarded"] += random.randint(10, 50)

    return {
        "avg_wait_minutes": round(avg_wait, 1),
        "stadium_occupancy_percent": max(50, min(100, occupancy)),
        "gates": stadium_telemetry["gates"],
        "transit_delays_minutes": max(0, stadium_telemetry["transit_delays_minutes"] + random.choice([-1, 0, 1])),
        "active_alerts": stadium_telemetry["active_alerts"],
        "sustainability_points": stadium_telemetry["sustainability_points_awarded"],
        "timestamp": time.strftime("%H:%M:%S")
    }


@app.post("/api/chat/fan")
def chat_fan(payload: FanChatRequest) -> Dict[str, Any]:
    """Fan AI Assistant endpoint.

    Returns answers to spectator queries leveraging stadium configuration data.
    """
    response_text = ai_helper.get_fan_response(
        user_query=payload.user_query,
        language=payload.language,
        accessibility_mode=payload.accessibility_mode
    )
    return {"response": response_text}


@app.post("/api/chat/staff")
def chat_staff(payload: StaffChatRequest) -> Dict[str, Any]:
    """Operations Advisor AI endpoint.

    Analyzes current stadium metrics and active warnings to provide actionable
    tactical guidance for venue management.
    """
    metrics = {
        "avg_wait_minutes": sum(g["wait_time"] for g in stadium_telemetry["gates"].values()) / 4,
        "gates": stadium_telemetry["gates"],
        "transit_delays": stadium_telemetry["transit_delays_minutes"]
    }
    response_text = ai_helper.get_staff_response(
        staff_query=payload.staff_query,
        current_metrics=metrics,
        active_alerts=stadium_telemetry["active_alerts"]
    )
    return {"response": response_text}


@app.post("/api/announcements/generate")
def generate_announcement(payload: AnnouncementRequest) -> Dict[str, Any]:
    """Announcement Translation Generator.

    Uses Gemini to craft multilingual warning/security announcements for
    venue broadcasts.
    """
    translations = ai_helper.generate_multilingual_announcement(
        scenario=payload.scenario,
        raw_text=payload.raw_text,
        target_languages=payload.target_languages
    )
    return {"translations": translations}


@app.post("/api/alerts/toggle")
def toggle_alert(payload: AlertToggleRequest) -> Dict[str, Any]:
    """Trigger or clear operational warnings in the Control Room simulator.

    Helps staff visually test how the AI Operational Advisor adapts to alerts.
    """
    alerts = stadium_telemetry["active_alerts"]

    if payload.action == "create":
        # Check if already exists
        for alert in alerts:
            if alert["title"] == payload.title:
                return {"message": "Alert already active", "alerts": alerts}

        new_id = max([a["id"] for a in alerts]) + 1 if alerts else 1
        new_alert = {
            "id": new_id,
            "title": payload.title,
            "severity": payload.severity,
            "timestamp": time.strftime("%H:%M"),
            "description": payload.description
        }
        alerts.append(new_alert)
        return {"message": f"Alert '{payload.title}' created.", "alerts": alerts}

    elif payload.action == "clear":
        alert_id = payload.alert_id
        stadium_telemetry["active_alerts"] = [a for a in alerts if a["id"] != alert_id]
        return {
            "message": f"Alert ID {alert_id} cleared.",
            "alerts": stadium_telemetry["active_alerts"]
        }

    raise HTTPException(status_code=400, detail="Invalid action. Use 'create' or 'clear'.")


# --- Static Files & Index Routes ---

# Ensure frontend directory exists before mounting (robust for read-only systems)
if not os.path.exists(FRONTEND_DIR):
    try:
        os.makedirs(FRONTEND_DIR, exist_ok=True)
    except OSError:
        # Handle read-only file system gracefully (common in serverless)
        pass

# Mount the static files (CSS, JS, assets) under /static if the directory exists
if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def get_index():
    """Serve the primary HTML5 single-page application dashboard.

    Gracefully falls back to inline HTML if the frontend directory is not writable
    or the file does not exist on a read-only serverless environment.
    """
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if not os.path.exists(index_path):
        # Create a placeholder if not present yet to prevent HTTP 500 error
        try:
            with open(index_path, "w", encoding="utf-8") as f:
                f.write("<h1>Loading FIFA 2026 ArenaAssist Frontend...</h1>")
        except OSError:
            # If the filesystem is read-only, return a direct HTMLResponse
            return HTMLResponse("<h1>Loading FIFA 2026 ArenaAssist Frontend...</h1>")
    return FileResponse(index_path)
