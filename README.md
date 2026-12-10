# GGD Nexus

**A hybrid desktop AI workspace by Goodgift Digital.**

GGD Nexus is a Windows-first desktop application built with Tauri v2, React + TypeScript, and a local Python FastAPI engine.

## Current capabilities

- Desktop shell with a local FastAPI sidecar.
- AI chat through Gemini Cloud or Ollama Local.
- Automatic provider selection: Gemini is preferred when configured; otherwise Nexus checks for a running Ollama instance.
- Persistent local conversations stored in SQLite and available after restarting the app.
- Recent conversation context is included in follow-up requests.
- Provider credentials stay in the local engine environment; they are not sent to the React UI.
- Clear provider setup and connection errors.

## Architecture

- `frontend/` — React + Vite user interface and conversation workspace.
- `backend/` — FastAPI engine, Gemini/Ollama provider adapters, local persistence and safety gate.
- `src-tauri/` — Tauri v2 native Windows shell and packaged sidecar.
- `docs/` — build and security notes.

## Configure an AI provider

### Gemini Cloud

Set the API key in the environment used to launch the local engine. Never put it in frontend code or commit a real key.

```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
$env:GEMINI_MODEL="gemini-2.5-flash"
```

### Ollama Local

Install and start Ollama, then pull the configured model:

```powershell
ollama pull qwen2.5-coder
```

Optional environment settings are documented in `backend/.env.example`.

## Development

Prerequisites: Windows 10/11, Node.js 20+, Python 3.11+, Rust stable and Tauri v2 Windows prerequisites.

Backend:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8008 --reload
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Backend tests:

```powershell
cd backend
python -m unittest discover -s tests -v
```

## Safety and roadmap

External messages, destructive file operations, web submissions, publishing, and shell execution require explicit human approval. The current release provides AI conversation only; it does not claim to execute desktop actions yet.

Next milestones: approved task execution, browser/computer automation, document workflows, scheduling, tray/background worker, and signed installer/update operations. These will be added as separately tested capabilities.
