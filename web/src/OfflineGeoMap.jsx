import React,{useMemo,useRef,useState,useEffect} from 'react';
import {Plus,Minus,RotateCcw,MapPin} from 'lucide-react';
import land from './geo/yantai-land.json';
const [WEST,SOUTH,EAST,NORTH]=land.bounds, W=1000, H=(Math.log(Math.tan(Math.PI/4+NORTH*Math.PI/360))-Math.log(Math.tan(Math.PI/4+SOUTH*Math.PI/360)))/((EAST-WEST)*Math.PI/180)*W;
const merc=lat=>Math.log(Math.tan(Math.PI/4+lat*Math.PI/360));
const xy=(lng,lat)=>[(lng-WEST)/(EAST-WEST)*W,(merc(NORTH)-merc(lat))/(merc(NORTH)-merc(SOUTH))*H];
const fmt=(x,d=0)=>Number(x).toLocaleString('en-IN',{maximumFractionDigits:d,minimumFractionDigits:d});
const pathFor=poly=>poly.map(ring=>ring.map((p,i)=>`${i===0?'M':'L'}${xy(p[0],p[1]).map(v=>v.toFixed(2)).join(' ')}`).join(' ')+' Z').join(' ');
const paths=land.polygons.map(pathFor);
const km=(lat,lng,p)=>{const r=x=>x*Math.PI/180,a=r(lat),b=r(p.lat),d=Math.sin((b-a)/2)**2+Math.cos(a)*Math.cos(b)*Math.sin(r(p.lng-lng)/2)**2;return 6371*2*Math.asin(Math.sqrt(Math.min(1,Math.max(0,d))))};
const initial=()=>({z:1,x:W/2,y:H/2});
export default function OfflineGeoMap({demand,candidates,selected,onSelect,resetKey}){
 const [camera,setCamera]=useState(initial),svg=useRef(null),drag=useRef(null),[viewWidth,setViewWidth]=useState(W);
 useEffect(()=>{const node=svg.current;const resize=()=>{if(node.clientHeight>0)setViewWidth(Math.min(W,Math.max(W*.55,H*node.clientWidth/node.clientHeight)))};const observer=new ResizeObserver(resize);observer.observe(node);resize();return()=>observer.disconnect()},[]);
 const peak=useMemo(()=>Math.max(1,...demand.map(p=>p.orders)),[demand]);
 useEffect(()=>setCamera(initial()),[resetKey]);
 const zoomBy=delta=>setCamera(c=>({...c,z:Math.max(1,Math.min(3,c.z+delta))}));
 const view=[camera.x-viewWidth/(2*camera.z),camera.y-H/(2*camera.z),viewWidth/camera.z,H/camera.z].join(' ');
 const pick=p=>{const active=candidates.filter(h=>selected.includes(h.candidate_id));const near=active.length?Math.min(...active.map(h=>km(p.lat_bin,p.lng_bin,h))):null;onSelect?.({title:'Delivery demand area',rows:[['Grid ID',`${p.lat_bin}, ${p.lng_bin}`],['Recorded orders',fmt(p.orders)],['Nearest selected warehouse',near===null?'—':fmt(near,2)+' km'],['Relative to busiest area',fmt(100*p.orders/peak,1)+'%']]})};
 const hub=p=>onSelect?.({title:`Candidate hub ${p.candidate_id+1}`,rows:[['Location',p.lat.toFixed(4)+', '+p.lng.toFixed(4)],['Selected',selected.includes(p.candidate_id)?'Yes':'No'],['Site','Hypothetical']]});
 const scale=20/km((NORTH+SOUTH)/2,WEST,{lat:(NORTH+SOUTH)/2,lng:EAST})*W;
 function down(e){if(e.button!==0||e.target.closest('.geo-point,.geo-hub'))return;const matrix=svg.current.getScreenCTM();if(!matrix)return;drag.current={x:e.clientX,y:e.clientY,c:camera,scale:matrix.a};e.currentTarget.setPointerCapture(e.pointerId)}
 function move(e){const d=drag.current;if(!d)return;setCamera({...d.c,x:Math.max(0,Math.min(W,d.c.x-(e.clientX-d.x)/d.scale)),y:Math.max(0,Math.min(H,d.c.y-(e.clientY-d.y)/d.scale))})}
 return <div className="offline-geo" aria-label="Offline geographic Yantai map">
 <svg ref={svg} viewBox={view} role="group" aria-label="Geographic coastline and historical Yantai demand, not roads" onPointerDown={down} onPointerMove={move} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null}>
 <defs><pattern id="atlas-paper-grain" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M1 2h.5M5 6h.5" stroke="#82765f" opacity=".14" strokeWidth=".6"/></pattern></defs>
 <rect width={W} height={H} fill="#31586a"/>
 <g fill="#e5dfc6" stroke="#a5a88b" strokeWidth="1.1" fillRule="evenodd">{paths.map((d,i)=><path key={i} d={d}/>)}</g>
 <g fill="url(#atlas-paper-grain)" fillRule="evenodd" pointerEvents="none">{paths.map((d,i)=><path key={i} d={d}/>)}</g>
 <g stroke="#c1c5b7" strokeOpacity=".36" strokeDasharray="2 7" strokeWidth=".65" pointerEvents="none">{[119,119.5,120,120.5,121,121.5,122,122.5,123].map(lng=>{const [x]=xy(lng,SOUTH);return <line key={lng} x1={x} x2={x} y1={0} y2={H}/>})}{[36.5,37,37.5,38].map(lat=>{const [,y]=xy(WEST,lat);return <line key={lat} x1={0} x2={W} y1={y} y2={y}/>})}</g>
 <g fill="#f3eedc" fontSize="12" fontFamily="Georgia,serif" pointerEvents="none">{[119,119.5,120,120.5,121,121.5,122,122.5,123].map(lng=><text key={lng} x={xy(lng,SOUTH)[0]+5} y={17}>{lng}°E</text>)}{[36.5,37,37.5,38].map(lat=><text key={lat} x={8} y={xy(WEST,lat)[1]-6}>{lat}°N</text>)}</g>
 <g pointerEvents="none" fill="#eee7d4" fontFamily="Georgia,serif" fontStyle="italic" fontSize="18" letterSpacing="3" opacity=".8"><text x={xy(119.55,38.12)[0]} y={xy(119.55,38.12)[1]}>BOHAI SEA</text><text x={xy(122,36.55)[0]} y={xy(122,36.55)[1]}>YELLOW SEA</text></g>
 <g>{demand.map((p,i)=>{const [x,y]=xy(p.lng_bin,p.lat_bin),t=p.orders/peak,r=1.1+4*Math.sqrt(t);return <circle key={i} cx={x} cy={y} r={r} fill={t>.6?'#142e34':'#315d61'} opacity={.45+.55*Math.sqrt(t)} onClick={()=>pick(p)} className="geo-point"><title>{p.lat_bin}, {p.lng_bin} · {fmt(p.orders)} orders</title></circle>})}</g>
 <g>{candidates.map(p=>{const [x,y]=xy(p.lng,p.lat),active=selected.includes(p.candidate_id),r=active?10:4;return <g key={p.candidate_id} tabIndex={0} role="button" aria-label={`Candidate hub ${p.candidate_id+1}${active?', selected':''}`} className="geo-hub" onClick={()=>hub(p)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();hub(p)}}}><path d={`M${x},${y-r} L${x+r},${y} L${x},${y+r} L${x-r},${y} Z`} fill={active?'#a84428':'#a9a48d'} stroke="#fff7e6" strokeWidth={active?2:1.2}/>{active&&<text x={x+13} y={y+4} fill="#813018" stroke="#fff4dd" strokeWidth="3" paintOrder="stroke" fontSize="16" fontFamily="Georgia,serif" fontWeight="bold">Hub {p.candidate_id+1}</text>}</g>})}</g>
 <g transform={`translate(${W-65} 60)`} fill="#f6eddc" stroke="#f6eddc" pointerEvents="none"><text y="-20" textAnchor="middle" stroke="none" fontFamily="Georgia,serif" fontSize="15">N</text><path d="M0 -12L-7 12L0 7L7 12Z"/><line y1="8" y2="22" strokeWidth="1.3"/></g>
 <g transform={`translate(${W-120} ${H-28})`} stroke="#f8efdc" fill="#f8efdc" pointerEvents="none"><path d={`M0 -5V0H${scale}V-5`} fill="none" strokeWidth="1.5"/><text x={scale/2} y="-10" textAnchor="middle" stroke="none" fontFamily="Georgia,serif" fontSize="12">~20 km</text></g>
 </svg>
 <div className="geo-offline-credit"><MapPin size={12}/> <a href={land.url} target="_blank" rel="noreferrer">Natural Earth coastline</a> · no roads or terrain</div>
 <div className="geo-zoom"><button className="icon-btn" aria-label="Zoom geographic map in" onClick={()=>zoomBy(.25)}><Plus size={18}/></button><button className="icon-btn" aria-label="Zoom geographic map out" onClick={()=>zoomBy(-.25)}><Minus size={18}/></button><button className="icon-btn" aria-label="Reset geographic map zoom" onClick={()=>setCamera(initial())}><RotateCcw size={16}/></button></div>
 </div>
}
