# GGD Nexus

**A hybrid desktop automation workspace by Goodgift Digital.**

GGD Nexus is a Windows-first desktop application built with Tauri v2, React + TypeScript, and a local Python FastAPI engine.

## Architecture
- `frontend/` — React + Vite user interface
- `backend/` — FastAPI engine, provider router, local persistence and safety gate
- `src-tauri/` — Tauri v2 native Windows shell
- `docs/` — build and security notes

## Prerequisites
- Windows 10/11, Node.js 20+, Python 3.11+, Rust stable and Tauri v2 Windows prerequisites
- Optional: Ollama with a compatible local model

## Backend
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8008 --reload
```

## Frontend
```powershell
cd frontend
npm install
npm run dev
```

## Safety
External messages, destructive file operations, web submissions, publishing, and shell execution require explicit human approval. Never commit API keys. Store secrets in Windows Credential Manager or another OS-backed secret store.

## Build status
Foundation scaffold. Cloud Gemini integration, full agent orchestration, browser automation, Windows computer control, scheduler UI, and signed installer are subsequent milestones.