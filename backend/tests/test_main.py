"""Unit tests for the FastAPI backend of FIFA 2026 ArenaAssist.

This test suite covers REST endpoints including stadium status, fan/staff chat,
announcement generation, and alert simulation toggles. It mocks the external
Gemini AI helper to ensure fast, deterministic, offline execution.
"""

import sys
import os
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

# Adjust path to import backend modules directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app

client = TestClient(app)


def test_get_stadium_status():
    """Test retrieving live stadium metrics and status parameters."""
    response = client.get("/api/stadium/status")
    assert response.status_code == 200

    data = response.json()
    assert "avg_wait_minutes" in data
    assert "stadium_occupancy_percent" in data
    assert "gates" in data
    assert "transit_delays_minutes" in data
    assert "active_alerts" in data
    assert "sustainability_points" in data
    assert "timestamp" in data

    # Verify gates structure
    gates = data["gates"]
    for gate in ["Gate A", "Gate B", "Gate C", "Gate D"]:
        assert gate in gates
        assert "wait_time" in gates[gate]
        assert "flow_rate" in gates[gate]
        assert "status" in gates[gate]


@patch("main.ai_helper")
def test_chat_fan(mock_ai_helper):
    """Test fan AI assistant chatbot endpoint with mocked AI response."""
    # Mock the return value of get_fan_response
    mock_ai_helper.get_fan_response.return_value = "Mocked Fan Response"

    payload = {
        "user_query": "Where is the nearest water station?",
        "language": "English",
        "accessibility_mode": False
    }
    response = client.post("/api/chat/fan", json=payload)
    assert response.status_code == 200
    assert response.json() == {"response": "Mocked Fan Response"}

    # Assert mock helper called with right params
    mock_ai_helper.get_fan_response.assert_called_once_with(
        user_query="Where is the nearest water station?",
        language="English",
        accessibility_mode=False
    )


def test_chat_fan_validation_error():
    """Test validation constraints on fan chat endpoint (missing query)."""
    # Empty query payload should raise validation error (422 Unprocessable Entity)
    payload = {
        "language": "English",
        "accessibility_mode": False
    }
    response = client.post("/api/chat/fan", json=payload)
    assert response.status_code == 422


@patch("main.ai_helper")
def test_chat_staff(mock_ai_helper):
    """Test operations advisor chat endpoint with mocked response."""
    mock_ai_helper.get_staff_response.return_value = "Mocked Staff Response"

    payload = {
        "staff_query": "How to handle gate congestion?"
    }
    response = client.post("/api/chat/staff", json=payload)
    assert response.status_code == 200
    assert response.json() == {"response": "Mocked Staff Response"}

    # Validate it passed metric dictionary
    args, kwargs = mock_ai_helper.get_staff_response.call_args
    assert kwargs["staff_query"] == "How to handle gate congestion?"
    assert "gates" in kwargs["current_metrics"]
    assert "active_alerts" in kwargs


@patch("main.ai_helper")
def test_generate_announcement(mock_ai_helper):
    """Test multilingual announcement translation compiler endpoint."""
    mock_translations = {
        "Spanish": "Spanish Announcement",
        "French": "French Announcement"
    }
    mock_ai_helper.generate_multilingual_announcement.return_value = mock_translations

    payload = {
        "scenario": "Security Gate Delay",
        "raw_text": "Please use Gate D.",
        "target_languages": ["Spanish", "French"]
    }
    response = client.post("/api/announcements/generate", json=payload)
    assert response.status_code == 200
    assert response.json() == {"translations": mock_translations}

    mock_ai_helper.generate_multilingual_announcement.assert_called_once_with(
        scenario="Security Gate Delay",
        raw_text="Please use Gate D.",
        target_languages=["Spanish", "French"]
    )


def test_toggle_alert_lifecycle():
    """Test alert lifecycle (create -> verify existence -> clear -> verify)."""
    # 1. Create a simulated alert
    create_payload = {
        "title": "Test Congestion Alert",
        "severity": "high",
        "description": "Pedestrian buildup near test gate.",
        "action": "create"
    }
    response = client.post("/api/alerts/toggle", json=create_payload)
    assert response.status_code == 200
    data = response.json()
    assert "Test Congestion Alert" in data["message"]

    # Verify alert is now in active list
    status_resp = client.get("/api/stadium/status")
    status_data = status_resp.json()
    created_alert = [
        a for a in status_data["active_alerts"]
        if a["title"] == "Test Congestion Alert"
    ]
    assert len(created_alert) == 1
    alert_id = created_alert[0]["id"]
    assert created_alert[0]["severity"] == "high"

    # 2. Clear the alert
    clear_payload = {
        "title": "",
        "severity": "",
        "description": "",
        "action": "clear",
        "alert_id": alert_id
    }
    clear_response = client.post("/api/alerts/toggle", json=clear_payload)
    assert clear_response.status_code == 200

    # Verify alert is no longer in active list
    status_resp = client.get("/api/stadium/status")
    status_data = status_resp.json()
    remaining_alerts = [
        a for a in status_data["active_alerts"]
        if a["id"] == alert_id
    ]
    assert len(remaining_alerts) == 0


def test_toggle_alert_invalid_action():
    """Test simulated alert toggle with invalid actions."""
    payload = {
        "title": "Invalid Action Alert",
        "severity": "low",
        "description": "Test details.",
        "action": "invalid_action"
    }
    response = client.post("/api/alerts/toggle", json=payload)
    assert response.status_code == 400
    assert "Invalid action" in response.json()["detail"]


def test_get_index():
    """Test root index endpoint response (serves SPA index.html or fallback)."""
    response = client.get("/")
    assert response.status_code == 200
    # The content could be our fallback or the actual file, both are success.
    assert response.text.startswith("<")
