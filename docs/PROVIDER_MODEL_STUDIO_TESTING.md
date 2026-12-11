# Provider and Model Studio acceptance checklist

Run the automated backend suite from backend with python -m unittest discover -s tests -v.
Run the frontend production build with npm run build --prefix frontend.

## Provider manager

- [ ] Configure Gemini with a valid key; discover models; select a model; run connection test; send a chat.
- [ ] Configure OpenRouter with a valid key; discover models; select an exact model ID; run connection test; send a chat.
- [ ] Configure a local OpenAI-compatible endpoint over loopback HTTP and verify connection.
- [ ] Confirm a remote non-HTTPS endpoint and a URL containing embedded credentials are rejected.
- [ ] Confirm saved credentials are not returned by GET /api/providers, written to SQLite, or exposed in logs.
- [ ] Restart Nexus and verify provider metadata and credentials remain configured.
- [ ] Select Ollama and chat with an installed model; confirm the assistant message identifies the actual provider and model.
- [ ] Confirm a provider failure leaves the user's submitted message in conversation history.

## Ollama Model Studio

- [ ] With Ollama running, refresh the installed model list.
- [ ] Start a model pull only after confirmation; verify progress and completion.
- [ ] Cancel a model pull and verify the operation reports Cancelled.
- [ ] Import a test GGUF; verify Nexus copies it into managed storage and Ollama registers the requested model tag.
- [ ] Confirm the original GGUF file remains untouched.
- [ ] Confirm invalid file extensions and invalid model tags are rejected.
- [ ] Remove a disposable model only after confirmation.
- [ ] Close Nexus during an operation and confirm the UI reports that the operation no longer exists after restart; no automatic resume is promised.

## Windows release

- [ ] Install the generated NSIS installer on a clean Windows 10/11 test machine.
- [ ] Confirm the packaged sidecar starts and /health responds.
- [ ] Configure at least one cloud provider and verify credential persistence after restart.
- [ ] Verify Ollama detection and model management with Ollama installed.
- [ ] Verify chat history persists after closing and reopening Nexus.

A passing CI build is not a substitute for the clean-machine checks above. Mark unavailable provider credentials or missing test GGUF files as Not Run, not Passed.