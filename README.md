# 🏟️ FIFA 2026 ArenaAssist

> **GenAI-Enabled Stadium Operations & Fan Experience Platform**  
> Built for the FIFA World Cup 2026 — Powered by Google Gemini AI

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **Fan AI Companion** | Multilingual Gemini-powered chatbot for navigation, transit, and accessibility |
| 🗺️ **Interactive SVG Stadium Map** | Live gate congestion indicators with color-coded density alerts |
| ⏳ **Live Kickoff Countdown** | Real-time countdown timer ticking to match kickoff |
| ⚠️ **Incident Reporting** | Fans can submit hazard/medical/congestion reports directly to the Control Room |
| 🚨 **Staff Alarm Feed** | Live operations alert list with AI mitigation plan generation |
| 📢 **Multilingual Announcer** | GenAI-translated PA announcements in Spanish, French, Japanese, German |
| ♻️ **Eco-Score Tracker** | Gamified sustainability rewards for eco-friendly actions |
| ♿ **Full Accessibility Mode** | High contrast, large text, TTS voice output, step-free navigation paths |

---

## 🏗️ Tech Stack

- **Backend**: Python · FastAPI · Google GenAI (Gemini 2.5 Flash)
- **Frontend**: Vanilla HTML5 · CSS3 (Glassmorphism) · JavaScript (ES6+)
- **AI Provider**: Google Gemini API

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/fifa-2026-arenaassist.git
cd fifa-2026-arenaassist
```

### 2. Install Backend Dependencies
```bash
pip install -r backend/requirements.txt
```

### 3. Configure API Key (optional)
Set your Gemini API key as an environment variable:
```bash
set GEMINI_API_KEY=your_api_key_here   # Windows
```
> If not set, the app runs in smart offline simulation mode.

### 4. Run the Server
```bash
cd backend
uvicorn main:app --host localhost --port 8000
```

### 5. Open the App
Navigate to [http://localhost:8000/](http://localhost:8000/) in your browser.

### 6. Run the Test Suite
To verify the backend API logic and routing, run the automated test suite:
```bash
python -m pytest backend/tests/
```

---

## 📁 Project Structure

```
├── backend/
│   ├── main.py              # FastAPI server & REST endpoints
│   ├── gemini_helper.py     # Gemini API integration helper
│   ├── requirements.txt     # Python dependencies
│   └── tests/               # Automated unit tests
├── frontend/
│   ├── index.html           # Single-page application layout
│   ├── styles.css           # Glassmorphic premium UI theme
│   └── app.js               # Client logic & API polling
└── README.md
```

---

## 📄 License

MIT License — Free to use, modify, and distribute.
