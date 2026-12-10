from uuid import uuid4
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .router.llm_router import ollama_status
from .chat import generate_reply, ProviderError, test_gemini_key
from .secrets import get_gemini_key, set_gemini_key, delete_gemini_key
from .storage import init_db, save_user_message, save_assistant_message, list_conversations, get_conversation

app = FastAPI(title='GGD Nexus Engine', version='0.3.0')
app.add_middleware(CORSMiddleware, allow_origins=['http://127.0.0.1:5173','http://localhost:5173','tauri://localhost','http://tauri.localhost','https://tauri.localhost'], allow_credentials=False, allow_methods=['GET','POST','DELETE'], allow_headers=['Content-Type'])

class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default='auto', pattern='^(auto|ollama|gemini)$')
    conversation_id: str | None = Field(default=None, max_length=64)

class GeminiConfigRequest(BaseModel):
    api_key: str = Field(min_length=1, max_length=512)

@app.on_event('startup')
def startup():
    init_db()

@app.get('/health')
def health():
    return {'ok': True, 'service': 'ggd-nexus-engine', 'version': '0.3.0'}

@app.get('/api/system/ollama-status')
async def get_ollama_status():
    return await ollama_status()

@app.get('/api/config')
async def get_config():
    return {'gemini_configured': bool(get_gemini_key()), 'gemini_model': 'gemini-2.5-flash', 'ollama': await ollama_status()}

@app.post('/api/config/gemini')
async def configure_gemini(request: GeminiConfigRequest):
    key = request.api_key.strip()
    if not key:
        raise HTTPException(status_code=422, detail='Enter a Gemini API key.')
    try:
        await test_gemini_key(key)
        set_gemini_key(key)
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail='Windows secure credential storage is unavailable. No key was saved.') from exc
    return {'ok': True, 'gemini_configured': True, 'message': 'Gemini connection verified and key stored securely on this device.'}

@app.delete('/api/config/gemini')
def remove_gemini():
    try:
        delete_gemini_key()
    except Exception as exc:
        raise HTTPException(status_code=500, detail='Could not remove the saved Gemini credential.') from exc
    return {'ok': True, 'gemini_configured': False}

@app.get('/api/conversations')
def conversations():
    return {'conversations': list_conversations()}

@app.get('/api/conversations/{conversation_id}')
def conversation(conversation_id: str):
    result = get_conversation(conversation_id)
    if result is None:
        raise HTTPException(status_code=404, detail='Conversation not found.')
    return result

@app.post('/api/chat')
async def chat(request: ChatRequest):
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=422, detail='Enter a message before sending.')
    conversation_id = request.conversation_id or str(uuid4())
    previous = get_conversation(conversation_id)
    history = previous['messages'][-12:] if previous else []
    context = '\n'.join(f"{item['role'].upper()}: {item['content']}" for item in history)
    contextual_prompt = f"Previous conversation:\n{context}\n\nUSER: {prompt}" if context else prompt

    # Persist first: a provider outage must never erase the user's submitted message.
    save_user_message(conversation_id, prompt[:80], prompt, request.provider)
    try:
        reply, provider = await generate_reply(contextual_prompt, request.provider)
    except ProviderError as exc:
        return {'conversation_id': conversation_id, 'provider': None, 'reply': None, 'error': str(exc)}
    except Exception:
        return {'conversation_id': conversation_id, 'provider': None, 'reply': None, 'error': 'The AI provider returned an unexpected error. Your message is saved; you can retry it.'}
    save_assistant_message(conversation_id, provider, reply)
    return {'conversation_id': conversation_id, 'provider': provider, 'reply': reply}
