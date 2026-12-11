import {useEffect,useState} from 'react'
import {CheckCircle2,KeyRound,LoaderCircle,RefreshCw,ShieldCheck,Trash2,Wifi} from 'lucide-react'
import {deleteProvider,getProviderModels,getProviders,saveProvider,saveProviderCredential,testProvider,type Provider,type ProviderType} from '../services/api'

const choices:{id:string,type:ProviderType,name:string,base:string|null}[]=[
 {id:'gemini',type:'gemini',name:'Google Gemini',base:null},
 {id:'openrouter',type:'openai',name:'OpenRouter',base:'https://openrouter.ai/api/v1'},
 {id:'ollama',type:'ollama',name:'Ollama Local',base:'http://127.0.0.1:11434'},
 {id:'custom',type:'openai',name:'Custom OpenAI-compatible',base:''}
]
export default function ProviderManager(){
 const [providers,setProviders]=useState<Provider[]>([])
 const [selected,setSelected]=useState('gemini')
 const [name,setName]=useState('Google Gemini')
 const [base,setBase]=useState('')
 const [model,setModel]=useState('gemini-2.5-flash')
 const [key,setKey]=useState('')
 const [models,setModels]=useState<{id:string,name:string}[]>([])
 const [busy,setBusy]=useState(false)
 const [message,setMessage]=useState('')
 const [error,setError]=useState('')
 const current=providers.find(p=>p.id===selected)
 const choice=choices.find(p=>p.id===selected)
 const refresh=async()=>{const result=await getProviders();setProviders(result.providers)}
 useEffect(()=>{refresh().catch(e=>setError(e.message))},[])
 useEffect(()=>{if(current){setName(current.name);setBase(current.base_url||'');setModel(current.model||'')}else if(choice){setName(choice.name);setBase(choice.base||'');setModel(choice.id==='gemini'?'gemini-2.5-flash':'')}setModels([]);setMessage('');setError('')},[selected,providers.length])
 const save=async()=>{setBusy(true);setError('');setMessage('');try{await saveProvider(selected,{type:choice?.type||current?.type||'openai',name,base_url:choice?.type==='gemini'?null:base,model:model||null,enabled:true});if(key.trim()){await saveProviderCredential(selected,key.trim());setKey('')}await refresh();setMessage('Provider settings saved securely.')}catch(e){setError(e instanceof Error?e.message:'Could not save provider.')}finally{setBusy(false)}}
 const test=async()=>{setBusy(true);setError('');setMessage('Testing selected model…');try{const r=await testProvider(selected);setMessage(r.message)}catch(e){setError(e instanceof Error?e.message:'Provider test failed.')}finally{setBusy(false)}}
 const discover=async()=>{setBusy(true);setError('');try{const r=await getProviderModels(selected);setModels(r.models);setMessage('Found '+r.models.length+' models.')}catch(e){setError(e instanceof Error?e.message:'Could not discover models.')}finally{setBusy(false)}}
 const remove=async()=>{if(!confirm('Remove this provider configuration and its saved credential?'))return;setBusy(true);try{await deleteProvider(selected);await refresh();setMessage('Provider removed.')}catch(e){setError(e instanceof Error?e.message:'Could not remove provider.')}finally{setBusy(false)}}
 return <section className="settings-page"><div className="settings-intro"><small className="eyebrow orange">NEXUS MODEL STUDIO</small><h2>AI providers & models</h2><p>Connect cloud AI services or your local Ollama engine. API credentials are stored using Windows secure credential storage and are never displayed again.</p></div>
 <div className="provider-tabs">{choices.map(p=><button key={p.id} className={selected===p.id?'provider-tab active':'provider-tab'} onClick={()=>setSelected(p.id)}>{p.name}</button>)}</div>
 <div className="settings-grid"><article className="panel settings-card provider-editor"><div className="card-title"><KeyRound size={16}/> PROVIDER CONFIGURATION</div>
 <div className="settings-status"><span className={current?.credential_configured||(selected==='ollama'&&providers.length)?'status-dot ready':'status-dot'}/><b>{current?.credential_configured?'Credential saved securely':selected==='ollama'?'Local connection':'Not configured'}</b></div>
 <label htmlFor="provider-name">Display name</label><input id="provider-name" value={name} onChange={e=>setName(e.target.value)}/>
 {choice?.type!=='gemini'&&<><label htmlFor="provider-url">API base URL</label><input id="provider-url" value={base} onChange={e=>setBase(e.target.value)} placeholder="https://api.example.com/v1"/></>}
 {selected!=='ollama'&&<><label htmlFor="provider-key">API key {current?.credential_configured?'(leave blank to keep saved key)':''}</label><input id="provider-key" type="password" autoComplete="off" value={key} onChange={e=>setKey(e.target.value)} placeholder="Paste provider API key"/></>}
 <label htmlFor="provider-model">Model ID</label><input id="provider-model" value={model} onChange={e=>setModel(e.target.value)} placeholder="Enter exact model ID"/>
 <div className="provider-actions"><button className="primary-action" onClick={save} disabled={busy||!name.trim()}>{busy?<LoaderCircle size={15}/>:<CheckCircle2 size={15}/>} Save provider</button><button className="secondary-action" onClick={discover} disabled={busy}><RefreshCw size={14}/> Discover models</button><button className="secondary-action" onClick={test} disabled={busy||!model.trim()}><Wifi size={14}/> Test connection</button></div>
 {models.length>0&&<div className="model-discovery"><b>Available models</b>{models.map(m=><button key={m.id} onClick={()=>setModel(m.id)}>{m.name} <small>{m.id}</small></button>)}</div>}
 {message&&<p className="settings-feedback">{message}</p>}{error&&<p className="settings-feedback error">{error}</p>}
 {current&&<button className="secondary-action danger-action" onClick={remove} disabled={busy}><Trash2 size={14}/> Remove provider</button>}
 </article><article className="panel settings-card"><div className="card-title"><ShieldCheck size={16}/> CONNECTION GUIDANCE</div><p><b>Gemini and OpenRouter</b><br/>Cloud requests are sent to the selected provider. Your API key stays in Windows credential storage.</p><p><b>Ollama Local</b><br/>Prompts stay on this computer when Ollama is running locally at a loopback address.</p><p><b>Custom endpoints</b><br/>Use HTTPS for remote services. Plain HTTP is accepted only for localhost endpoints.</p><p><b>Model compatibility</b><br/>Vision, tool calling and context capacity vary by model. Nexus will not assume every model supports every capability.</p><p className="privacy"><ShieldCheck size={14}/> No API keys are returned by the provider listing endpoint.</p></article></div></section>
}
