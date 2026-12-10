const API='http://127.0.0.1:8008'

async function request<T>(path:string, options?:RequestInit):Promise<T>{
 const response=await fetch(`${API}${path}`,{...options,headers:{'Content-Type':'application/json',...(options?.headers||{})}})
 if(!response.ok){let message=`Engine request failed (${response.status})`;try{const data=await response.json();message=data.detail||message}catch{}throw new Error(message)}
 return response.json()
}
export const getHealth=()=>request<{ok:boolean,version:string}>('/health')
export const getOllamaStatus=()=>request<{ollama_available:boolean,models:string[],configured_model:string}>('/api/system/ollama-status')
export type ChatMessage={role:'user'|'assistant',content:string,provider?:string}
export type Conversation={id:string,title:string,provider:string,created_at:string,updated_at:string}
export const sendChat=(prompt:string,provider:string,conversationId:string|null)=>request<{conversation_id:string,provider:string,reply:string}>('/api/chat',{method:'POST',body:JSON.stringify({prompt,provider,conversation_id:conversationId})})
export const getConversations=()=>request<{conversations:Conversation[]}>('/api/conversations')
export const getConversation=(id:string)=>request<{conversation:Conversation,messages:ChatMessage[]}>('/api/conversations/'+encodeURIComponent(id))
