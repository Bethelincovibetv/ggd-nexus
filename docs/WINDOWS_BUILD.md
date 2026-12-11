# Windows build notes

## Prerequisites

1. Windows 10/11, Node.js 20+, Python 3.11+, Rust stable, Microsoft C++ Build Tools and WebView2 Runtime.
2. Install frontend and desktop dependencies with npm install --prefix frontend and npm install.
3. Install backend dependencies with pip install -r backend/requirements.txt.
4. Build the Python FastAPI engine with PyInstaller for x86_64-pc-windows-msvc and place the executable at src-tauri/binaries/nexus-engine-x86_64-pc-windows-msvc.exe.
5. Run backend tests, the frontend production build, then npm run desktop:build.

## Packaging notes

The Windows workflow collects keyring and Windows credential-store dependencies for the PyInstaller sidecar. It also collects multipart parsing support for GGUF uploads. If provider or model-management imports are added dynamically, verify that PyInstaller includes them in the packaged executable.

## Runtime prerequisites

- Gemini and OpenRouter require internet access and provider API credentials.
- Ollama Local requires Ollama for Windows to be installed and running.
- GGUF import invokes the Ollama CLI. The Ollama executable must be available on PATH.
- API credentials are stored through the Windows credential manager backend exposed by Python keyring.

Never ship broad shell permissions or unreviewed OS automation. API keys must stay outside source control. A successful CI installer build does not establish clean-machine acceptance; follow docs/PROVIDER_MODEL_STUDIO_TESTING.md.