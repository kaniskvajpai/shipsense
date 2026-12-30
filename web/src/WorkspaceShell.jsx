import React,{useEffect,useRef,useState} from 'react';
import {Compass,CloudSun,HelpCircle,Sparkles,X,ArrowRight} from 'lucide-react';

export const MODULES=[
 {id:'twin',label:'Atlas',title:'Explore the delivery network',question:'Where are deliveries concentrated?',steps:['Choose Geography to see the historical demand map.','Select one to four warehouses in the scenario strip.','Click a demand dot or warehouse diamond to inspect its details.'],limit:'These are past orders and hypothetical sites, not current deliveries.'},
 {id:'overview',label:'Overview',title:'Operations briefing',question:'What is working, and where should I investigate?',steps:['Read the key findings in the briefing.','Choose a topic to open its detailed workspace.','Use the warehouse comparison to explore a planning trade-off.'],limit:'The facts describe historical benchmark results, not current business performance.'},
 {id:'eta',label:'Delivery times',title:'Delivery time reliability',question:'How much should I trust a delivery estimate?',steps:['Compare average error with the historical rule of thumb.','Explore the daily error chart and regional breakdown.','Use Estimate a new delivery to run the served model with hypothetical inputs.'],limit:'Model inference uses supplied hypothetical inputs, not live shipments. Ranges can be wide.'},
 {id:'demand',label:'Demand',title:'Demand & rider planning',question:'How many riders might the delivery load require?',steps:['Choose a historical date and optionally a region.','Adjust the number of orders one rider could handle per day.','Try the constrained allocation tool with a limited rider budget.'],limit:'A capacity calculation, not a real staffing or dispatch recommendation.'},
 {id:'routes',label:'Routes',title:'Compare delivery routes',question:'Can a different stop order reduce late deliveries?',steps:['Choose a historical route and compare the three methods.','Press Play to see the stop order, or drag the timeline to a specific stop.','Compare modeled driving time and late stops before choosing a method.'],limit:'The anonymized points are not road paths, and playback is not live GPS.'},
 {id:'network',label:'Warehouses',title:'Warehouse placement',question:'How many warehouses could bring deliveries closer?',steps:['Select a warehouse count from the scenario strip.','Compare the average distance and inspect the candidate locations.','Open Costs to check the trade-off between fixed warehouse and travel costs.'],limit:'Sites are hypothetical; distance is straight-line, not measured road travel.'},
 {id:'pricing',label:'Costs',title:'Cost & pricing scenarios',question:'Which network makes financial sense under my assumptions?',steps:['Enter the assumed cost of one warehouse, cost per km and fee per order.','Compare total modeled cost across one to four warehouses.','Read the break-even fee and modeled contribution; reset to the example inputs anytime.'],limit:'Illustrative currency units (CU); no actual prices, profit or demand elasticity.'}
];
export function useModule(page){return MODULES.find(x=>x.id===page)||MODULES[0]}
export default function WorkspaceShell({tabs,page,setPage,openCopilot,openWeather,children}){
 const [help,setHelp]=useState(false),dialog=useRef(null),trigger=useRef(null);
 const mod=useModule(page);
 useEffect(()=>{if(help){dialog.current?.showModal()}else if(dialog.current?.open)dialog.current.close()},[help]);
 return <div className="atlas-shell">
  <header className="atlas-header">
   <button className="atlas-brand" onClick={()=>setPage('twin')} aria-label="ShipSense home"><Compass size={32} strokeWidth={1.4}/><span>ShipSense<small>LOGISTICS ATLAS</small></span></button>
   <div className="atlas-edition">Planning studio <span> / </span> v4 research edition</div>
   <div className="atlas-header-tools"><button className="quiet" onClick={openWeather} aria-label="Current weather" title="Current weather"><CloudSun size={18}/><span>Weather</span></button><button ref={trigger} className="quiet" aria-label="How to use" onClick={()=>setHelp(true)}><HelpCircle size={17}/><span>How to use</span></button><button className="primary" onClick={openCopilot} aria-label="AI Copilot"><Sparkles size={16}/> <span>Ask Copilot</span></button></div>
  </header>
  <nav className="atlas-navigation" aria-label="Workspace navigation">{MODULES.map((m,i)=><button key={m.id} aria-current={page===m.id?'page':undefined} className={page===m.id?'active':''} onClick={()=>{setPage(m.id);setHelp(false)}}><span>{String(i+1).padStart(2,'0')}</span>{m.label}</button>)}<span className="atlas-data-status"><i/> Historical data</span></nav>
  {children}
  <dialog ref={dialog} className="atlas-help" onCancel={()=>setHelp(false)} onClose={()=>{setHelp(false);trigger.current?.focus()}}>
   <div className="dialog-top"><span className="eyebrow">FIELD GUIDE / {mod.label.toUpperCase()}</span><button className="icon-btn" aria-label="Close guide" onClick={()=>setHelp(false)}><X size={21}/></button></div>
   <h2>{mod.question}</h2><ol className="guide-steps">{mod.steps.map(s=><li key={s}>{s}</li>)}</ol><p className="notice">{mod.limit}</p>
   <h3>Choose another workspace</h3><div className="guide-index">{MODULES.map(m=><button key={m.id} onClick={()=>{setPage(m.id);setHelp(false)}}><span><b>{m.label}</b><small>{m.question}</small></span><ArrowRight size={16}/></button>)}</div>
   <button className="primary full" onClick={()=>{setHelp(false);openCopilot()}}>Ask a question instead <Sparkles size={15}/></button>
  </dialog>
 </div>
}
