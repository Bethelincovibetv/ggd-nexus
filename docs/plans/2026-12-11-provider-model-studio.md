# GGD Nexus Provider and Model Studio Implementation Plan

> **For agentic workers:** Use the host's available task-by-task implementation workflow. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a reliable provider manager for Gemini, OpenRouter, Ollama, and custom OpenAI-compatible endpoints, plus practical Ollama model discovery, download, GGUF import, selection, and diagnostics.

**Architecture:** Preserve the existing Tauri v2 + React/TypeScript + FastAPI sidecar + SQLite architecture. Introduce a backend provider registry and adapter contract so chat, connection tests, and model discovery use the same configured provider/model. Keep credentials in the OS credential store, provider configuration metadata in SQLite, and all Ollama model operations behind a bounded local-engine API. The model runtime/tool execution system remains a later milestone; this plan establishes compatible interfaces without claiming arbitrary model tool execution is already available.

**Tech Stack:** Python 3.11, FastAPI, Pydantic, httpx, SQLAlchemy/SQLite, keyring, React, TypeScript, Vite, Tauri v2, unittest, npm build, Windows GitHub Actions.

## Global Constraints

- Preserve the current branch `fix/chat-history-startup-race` and existing chat-history persistence behavior.
- Do not merge PR #2 or change the default branch.
- Preserve the current desktop shell and local-first data model; no mandatory account, cloud database, or cloud sync.
- Gemini and OpenRouter requests are cloud requests; Ollama requests remain local when configured to a loopback Ollama endpoint.
- Never expose API keys to the React UI after submission, store them in SQLite, commit them, or write them to logs.
- Use the Windows OS credential store through keyring for provider secrets; report credential-store failures rather than claiming a key was saved.
- Never silently download large models, load models into memory, or delete installed models. Show model size when known, require confirmation for downloads/deletions, and support cancellation for long-running pulls.
- GGUF import must register the file through Ollama using a generated Modelfile. Copy the source GGUF into Nexus-managed import storage by default so a later move of the original file does not break the model. Never execute an imported file as a program.
- Provider/model capabilities must be represented as reported or unknown; do not claim every model supports vision or tool calling.
- Keep provider/model selection explicit in chat. Auto mode may use only configured, tested providers and must report which provider/model actually answered.
- Preserve user messages when a provider call fails.
- External actions, destructive actions, shell execution, publishing, and messaging remain unavailable unless implemented through a separately permissioned tool runtime.
- Do not introduce an external gateway dependency.
- Keep implementation changes small and independently testable. Do not replace the full frontend or refactor unrelated modules.

---

### Task 1: Provider registry, secure credentials, and unified chat adapters

**Files:**
- Create: `backend/app/providers/__init__.py`
- Create: `backend/app/providers/base.py`
- Create: `backend/app/providers/gemini.py`
- Create: `backend/app/providers/openai_compatible.py`
- Create: `backend/app/providers/ollama.py`
- Create: `backend/app/provider_config.py`
- Modify: `backend/app/chat.py`
- Modify: `backend/app/secrets.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/storage.py`
- Create: `backend/tests/test_providers.py`
- Create: `backend/tests/test_provider_config.py`

**Interfaces:**
- Define `ProviderConfig` with stable provider id, provider type, display name, enabled state, base URL where applicable, selected model id, and non-secret settings.
- Define a provider adapter contract with async `list_models(config)`, `test_connection(config, secret)`, and `generate(config, secret, messages)` operations. Keep provider-specific HTTP details inside adapters.
- Define credential helpers `get_provider_secret(provider_id)`, `set_provider_secret(provider_id, value)`, and `delete_provider_secret(provider_id)` using keyring service `GGD Nexus` and provider-scoped account names.
- Define chat selection input as a provider id plus optional model id; retain `auto` as a compatibility selection.
- Define API routes under `/api/providers`: list configured providers, create/update non-secret provider settings, verify a provider, list its models, and remove a provider configuration/credential.
- Existing `/api/chat` response continues to return `conversation_id`, `provider`, `reply`, and optional `error`; add selected model metadata without removing existing fields.

- [ ] **Step 1: Add focused failing tests**

Test that:
1. Gemini adapter sends the configured model and API key using the supported Gemini request format.
2. OpenRouter adapter sends the selected model to the configured OpenAI-compatible chat completions endpoint and uses a bearer credential.
3. Custom OpenAI-compatible providers can use a configured base URL and model id.
4. Ollama adapter uses the selected installed model rather than the old hard-coded environment default.
5. Provider secrets are stored/retrieved/deleted under distinct keyring account names; keyring failures are surfaced without returning secret contents.
6. Provider configuration metadata persists across database reinitialization and contains no credential field.
7. Unknown provider ids, missing model ids, malformed base URLs, and unavailable credentials return actionable client errors.
8. Existing auto/Gemini/Ollama chat behavior and conversation persistence remain compatible.

- [ ] **Step 2: Verify the relevant failures**

Run from `backend/`:

```powershell
python -m unittest discover -s tests -p "test_providers.py" -v
python -m unittest discover -s tests -p "test_provider_config.py" -v
```

Expected: tests fail because provider adapters, registry, and provider configuration routes do not yet exist.

- [ ] **Step 3: Implement the minimum provider foundation**

Create a provider adapter interface and explicit adapter registry. Implement Gemini, Ollama, and OpenAI-compatible chat adapters; configure OpenRouter as the OpenAI-compatible adapter with its documented API base URL as the default. Permit custom compatible endpoints through saved non-secret settings. Keep model identifiers exactly as returned/entered; do not silently rewrite provider model ids.

Extend SQLite using additive, idempotent table creation or a versioned migration for provider configuration. Store only non-secret configuration. Use keyring for secrets and return a clear error if secure storage is unavailable. Ensure list/config API responses never contain secrets or secret fragments.

Implement connection tests against the selected model and translate common failures into actionable messages: invalid credentials (401/403), unknown model (404), quota/rate limits (429), invalid request (400), provider outage (5xx), timeout, DNS/connection failure, and malformed response. Do not log request headers or credentials.

For custom endpoints, allow HTTPS URLs and loopback HTTP URLs for local development/self-hosted providers. Reject non-loopback plain HTTP endpoints and URLs containing embedded credentials. Avoid following redirects to a different host when a credential is attached. Keep this policy in one tested URL-validation function.

Update `generate_reply` to route through the registry and selected provider/model. Keep auto mode deterministic: prefer the last explicitly configured and verified cloud provider, otherwise a reachable configured Ollama model; if no provider is ready, return a setup-oriented error. Preserve user-first persistence in `/api/chat`.

- [ ] **Step 4: Verify the focused pass**

Run:

```powershell
python -m unittest discover -s tests -p "test_providers.py" -v
python -m unittest discover -s tests -p "test_provider_config.py" -v
python -m unittest discover -s tests -v
```

Expected: adapter/configuration tests and all existing persistence tests pass without live provider credentials (HTTP calls are mocked).

- [ ] **Step 5: Run the affected integration check**

Run the backend test suite and start the local engine, then verify `GET /health`, `GET /api/providers`, provider test failure behavior with no key, and chat persistence when a mocked/provider-unavailable response fails. Confirm API responses contain no saved secret.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add backend/app/providers backend/app/provider_config.py backend/app/chat.py backend/app/secrets.py backend/app/main.py backend/app/storage.py backend/tests/test_providers.py backend/tests/test_provider_config.py
git commit -m "feat: add unified AI provider registry"
```

### Task 2: Provider manager and model selection UI

**Files:**
- Modify: `frontend/src/services/api.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`
- Create: `frontend/src/components/ProviderManager.tsx`
- Create: `frontend/src/components/ProviderForm.tsx`

**Interfaces:**
- TypeScript provider types mirror the non-secret API response from Task 1.
- API client exposes `getProviders()`, `saveProvider()`, `testProvider()`, `getProviderModels()`, and `removeProvider()`.
- `ProviderManager` receives provider records and callbacks for refresh, save, verify, and remove.
- Chat selection sends provider id and model id to `sendChat`; the UI displays the provider/model returned by the backend.

- [ ] **Step 1: Add focused frontend checks**

Add tests using the repository's existing frontend test tooling only if present; otherwise add a small API-client contract test with the lightest compatible test dependency and wire it into `frontend/package.json`. Cover provider response parsing, save/test/remove request payloads, and secret fields never being populated from GET responses. Add a manual acceptance checklist for the settings UI.

- [ ] **Step 2: Verify the relevant failure**

Run the chosen focused frontend test command and `npm run build --prefix frontend`. Expected: provider-manager tests fail before implementation; current build remains the baseline check.

- [ ] **Step 3: Implement the provider manager UI**

Replace the Gemini-only settings panel with a provider manager while retaining the existing navigation, chat layout, conversation history, and workspace styling. Show Gemini, OpenRouter, Ollama, and Custom provider cards with clear states: Not configured, Configured, Testing, Connected, Offline, or Error. Provide provider-specific setup fields, a password input for secrets, a verify button, model dropdown populated from provider model discovery, selected/default model, and safe remove confirmation.

The UI must never render a saved secret. After save, clear the password field and show only a configured indicator. Show actionable backend diagnostics verbatim after safe API error mapping. For Ollama, show service availability and discovered installed models.

Update chat provider/model controls to use configured provider records, retain Auto, and show the actual provider/model used in assistant message metadata. Prevent selecting a model that is no longer present in the latest model list; refresh provider state after configuration changes.

- [ ] **Step 4: Verify the focused pass**

Run focused frontend tests and:

```powershell
npm run build --prefix frontend
```

Expected: TypeScript compilation and Vite production build complete successfully; provider API contract tests pass.

- [ ] **Step 5: Run the affected integration check**

Run the FastAPI backend and Vite frontend together. Configure a provider with a mocked/local test endpoint, verify its connected state and model list, select it in chat, and confirm the assistant message reports the actual provider/model. Confirm existing saved conversations still open.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add frontend/src/services/api.ts frontend/src/App.tsx frontend/src/styles.css frontend/src/components frontend/package.json frontend/package-lock.json
git commit -m "feat: add AI provider manager UI"
```

### Task 3: Ollama Model Studio — discover, pull, import GGUF, and manage

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/ollama_manager.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/router/llm_router.py`
- Create: `backend/tests/test_ollama_manager.py`
- Modify: `frontend/src/services/api.ts`
- Create: `frontend/src/components/ModelStudio.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`

**Interfaces:**
- Backend model manager exposes async `list_installed_models()`, `pull_model(model_name, progress_callback)`, `delete_model(model_name)`, and `import_gguf(source_path, display_name)`.
- API exposes `GET /api/models/ollama`, `POST /api/models/ollama/pull`, `DELETE /api/models/ollama/{model_name}`, and `POST /api/models/ollama/import-gguf`.
- Pull/import operations return an operation id and expose progress through a polling endpoint `GET /api/models/operations/{operation_id}`; cancellation uses `POST /api/models/operations/{operation_id}/cancel`.
- Model records include name, size when reported, modified time when reported, digest when reported, and source/type metadata. Unknown metadata remains null/unknown.

- [ ] **Step 1: Add focused failing tests**

Test:
1. Installed-model listing parses Ollama `/api/tags` and handles an empty model list.
2. Pull progress parses Ollama's streaming `/api/pull` response and reports status, completed bytes, and total bytes when present.
3. Pull operation can be cancelled and its final state is Cancelled rather than Success.
4. Delete calls Ollama's model-delete API only after an explicit API action and returns a clear not-found/provider-offline error.
5. GGUF import copies the source into Nexus-managed import storage, writes a Modelfile referencing the managed copy, and calls `ollama create` with the generated model name.
6. Missing source file, unsupported extension, invalid model name, insufficient disk space where detectable, Ollama offline, and failed `ollama create` return clear errors and clean temporary artifacts without deleting the original source.
7. Model selection is persisted as non-secret provider configuration and chat uses the selected installed model.
8. A failed pull/import does not mark a model as installed.

- [ ] **Step 2: Verify the relevant failure**

Run from `backend/`:

```powershell
python -m unittest discover -s tests -p "test_ollama_manager.py" -v
```

Expected: tests fail because model-management service and endpoints do not exist.

- [ ] **Step 3: Implement model management**

Use Ollama's documented local API for installed-model listing, pull, show, and delete. Implement pull as a background operation that streams progress from Ollama and stores only operation state in memory for the running engine; report that active operations do not survive an application restart. Keep operation ids unpredictable and scoped to the local engine.

For GGUF import, open the selected file through a native file picker in the desktop UI, pass the selected path to the local engine, copy it into an application-managed directory, generate a Modelfile with an absolute managed path, and run `ollama create` as a bounded subprocess with captured output, timeout, and cancellation. Never accept an arbitrary shell command or arbitrary executable path from the frontend. Limit accepted import inputs to GGUF files and sanitize the generated Ollama model tag. Do not delete the source GGUF.

Require confirmation in the UI before starting a pull or deleting an installed model. Display model size before pull when catalog metadata is available; when it is unavailable, state that the size is unknown and still require confirmation. Display progress, errors, cancellation state, and final installed state. Do not auto-load a model after pull/import. Make the user explicitly select it for chat.

- [ ] **Step 4: Verify the focused pass**

Run:

```powershell
python -m unittest discover -s tests -p "test_ollama_manager.py" -v
python -m unittest discover -s tests -v
```

Expected: manager tests pass using mocked Ollama HTTP responses and mocked subprocess calls; all persistence/provider tests remain green.

- [ ] **Step 5: Run the affected integration check**

With Ollama installed on a Windows test machine, list models, pull a small test model, cancel a second pull, import a test GGUF if available, select the installed model, chat with it, and delete a disposable test model after confirmation. Confirm that no model is automatically downloaded or loaded at startup.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add backend/app/models backend/app/main.py backend/app/router/llm_router.py backend/tests/test_ollama_manager.py frontend/src/services/api.ts frontend/src/components/ModelStudio.tsx frontend/src/App.tsx frontend/src/styles.css
git commit -m "feat: add Ollama model studio"
```

### Task 4: Windows packaging, documentation, and end-to-end acceptance

**Files:**
- Modify: `backend/requirements.txt` only if a new runtime dependency is proven necessary
- Modify: `backend/.env.example`
- Modify: `README.md`
- Modify: `docs/WINDOWS_BUILD.md`
- Modify: `.github/workflows/windows-build.yml`
- Modify: `frontend/package.json` only for verified test scripts/dependencies
- Modify: `src-tauri/tauri.conf.json` only if a verified native file-picker plugin/permission is required
- Create: `docs/PROVIDER_MODEL_STUDIO_TESTING.md`

**Interfaces:**
- Packaged sidecar includes every Python module and runtime asset required for provider/model routes.
- Windows CI runs backend unit tests and frontend production build before packaging.
- Documentation names the actual supported provider setup, model import behavior, and current limitations.

- [ ] **Step 1: Add acceptance checks**

Create a release checklist covering clean Windows install, provider configuration, credential persistence after restart, model listing/pull/import, cancellation, chat with each reachable provider, and conversation-history persistence. Add a test that malformed `.env.example` content is corrected and documented; the current file contains a literal backslash-n after `GEMINI_API_KEY=` and must be fixed.

- [ ] **Step 2: Verify the relevant failure**

Run backend tests, frontend build, and inspect PyInstaller packaging output. Expected: the acceptance checklist exposes any missing module collection or build dependency before release.

- [ ] **Step 3: Implement packaging and documentation updates**

Fix `backend/.env.example` into valid one-setting-per-line dotenv syntax. Document environment variables without real secrets. Update README to explain provider setup, cloud-vs-local privacy, Ollama prerequisites, model downloads, GGUF copy/import behavior, and how to diagnose common provider failures. Update Windows CI to run all backend tests and the frontend production build; package the sidecar with any newly required keyring/provider/model modules. Add the test checklist with exact manual steps and expected outcomes.

Do not claim the Windows installer is production-ready solely because CI passes. A clean Windows machine test is required for installer acceptance.

- [ ] **Step 4: Verify the focused pass**

Run from repository root:

```powershell
python -m unittest discover -s backend/tests -v
npm run build --prefix frontend
```

Run the Windows workflow and verify the installer artifact exists. Expected: all automated tests and the production frontend build pass; PyInstaller creates the sidecar and Tauri produces the NSIS installer.

- [ ] **Step 5: Run the affected integration check**

Install the generated installer on a clean Windows 10/11 environment without a pre-existing Nexus data directory. Verify sidecar startup, health endpoint, Gemini/OpenRouter connection with test credentials, local Ollama detection, credential persistence after restart, chat-history persistence, and model-management UI behavior. Record any test that cannot be run because provider credentials, Ollama, or a test GGUF are unavailable; do not mark it passed.

- [ ] **Step 6: Commit the passing deliverable**

```bash
git add backend/.env.example README.md docs/WINDOWS_BUILD.md docs/PROVIDER_MODEL_STUDIO_TESTING.md .github/workflows/windows-build.yml frontend/package.json frontend/package-lock.json src-tauri/tauri.conf.json
git commit -m "test: verify provider and model studio release"
```

---

## Unresolved externally observable decisions

1. **Provider auto-selection order:** This plan recommends preferring the last explicitly configured and verified cloud provider, then Ollama. Confirm or change that ordering before implementing Task 1.
2. **Model catalog presentation:** Ollama's local installed-model list is required. A curated remote discovery/catalog UI is not required for the first delivery; users can enter a valid Ollama model tag to pull. A broader curated catalog can be added after the core pull flow is stable.
3. **Active operation recovery:** The first version reports active pull/import operations as interrupted if the app exits; it does not resume an interrupted pull automatically. Ollama may retain partial download layers and can continue when the user starts the pull again.
4. **GGUF storage footprint:** The default copy-based import uses additional disk space. The UI must show the source file size and destination before confirming the copy; an advanced in-place reference mode is intentionally excluded from this first implementation.
