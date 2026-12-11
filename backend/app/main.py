from uuid import uuid4
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .router.llm_router import ollama_status
from .chat import generate_reply, ProviderError, test_gemini_key, list_provider_models, test_provider
from .secrets import get_gemini_key, set_gemini_key, delete_gemini_key, get_provider_secret, set_provider_secret, delete_provider_secret
from .provider_config import get_all_configs, get_config, save_config, remove_config
from .storage import init_db, save_user_message, save_assistant_message, list_conversations, get_conversation

app = FastAPI(title="GGD Nexus Engine", version="0.4.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "tauri://localhost", "http://tauri.localhost", "https://tauri.localhost"], allow_credentials=False, allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Content-Type"])


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default="auto", min_length=1, max_length=64)
    model: str | None = Field(default=None, max_length=200)
    conversation_id: str | None = Field(default=None, max_length=64)


class GeminiConfigRequest(BaseModel):
    api_key: str = Field(min_length=1, max_length=512)


class ProviderConfigRequest(BaseModel):
    type: str
    name: str = Field(min_length=1, max_length=100)
    base_url: str | None = None
    model: str | None = Field(default=None, max_length=200)
    enabled: bool = True


class ProviderSecretRequest(BaseModel):
    api_key: str = Field(min_length=1, max_length=2048)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"ok": True, "service": "ggd-nexus-engine", "version": "0.4.0"}


@app.get("/api/system/ollama-status")
async def get_ollama_status():
    return await ollama_status()


@app.get("/api/config")
async def get_config_legacy():
    return {"gemini_configured": bool(get_gemini_key()), "gemini_model": "gemini-2.5-flash", "ollama": await ollama_status()}


@app.post("/api/config/gemini")
async def configure_gemini(request: GeminiConfigRequest):
    key = request.api_key.strip()
    try:
        await test_gemini_key(key)
        set_gemini_key(key)
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Windows secure credential storage is unavailable. No key was saved.") from exc
    return {"ok": True, "gemini_configured": True, "message": "Gemini connection verified and key stored securely on this device."}


@app.delete("/api/config/gemini")
def remove_gemini():
    try:
        delete_gemini_key()
        delete_provider_secret("gemini")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Could not remove the saved Gemini credential.") from exc
    return {"ok": True, "gemini_configured": False}


@app.get("/api/providers")
def providers():
    records = get_all_configs()
    for item in records:
        item["credential_configured"] = bool(get_gemini_key()) if item["id"] == "gemini" else bool(get_provider_secret_safe(item["id"]))
        item.pop("updated_at", None)
    return {"providers": records}


def get_provider_secret_safe(provider_id: str) -> bool:
    try:
        return bool(get_provider_secret(provider_id))
    except Exception:
        return False


@app.put("/api/providers/{provider_id}")
def put_provider(provider_id: str, request: ProviderConfigRequest):
    try:
        config = save_config(provider_id, request.type, request.name, request.base_url, request.model, request.enabled)
        return {"provider": {"id": config.id, "type": config.type, "name": config.name, "enabled": config.enabled, "base_url": config.base_url, "model": config.model}}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.put("/api/providers/{provider_id}/credential")
def put_provider_credential(provider_id: str, request: ProviderSecretRequest):
    try:
        get_config(provider_id)
        set_provider_secret(provider_id, request.api_key.strip())
    except (ValueError, Exception) as exc:
        raise HTTPException(status_code=500, detail="Could not save the credential in Windows secure storage.") from exc
    return {"ok": True, "credential_configured": True}


@app.delete("/api/providers/{provider_id}")
def delete_provider(provider_id: str):
    try:
        remove_config(provider_id)
        delete_provider_secret(provider_id)
        return {"ok": True}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Could not remove this provider configuration and credential.") from exc


@app.get("/api/providers/{provider_id}/models")
async def provider_models(provider_id: str):
    try:
        return {"models": await list_provider_models(provider_id)}
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/providers/{provider_id}/test")
async def provider_test(provider_id: str):
    try:
        return await test_provider(provider_id)
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/conversations")
def conversations():
    return {"conversations": list_conversations()}


@app.get("/api/conversations/{conversation_id}")
def conversation(conversation_id: str):
    result = get_conversation(conversation_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return result


@app.post("/api/chat")
async def chat(request: ChatRequest):
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=422, detail="Enter a message before sending.")
    conversation_id = request.conversation_id or str(uuid4())
    previous = get_conversation(conversation_id)
    history = previous["messages"][-12:] if previous else []
    context = "\n".join(f"{item['role'].upper()}: {item['content']}" for item in history)
    contextual_prompt = f"Previous conversation:\n{context}\n\nUSER: {prompt}" if context else prompt
    save_user_message(conversation_id, prompt[:80], prompt, request.provider)
    try:
        reply, actual_provider, actual_model = await generate_reply(contextual_prompt, request.provider, request.model)
    except ProviderError as exc:
        return {"conversation_id": conversation_id, "provider": None, "model": None, "reply": None, "error": str(exc)}
    except Exception:
        return {"conversation_id": conversation_id, "provider": None, "model": None, "reply": None, "error": "The AI provider returned an unexpected error. Your message is saved; you can retry it."}
    save_assistant_message(conversation_id, actual_provider, reply)
    return {"conversation_id": conversation_id, "provider": actual_provider, "model": actual_model, "reply": reply}
