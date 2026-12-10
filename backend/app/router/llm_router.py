import os
import httpx
OLLAMA_BASE_URL=os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434')
OLLAMA_MODEL=os.getenv('OLLAMA_MODEL','qwen2.5-coder')
async def ollama_status():
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            r=await client.get(f'{OLLAMA_BASE_URL}/api/tags'); r.raise_for_status()
            return {'ollama_available':True,'models':[m.get('name','') for m in r.json().get('models',[])],'configured_model':OLLAMA_MODEL}
    except (httpx.HTTPError,ValueError):
        return {'ollama_available':False,'models':[],'configured_model':OLLAMA_MODEL}
class NexusModelRouter:
    async def generate(self,prompt,images=None,tools=None,mode='AUTO',privacy='normal'):
        selected=mode.upper()
        if privacy=='high' or selected=='OFFLINE_ONLY': return await self._ollama(prompt,tools)
        if selected=='CLOUD_ONLY': raise RuntimeError('Cloud provider adapter is not configured yet; configure a verified model ID and OS-backed API key storage.')
        status=await ollama_status()
        if status['ollama_available']: return await self._ollama(prompt,tools)
        raise RuntimeError('No AI provider available. Start Ollama or configure the cloud provider.')
    async def _ollama(self,prompt,tools=None):
        payload={'model':OLLAMA_MODEL,'messages':[{'role':'user','content':prompt}],'stream':False}
        if tools: payload['tools']=tools
        async with httpx.AsyncClient(timeout=120) as client:
            r=await client.post(f'{OLLAMA_BASE_URL}/api/chat',json=payload); r.raise_for_status(); return r.json()
