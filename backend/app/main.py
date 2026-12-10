from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .router.llm_router import ollama_status
from .storage import init_db

app = FastAPI(title='GGD Nexus Engine', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['http://127.0.0.1:5173','http://localhost:5173','tauri://localhost','http://tauri.localhost','https://tauri.localhost'], allow_credentials=False, allow_methods=['GET','POST'], allow_headers=['Content-Type'])

@app.on_event('startup')
def startup():
    init_db()

@app.get('/health')
def health():
    return {'ok': True, 'service': 'ggd-nexus-engine', 'version': '0.1.0'}

@app.get('/api/system/ollama-status')
async def get_ollama_status():
    return await ollama_status()
