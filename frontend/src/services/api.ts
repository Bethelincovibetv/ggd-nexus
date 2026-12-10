const API='http://127.0.0.1:8008'

async function request<T>(path:string, options?:RequestInit):Promise<T>{
 const method=(options?.method??'GET').toUpperCase()
 // The packaged Python sidecar starts asynchronously with the Tauri window.
 // Retry safe reads while it boots so the first history request is not lost.
 const maxAttempts=method==='GET'?40:1
 for(let attempt=0;attempt<maxAttempts;attempt++){
  let response:Response
  try{
   response=await fetch(`${API}${path}`,{...options,headers:{'Content-Type':'application/json',...(options?.headers||{})}})
  }catch(error){
   if(method!=='GET'||attempt===maxAttempts-1)throw error
   await new Promise(resolve=>setTimeout(resolve,500))
   continue
  }
  if(!response.ok){let message=`Engine request failed (${response.status})`;try{const data=await response.json();message=data.detail||message}catch{}throw new Error(message)}
  return response.json()
 }
 throw new Error('The Nexus engine did not become ready in time. Please restart the app and try again.')
}
export const getHealth=()=>request<{ok:boolean,version:string}>('/health')
export const getOllamaStatus=()=>request<{ollama_available:boolean,models:string[],configured_model:string}>('/api/system/ollama-status')
export type ChatMessage={role:'user'|'assistant',content:string,provider?:string}
export type Conversation={id:string,title:string,provider:string,created_at:string,updated_at:string}
export const sendChat=(prompt:string,provider:string,conversationId:string|null)=>request<{conversation_id:string,provider:string|null,reply:string|null,error?:string}>('/api/chat',{method:'POST',body:JSON.stringify({prompt,provider,conversation_id:conversationId})})
export const getConversations=()=>request<{conversations:Conversation[]}>('/api/conversations')
export const getConversation=(id:string)=>request<{conversation:Conversation,messages:ChatMessage[]}>('/api/conversations/'+encodeURIComponent(id))

export type NexusConfig={gemini_configured:boolean,gemini_model:string,ollama:{ollama_available:boolean,models:string[],configured_model:string}}
export const getConfig=()=>request<NexusConfig>('/api/config')
export const saveGeminiKey=(api_key:string)=>request<{ok:boolean,gemini_configured:boolean,message:string}>('/api/config/gemini',{method:'POST',body:JSON.stringify({api_key})})
export const removeGeminiKey=()=>request<{ok:boolean,gemini_configured:boolean}>('/api/config/gemini',{method:'DELETE'})
