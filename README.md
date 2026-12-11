# GGD Nexus

**A local-first desktop AI workspace by Goodgift Digital.**

GGD Nexus uses a Tauri v2 desktop shell, React + TypeScript interface, FastAPI local engine and SQLite storage.

## Current capabilities

- Gemini, OpenRouter, Ollama Local and custom OpenAI-compatible provider configuration.
- Provider connection tests and model discovery where supported by each provider.
- Secure API credential storage through the operating-system credential store.
- Explicit provider and model selection for chat, with the actual provider/model shown on replies.
- Persistent local conversations stored in SQLite.
- Ollama installed-model discovery, model downloads with progress/cancellation, GGUF import and model removal.
- GGUF imports are copied into Nexus-managed storage and registered with Ollama using a generated Modelfile.

Nexus is an AI workspace, not an unrestricted autonomous computer operator. File, shell, messaging, publishing and other consequential tool execution must be implemented separately with permission controls.

## Privacy and provider behavior

- Gemini, OpenRouter and remote custom endpoints receive the prompts sent to them. Their requests leave the computer and are subject to the provider's terms and privacy practices.
- Ollama requests remain local when Ollama is configured to a loopback address such as http://127.0.0.1:11434.
- API keys are stored in Windows Credential Manager through Python keyring. They are not returned by provider-list APIs or stored in SQLite.
- Custom remote endpoints must use HTTPS. Plain HTTP is permitted only for localhost endpoints.
- Model capabilities differ. Vision, tool calling, context size and other features must be checked for the selected model; Nexus does not assume universal support.

## Configure providers

Open AI Settings in Nexus and choose Gemini, OpenRouter, Ollama Local or Custom OpenAI-compatible.

### Gemini

Create an API key in Google AI Studio. Save it in AI Settings, discover available models, select one and test the connection.

### OpenRouter

Create an OpenRouter API key. Nexus uses https://openrouter.ai/api/v1 by default. Save the key, discover model IDs, select the exact model ID and test the connection.

### Custom OpenAI-compatible provider

Enter the provider API base URL and exact model ID. Use HTTPS for remote services; localhost HTTP endpoints are supported for local services.

### Ollama Local

Install and start Ollama for Windows. Nexus checks the local Ollama service and lists installed models. In Model Studio, enter an Ollama model tag to download it, then select it for chat. Downloads require confirmation and show progress; they are not started automatically.

To import a GGUF file, enter the model tag, select the GGUF file and confirm the copy. Nexus stores a managed copy and runs ollama create with a generated Modelfile. The original GGUF file is not deleted. This requires enough free disk space for an additional copy.

Model downloads and imports run only while the Nexus engine is open. Active operation status is currently held in memory and is not resumed automatically after an application restart.

## Development

Prerequisites: Windows 10/11, Node.js 20+, Python 3.11+, Rust stable and Tauri v2 Windows prerequisites.

Backend: create a Python 3.11 virtual environment in backend, install backend/requirements.txt, then run uvicorn app.main:app --host 127.0.0.1 --port 8008 --reload.

Frontend: run npm install in frontend and npm run dev.

Backend tests: from backend run python -m unittest discover -s tests -v.

Windows installer: install root and frontend npm dependencies, install backend requirements, then run npm run desktop:build.

See docs/WINDOWS_BUILD.md and docs/PROVIDER_MODEL_STUDIO_TESTING.md.

## Safety and roadmap

The provider and model manager does not itself grant models permission to operate the desktop. Registered tools, approvals, audit history, browser/computer automation and scheduling remain separate future milestones.