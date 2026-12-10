# Windows build notes

This is the first repository scaffold; a signed installer has not yet been produced.

1. Install Node.js 20+, Python 3.11+, Rust stable, Microsoft C++ Build Tools, and WebView2 Runtime.
2. Install the Tauri v2 CLI and frontend dependencies.
3. Build the Python FastAPI engine with PyInstaller for `x86_64-pc-windows-msvc` and place the executable at `src-tauri/binaries/nexus-engine-x86_64-pc-windows-msvc.exe`.
4. Wire Tauri's sidecar plugin permissions and engine lifecycle before enabling persistent background automation.
5. Run the frontend build, then `tauri build` from the configured frontend/Tauri workspace.

Never ship broad shell permissions or unreviewed OS automation. API keys must stay outside source control.
