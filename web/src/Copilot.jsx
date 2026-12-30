import React,{useEffect,useRef,useState} from 'react';
import {Bot,Send,X,Sparkles,ArrowUpRight,ShieldCheck} from 'lucide-react';
const prompts={twin:['Compare 3 hubs','How reliable are delivery time estimates?','Current weather'],overview:['Compare warehouses','Explain ETA model accuracy','Which method is best for route 7?'],eta:['Explain delivery time error','Cross-city validation','What are the limitations?'],demand:['Explain demand forecasts','How reliable is the demand forecast?','What are the limitations?'],routes:['Which method is best for this route?','Compare route strategies','What are the limitations?'],network:['Compare 3 hubs','Compare warehouse distance','Compare costs'],pricing:['Which warehouse count has the lowest cost?','What is the cost per order?','Compare 3 hubs']};
export default function Copilot({open,setOpen,context,onAction,page}){
 const [status,setStatus]=useState(null),[gemini,setGemini]=useState(false),[question,setQuestion]=useState(''),[thread,setThread]=useState([]),[busy,setBusy]=useState(false);
 const end=useRef(null);
 useEffect(()=>{if(open)fetch('/api/copilot/status').then(r=>r.json()).then(setStatus).catch(()=>setStatus(null))},[open]);
 useEffect(()=>{end.current?.scrollIntoView({block:'nearest',behavior:'smooth'})},[thread,busy]);
 const ask=async(text)=>{
  const q=text.trim();if(!q||busy)return;
  setQuestion('');setThread(v=>[...v,{role:'user',text:q}]);setBusy(true);
  try{const r=await fetch('/api/copilot/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,context,use_gemini:gemini&&status?.gemini_configured})});if(!r.ok)throw new Error('Request unavailable');
   const result=await r.json();setThread(v=>[...v,{role:'assistant',...result}]);
  }catch{setThread(v=>[...v,{role:'assistant',answer:'Copilot is temporarily unavailable. Please retry.',facts:[]}])}
  finally{setBusy(false)}
 };
 if(!open)return null;
 return <section className="copilot-drawer" aria-label="ShipSense Copilot">
  <div className="copilot-head"><div className="copilot-avatar"><Bot size={22}/></div><div><strong>ShipSense Copilot</strong><small>Ask for help using the historical data</small></div><button className="icon-btn" aria-label="Close Copilot" onClick={()=>setOpen(false)}><X size={19}/></button></div>
  <div className="copilot-mode"><ShieldCheck size={15}/>{status?.gemini_configured?'Local verified facts · Gemini optional':'Local data assistant · no API key needed'}</div>
  {status?.gemini_configured&&<label className="gemini-toggle"><input type="checkbox" checked={gemini} onChange={e=>setGemini(e.target.checked)}/> Use opted-in Gemini free project to classify my question. Do not enter private data.</label>}
  <div className="copilot-messages">
   {!thread.length&&<div className="copilot-welcome"><Sparkles size={20}/><h3>What do you want to understand?</h3><p>Start with an example below or ask a question in your own words. I explain the data and can take you to the relevant workspace.</p><div className="prompt-chips">{(prompts[page]||prompts.twin).map(q=><button key={q} onClick={()=>ask(q)}>{q}</button>)}</div></div>}
   {thread.map((msg,i)=><div key={i} className={'message-bubble '+msg.role}>{msg.role==='user'?msg.text:<><p>{msg.answer}</p>{msg.facts?.length>0&&<div className="copilot-facts">{msg.facts.map((f,k)=><div key={k}><span>{f.label}</span><strong>{f.value}</strong></div>)}</div>}{msg.source&&<small className="copilot-source">{msg.source} · {msg.engine?.startsWith('gemini')?'Gemini intent + verified local facts':'Local data assistant'}</small>}{msg.action&&<button className="ghost full" onClick={()=>onAction(msg.action)}>Open relevant view <ArrowUpRight size={15}/></button>}</>}</div>)}
   {busy&&<div className="message-bubble assistant">Checking verified data…</div>}<div ref={end}/>
  </div>
  <form className="copilot-input" onSubmit={e=>{e.preventDefault();ask(question)}}><input aria-label="Ask Copilot" maxLength={350} placeholder="Ask about ShipSense…" value={question} onChange={e=>setQuestion(e.target.value)}/><button className="primary" disabled={!question.trim()||busy} type="submit" aria-label="Send question"><Send size={17}/></button></form>
  <div className="copilot-disclaimer">Historical, hypothetical insights. No real dispatch, paid tool calls or unrestricted SQL.</div>
 </section>
}
