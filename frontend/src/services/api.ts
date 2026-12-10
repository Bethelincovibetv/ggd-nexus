const API='http://127.0.0.1:8008'
export async function getHealth(){const r=await fetch(`${API}/health`);if(!r.ok)throw new Error(`Engine ${r.status}`);return r.json()}
export async function getOllamaStatus(){const r=await fetch(`${API}/api/system/ollama-status`);if(!r.ok)throw new Error(`Ollama status ${r.status}`);return r.json()}
