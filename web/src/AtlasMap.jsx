import React,{lazy,Suspense,useEffect,useState,useMemo,useRef} from 'react';
import {RotateCcw,Map,Move3d,Route,ArrowRight,CloudSun,X,RefreshCw,Check} from 'lucide-react';
import OfflineGeoMap from './OfflineGeoMap.jsx';
import {CapacityLab} from './ProductionLabs.jsx';
import SpatialScene from './SpatialScene.jsx';
const GeoMap=lazy(()=>import('./GeoMap.jsx'));
const fmt=(n,d=0)=>Number(n).toLocaleString('en-IN',{maximumFractionDigits:d,minimumFractionDigits:d});
const EMPTY=[];

export function ScenarioStrip({scenarios,hubs,setHubs}){
 return <section className="scenario-strip" aria-label="Warehouse scenarios"><div className="strip-intro"><h2>Warehouse scenarios</h2><p>Select a number of hypothetical sites.</p></div>{scenarios.map(s=><button key={s.hub_count} aria-pressed={s.hub_count===hubs} className={s.hub_count===hubs?'selected':''} onClick={()=>setHubs(s.hub_count)}><span className="scenario-number">{String(s.hub_count).padStart(2,'0')} <small>{s.hub_count===1?'warehouse':'warehouses'}</small>{s.hub_count===hubs&&<Check size={16}/>}</span><strong>{fmt(s.test_mean_km,2)} <em>km</em></strong><small>Average straight-line distance</small></button>)}</section>
}

export function AtlasMap({data,hubs,setHubs,selected,setPage,openWeather,networkOnly=false,onModeChange,mode='network',route,routeId,setRouteId,routeMethod,setRouteMethod,routeLoadError,RouteWorkbench}){
 const {warehouse,overview,eta,routes}=data;
 const [mapKind,setMapKind]=useState('geo'),[mapNote,setMapNote]=useState(''),[detail,setDetail]=useState(null),[reset,setReset]=useState(0);
 const instrument=useRef(null);
 const current=warehouse.scenarios.find(s=>s.hub_count===hubs),baseline=warehouse.scenarios[0].test_mean_km;
 const improvement=100*(1-current.test_mean_km/baseline);
 useEffect(()=>setDetail(null),[hubs,mapKind,mode]);
 useEffect(()=>{if(!detail&&instrument.current)instrument.current.scrollTop=0},[detail]);
 const pick=info=>setDetail(info);
 if(!networkOnly&&mode==='replay')return <main className="atlas-sheet atlas-replay">
  <div className="atlas-page-head"><div><p className="eyebrow">01 / ATLAS · SEQUENCE REPLAY</p><h1>Follow the route.</h1><p>Watch the stop order from a historical delivery route, then explore alternatives.</p></div><button className="ghost" onClick={()=>onModeChange('network')}><Map size={16}/> Back to map</button></div>
  <RouteWorkbench {...{routes,overview,routeId,setRouteId,routeMethod,setRouteMethod,route,routeLoadError}}/>
  <div className="atlas-next"><p>Want the full comparison across all 13 example routes?</p><button className="primary" onClick={()=>setPage('routes')}>Compare routes <ArrowRight size={16}/></button></div>
 </main>;
 return <main className="atlas-home" aria-label={networkOnly?'Warehouse planning workspace':'Spatial operations workspace'}>
  <section className="atlas-stage">
   <div className="atlas-map-canvas">
    {mapKind==='geo'?<OfflineGeoMap demand={warehouse.demand} candidates={warehouse.candidates} selected={selected} onSelect={pick} resetKey={reset}/>:mapKind==='live'?<Suspense fallback={<div className="map-loading">Loading online map…</div>}><GeoMap demand={warehouse.demand} candidates={warehouse.candidates} selected={selected} onSelect={pick} onFail={msg=>{setMapKind('geo');setMapNote(msg)}}/></Suspense>:<SpatialScene demand={warehouse.demand} candidates={warehouse.candidates} selected={selected} route={EMPTY} mode="network" resetKey={reset} onSelect={pick}/>}
    <div className="map-mode"><button className={mapKind==='geo'?'selected':''} aria-pressed={mapKind==='geo'} onClick={()=>{setMapKind('geo');setMapNote('')}} aria-label="Geographic map"><Map size={15}/> Geography</button><button className={mapKind==='grid'?'selected':''} aria-pressed={mapKind==='grid'} onClick={()=>setMapKind('grid')}><Move3d size={15}/> 3D</button>{!networkOnly&&<button onClick={()=>onModeChange('replay')}><Route size={15}/> Replay</button>}<button className="map-reset" aria-label="Reset map view" title="Reset map view" onClick={()=>{setReset(r=>r+1);if(mapKind==='live')setMapKind('geo')}}><RotateCcw size={15}/></button></div>
    <div className="atlas-map-title"><span>YANTAI REGION / CHINA</span><em>Historical delivery demand</em></div>
    {mapNote&&<p role="status" className="atlas-map-note">{mapNote}</p>}
    <div className="map-legend"><span><i className="legend-diamond"/> Selected warehouse</span><span><i className="legend-dot"/> Demand area (larger = more orders)</span><button onClick={()=>{setMapKind('live');setMapNote('')}}>Online street map ↗</button></div>
   </div>
   <aside className="atlas-instrument" ref={instrument}>
    <p className="eyebrow">{networkOnly?'06 / WAREHOUSE STUDY':'01 / NETWORK ATLAS'}</p>
    <h1>{networkOnly?'Where should we place warehouses?':'Yantai /\nNetwork study'}</h1>
    <p className="instrument-intro">{networkOnly?'Compare hypothetical sites against past delivery locations.':'Explore past deliveries and compare warehouse locations.'}</p>
    <div className="instrument-rule"/>
    {networkOnly?<><div className="instrument-stat"><strong>{fmt(current.test_mean_km,2)} <span>km</span></strong><em>Average distance with {hubs} {hubs===1?'warehouse':'warehouses'}</em></div><div className="instrument-stat"><strong>{fmt(improvement,1)}%</strong><em>Shorter than one warehouse</em></div></>:<><div className="instrument-stat"><strong>{fmt(overview.metrics.raw_orders)}</strong><em>Recorded orders</em></div><div className="instrument-stat"><strong>{fmt(eta.metrics.model_mae_min,1)} <span>min</span></strong><em>Original Yantai (v2) ETA error</em></div><div className="instrument-stat"><strong>{fmt(eta.metrics.coverage*100,1)}%</strong><em>Original Yantai range coverage</em></div></>}
    <div className="instrument-rule"/>
    <section className="instrument-selection"><label className="field-label">Warehouse count <select aria-label="Scenario hub count" value={hubs} onChange={e=>setHubs(Number(e.target.value))}>{warehouse.scenarios.map(s=><option key={s.hub_count} value={s.hub_count}>{s.hub_count}</option>)}</select></label>
     <p className="plain-insight" aria-live="polite">{hubs===1?'This is the one-site comparison.':`With ${hubs} sites, the average straight-line distance is ${fmt(improvement,1)}% shorter than with one site.`}</p>
     <p className="fine-print">Hypothetical sites · straight-line distance, not roads.</p>
    </section>
    {detail?<section className="atlas-inspect"><div><h3>{detail.title}</h3><button className="icon-btn" aria-label="Clear selected point" onClick={()=>setDetail(null)}><X size={15}/></button></div>{detail.rows.map(([l,v])=><div className="metric-row" key={l}><span>{l}</span><b>{v}</b></div>)}</section>:<p className="fine-print">Click a map marker for details; drag to pan.</p>}
    <div className="instrument-actions"><button className="instrument-link" onClick={()=>setPage(networkOnly?'pricing':'network')}>{networkOnly?'Compare costs':'Plan warehouses'} <ArrowRight size={16}/></button></div>
   </aside>
  </section>
  <ScenarioStrip scenarios={warehouse.scenarios} hubs={hubs} setHubs={setHubs}/>
  {networkOnly&&<section className="atlas-network-evidence"><h2>What this comparison tells us</h2><p>Across {fmt(current.test_orders)} later orders, more candidate warehouses generally reduce distance, but each extra location introduces fixed costs. Compare the cost model before drawing a conclusion.</p><details className="evidence"><summary>Technical evidence · training and test distance</summary><div className="table-scroll"><table><thead><tr><th>Warehouses</th><th>Training avg. km</th><th>Later test avg. km</th><th>Test orders</th></tr></thead><tbody>{warehouse.scenarios.map(s=><tr key={s.hub_count}><td>{s.hub_count}</td><td>{fmt(s.train_mean_km,2)}</td><td>{fmt(s.test_mean_km,2)}</td><td>{fmt(s.test_orders)}</td></tr>)}</tbody></table></div><p className="fine-print">Candidates clustered from training demand and evaluated on later orders; exact candidate combinations, not actual facility availability, capacity or roads.</p></details></section>}
  {networkOnly&&<div className="atlas-network-evidence"><CapacityLab hubs={hubs}/></div>}
  <footer className="atlas-footer"><span>Map: Natural Earth • Data: LaDe-D + Amazon–MIT</span><span>Historical research · no live order feed</span></footer>
 </main>
}

export function WeatherDialog({open,setOpen,city,setCity}){
 const ref=useRef(null),[weather,setWeather]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[revision,setRevision]=useState(0);
 useEffect(()=>{if(open)ref.current?.showModal();else if(ref.current?.open)ref.current.close()},[open]);
 useEffect(()=>{if(!open)return;let active=true;setWeather(null);setBusy(true);setError('');fetch('/api/live/weather?city='+encodeURIComponent(city)).then(r=>{if(!r.ok)throw Error('Weather source unavailable');return r.json()}).then(v=>{if(active)setWeather(v)}).catch(()=>{if(active)setError('Current weather unavailable. No substitute values shown.')}).finally(()=>{if(active)setBusy(false)});return()=>{active=false}},[open,city,revision]);
 return <dialog ref={ref} className="atlas-help weather-dialog" onClose={()=>setOpen(false)} onCancel={()=>setOpen(false)}><div className="dialog-top"><span className="eyebrow">CURRENT CONTEXT / WEATHER</span><button className="icon-btn" aria-label="Close weather" onClick={()=>setOpen(false)}><X size={21}/></button></div><h2>Weather briefing</h2><label className="route-picker">City<select aria-label="Weather city" value={city} onChange={e=>setCity(e.target.value)}>{['Yantai','Delhi','Noida','Bengaluru'].map(c=><option key={c}>{c}</option>)}</select></label>
 {busy&&<p role="status">Fetching current weather estimate…</p>}{error&&<p className="notice" role="status">{error}</p>}
 {weather&&<><div className="weather-temp">{weather.temperature} {weather.units.temperature}</div><div className="metric-row"><span>Wind</span><b>{weather.wind_speed} {weather.units.wind_speed}</b></div><div className="metric-row"><span>Precipitation</span><b>{weather.precipitation} {weather.units.precipitation}</b></div><p className="fine-print">{weather.local_time} · {weather.timezone} · {weather.freshness.toUpperCase()} model estimate</p>{weather.forecast?.length>0&&<div className="weather-hours">{weather.forecast.map(f=><div key={f.time}><span>{f.time.slice(11,16)}</span><b>{f.precipitation_probability??'—'}%</b><small>Rain chance</small></div>)}</div>}</>}
 <button className="ghost full" onClick={()=>setRevision(r=>r+1)} disabled={busy}><RefreshCw size={15}/> Refresh weather</button><p className="notice">Live weather estimates are separate from the historical delivery models, not a basis for live dispatch.</p><p className="fine-print">Source: <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo · CC BY 4.0</a></p></dialog>
}

export function RoutePlot({route,index,onSelect}){
 const project=useMemo(()=>{if(!route.length)return null;const xs=route.map(p=>Number(p.lng)),ys=route.map(p=>Number(p.lat));const midLat=(Math.min(...ys)+Math.max(...ys))/2,cos=Math.cos(midLat*Math.PI/180);const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);const scale=Math.min(850/Math.max(.00001,(maxX-minX)*cos),450/Math.max(.00001,maxY-minY));return p=>[500+(Number(p.lng)-(minX+maxX)/2)*cos*scale,270-(Number(p.lat)-(minY+maxY)/2)*scale]},[route]);
 if(!project)return <div className="scene-empty">Loading historical route…</div>;
 const pts=route.map(project),active=pts[Math.min(index,pts.length-1)];
 return <div className="route-plot"><svg viewBox="0 0 1000 540" role="group" aria-label="Anonymized stop order, not road geometry"><defs><pattern id="route-grid" width="50" height="50" patternUnits="userSpaceOnUse"><path d="M50 0H0V50" stroke="#c1bba4" strokeWidth=".7" fill="none"/></pattern></defs><rect width="1000" height="540" fill="url(#route-grid)"/><polyline points={pts.map(p=>p.join(',')).join(' ')} fill="none" stroke="#456d75" strokeOpacity=".8" strokeWidth="1.7"/>{route.map((p,i)=><g key={i} className="route-point" onClick={()=>onSelect({title:p.type==='Station'?'Depot':`Sequence position ${i+1}`,rows:[['Sequence position',String(i+1)],['Coordinates','Anonymized']]})}>{p.type==='Station'?<path d={`M${pts[i][0]},${pts[i][1]-8}l8,8l-8,8l-8,-8Z`} fill="#9c3d25"/>:<circle cx={pts[i][0]} cy={pts[i][1]} r={2.6} fill="#305a61"/>}<title>{p.type==='Station'?'Depot':`Sequence position ${i+1}`}</title></g>)}<circle cx={active[0]} cy={active[1]} r="9" stroke="#fff5df" strokeWidth="3" fill="#ad4328"/></svg><div className="map-caption"><i className="legend-dot"/> Stop <i className="legend-diamond"/> Depot · active point highlighted · not road paths</div></div>
}
