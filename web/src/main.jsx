import React,{useEffect,useMemo,useState,useId,useRef} from 'react';
import {createRoot} from 'react-dom/client';
import {Activity,Box,ChartNoAxesCombined,ChevronRight,Clock3,Compass,Database,Layers,MapPin,Move3d,Package,RefreshCw,Route,ShieldCheck,Truck,Wallet,LayoutDashboard,AlertTriangle,ArrowRight} from 'lucide-react';
import Copilot from './Copilot.jsx';
import {ETALab,AllocationLab,RoutingLab,ExportReport,ForecastLab,CostStressLab} from './ProductionLabs.jsx';
import WorkspaceShell,{MODULES} from './WorkspaceShell.jsx';
import {AtlasMap,WeatherDialog} from './AtlasMap.jsx';
import {RouteWorkbench,DemandWorkbench,PricingWorkbench,methodName} from './AnalyticTools.jsx';
import '@fontsource/inter/latin-400.css';
import '@fontsource/inter/latin-500.css';
import '@fontsource/inter/latin-600.css';
import '@fontsource/inter/latin-700.css';
import './atlas.css';
const fmt=(n,d=0)=>Number(n).toLocaleString('en-IN',{maximumFractionDigits:d,minimumFractionDigits:d});
const api=async(path,opt)=>{const r=await fetch('/api/'+path,opt);if(!r.ok)throw Error('API error '+r.status);return r.json()};
const tabs=MODULES.map(m=>[m.id,m.label]);
const EMPTY=[];
function Kpi({label,value,detail,icon:Icon,variant='fact',badge}) {
 return <article className={`kpi ops-card ${variant}`}><div className="kpi-label">{label}{Icon&&<Icon size={16}/>}</div><div className="kpi-value tabular-nums">{value}</div><div className="kpi-detail">{badge&&<span className="delta-pill tabular-nums">{badge}</span>}{detail}</div></article>
}
function Section({title,sub,children,tools}){
 return <section className="panel ops-card"><div className="panel-head"><div><h2>{title}</h2><p>{sub}</p></div>{tools}</div>{children}</section>
}
function Table({rows,cols,onRowClick,selectedRow}){
 return <div className="table-scroll"><table><thead><tr>{cols.map((c,i)=><th key={i}>{c[1]}</th>)}</tr></thead><tbody>{rows.map((r,i)=>{
  const selected=selectedRow?.(r);
  return <tr key={i} className={`${onRowClick?'selectable':''} ${selected?'selected':''}`} aria-selected={onRowClick?!!selected:undefined} tabIndex={onRowClick?0:undefined} onClick={onRowClick?()=>onRowClick(r):undefined} onKeyDown={onRowClick?e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();onRowClick(r)}}:undefined}>{cols.map(([k,l,f],j)=><td key={j} className={typeof r[k]==='number'?'tabular-nums':undefined}>{f?f(r[k],r):r[k]}</td>)}</tr>
 })}</tbody></table></div>
}
function ComparisonTrend({rows,primary,reference,primaryLabel,referenceLabel,aria,unit=''}){
 const [hover,setHover]=useState(null),root=useRef(null),id=useId().replace(/:/g,'');
 if(!rows.length)return null;
 const W=760,H=190,max=Math.max(1,...rows.flatMap(r=>[r[primary],r[reference]]))*1.1;
 const x=i=>40+i/Math.max(1,rows.length-1)*(W-58), y=v=>H-28-v/max*(H-50);
 const coords=k=>rows.map((r,i)=>`${x(i)},${y(r[k])}`).join(' ');
 const area=`M ${x(0)} ${H-28} L ${rows.map((r,i)=>`${x(i)} ${y(r[primary])}`).join(' L ')} L ${x(rows.length-1)} ${H-28} Z`;
 function show(e){
  const svg=e.currentTarget, matrix=svg.getScreenCTM();if(!matrix)return;
  const pt=svg.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;const local=pt.matrixTransform(matrix.inverse());
  const i=Math.max(0,Math.min(rows.length-1,Math.round((local.x-40)/(W-58)*(rows.length-1))));
  const rect=root.current.getBoundingClientRect();
  setHover({i,left:Math.max(8,Math.min(e.clientX-rect.left+12,rect.width-190)),top:Math.max(4,Math.min(e.clientY-rect.top-80,rect.height-110))});
 }
 const item=hover?rows[hover.i]:null;
 return <div className="chart" ref={root}><svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={aria} tabIndex={0} onPointerMove={show} onPointerLeave={()=>setHover(null)} onBlur={()=>setHover(null)} onKeyDown={e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key))return;e.preventDefault();setHover(h=>({i:Math.min(rows.length-1,Math.max(0,(h?.i??0)+(e.key==='ArrowRight'?1:-1))),left:12,top:8}))}}>
  <defs><linearGradient id={id} x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#315d61" stopOpacity=".22"/><stop offset="100%" stopColor="#315d61" stopOpacity="0"/></linearGradient></defs>
  {[0,.25,.5,.75,1].map(f=><g key={f}><line x1="40" x2={W-18} y1={y(f*max)} y2={y(f*max)} stroke="rgba(93, 88, 70, 0.22)" strokeDasharray="4 4"/><text x="4" y={y(f*max)+4}>{fmt(f*max)}</text></g>)}
  <path d={area} fill={`url(#${id})`}/>
  <polyline fill="none" stroke="#a84428" strokeWidth="2" strokeDasharray="4 4" points={coords(reference)}/>
  <polyline fill="none" stroke="#315d61" strokeWidth="2" strokeLinejoin="round" points={coords(primary)}/>
  {item&&<><line x1={x(hover.i)} x2={x(hover.i)} y1="12" y2={H-28} stroke="#a69c86" strokeOpacity=".5" strokeDasharray="3 4"/><circle cx={x(hover.i)} cy={y(item[primary])} r="4" fill="#315d61" stroke="#fff7e6" strokeWidth="1.5"/><circle cx={x(hover.i)} cy={y(item[reference])} r="3" fill="#a84428"/></>}
  <text x="40" y={H-7}>{rows[0].date}</text><text x={W-75} y={H-7}>{rows.at(-1).date}</text>
 </svg>{item&&<div className="chart-tooltip" role="status" style={{left:hover.left,top:hover.top}}><strong className="tabular-nums">{item.date}</strong><div className="tooltip-row"><span>{primaryLabel}</span><b>{fmt(item[primary],1)}{unit}</b></div><div className="tooltip-row"><span>{referenceLabel}</span><b>{fmt(item[reference],1)}{unit}</b></div></div>}
 <div className="legend"><span><i className="mint"/>{primaryLabel}</span><span><i className="gray"/>{referenceLabel}</span></div></div>
}
function Trend({rows}){return <ComparisonTrend rows={rows} primary="mae" reference="baseline_mae" primaryLabel="Model average error" referenceLabel="Historical rule error" aria="Daily delivery estimate error comparison" unit=" min"/>}
function DemandTrend({rows}){return <ComparisonTrend rows={rows} primary="forecast" reference="orders" primaryLabel="Forecast" referenceLabel="Recorded orders" aria="Actual recorded orders and forecast trend"/>}
function Evidence({title,children}){return <details className="evidence"><summary>{title}</summary><div className="evidence-body">{children}</div></details>}
function PageHead({page,description}){const i=MODULES.findIndex(x=>x.id===page),m=MODULES[i];return <div className="atlas-page-head"><div><p className="eyebrow">{String(i+1).padStart(2,'0')} / {m.label.toUpperCase()}</p><h1>{m.title}</h1><p>{description||m.question}</p></div><div className="edition-tag">Historical research<br/><span>Illustrative planning, not live operations</span></div></div>}
function Finding({number,label,children}){return <div className="finding"><div><strong>{number}</strong><span>{label}</span></div><p>{children}</p></div>}
function App(){
 const [page,setPageState]=useState('twin'),[twinMode,setTwinMode]=useState('network'),[city,setCity]=useState('Yantai'),[weatherOpen,setWeatherOpen]=useState(false),[copilotOpen,setCopilotOpen]=useState(false),[data,setData]=useState(null),[error,setError]=useState(''),[hubs,setHubs]=useState(2),[capacity,setCapacity]=useState(50),[routeId,setRouteId]=useState(1),[routePoints,setRoutePoints]=useState(EMPTY),[routeLoadError,setRouteLoadError]=useState(''),[routeMethod,setRouteMethod]=useState('Local search (soft windows)'),[cost,setCost]=useState({fixed_hub_cost:5000,proxy_cost_per_km:1,fee_per_order:8}),[scenario,setScenario]=useState(null),[scenarioError,setScenarioError]=useState('');
 const setPage=p=>{setPageState(p);window.scrollTo({top:0,behavior:'instant'})};
 useEffect(()=>{let active=true;Promise.all(['overview','eta','routes','warehouse','demand','transfer'].map(x=>api(x))).then(([overview,eta,routes,warehouse,demand,transfer])=>{if(active)setData({overview,eta,routes,warehouse,demand,transfer})}).catch(e=>{if(active)setError(e.message)});return()=>{active=false}},[]);
 useEffect(()=>{let active=true;const timer=setTimeout(()=>api('scenario',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cost)}).then(v=>{if(active){setScenario(v);setScenarioError('')}}).catch(e=>{if(active)setScenarioError(e.message)}),180);return()=>{active=false;clearTimeout(timer)}},[cost]);
 const selected=useMemo(()=>data?data.warehouse.scenarios.find(x=>x.hub_count===hubs).candidate_ids.split(',').map(Number):[],[data,hubs]);
 useEffect(()=>{if(page!=='routes'&&!(page==='twin'&&twinMode==='replay'))return;let active=true;setRoutePoints(EMPTY);setRouteLoadError('');api('routes/'+routeId+'/geometry').then(x=>{if(active)setRoutePoints(x.points)}).catch(e=>{if(active)setRouteLoadError(e.message)});return()=>{active=false}},[page,routeId,twinMode]);
 const route=useMemo(()=>routePoints.filter(x=>x.method===routeMethod&&x.route===routeId),[routePoints,routeMethod,routeId]);
 if(error)return <main className="state"><AlertTriangle size={32}/><h1>Unable to load ShipSense</h1><p>The local service may not be running. Start FastAPI, then retry.</p><button className="primary" onClick={()=>location.reload()}>Retry</button><small>{error}</small></main>;
 if(!data)return <main className="state"><Compass size={48}/><h2>Opening the atlas</h2><p>Loading historical research data…</p></main>;
 const {overview,eta,routes,warehouse,demand,transfer}=data,m=overview.metrics,e=eta.metrics;
 const improvement=(1-e.model_mae_min/e.baseline_mae_min)*100,demandImprovement=(1-demand.metrics.test_mae/demand.metrics.baseline_mae)*100;
 const currentNetwork=warehouse.scenarios.find(z=>z.hub_count===hubs);
 const best=!scenarioError&&scenario&&Object.keys(cost).every(k=>scenario.assumptions[k]===cost[k])?scenario.scenarios.find(x=>x.hub_count===scenario.lowest_cost_hubs):null;
 const routeProps={routes,overview,routeId,setRouteId,routeMethod,setRouteMethod,route,routeLoadError};
 const mapProps={data,hubs,setHubs,selected,setPage,openWeather:()=>setWeatherOpen(true),mode:twinMode,onModeChange:setTwinMode,route,routeId,setRouteId,routeMethod,setRouteMethod,routeLoadError,RouteWorkbench};
 const onCopilotAction=a=>{
  if(!a||!tabs.some(t=>t[0]===a.view))return;
  if(Number.isInteger(a.hubs)&&a.hubs>=1&&a.hubs<=4)setHubs(a.hubs);
  if(Number.isInteger(a.routeId)&&a.routeId>=1&&a.routeId<=routes.pilot_count)setRouteId(a.routeId);
  if(overview.route_totals.some(r=>r.method===a.routeMethod))setRouteMethod(a.routeMethod);
  if(['network','replay'].includes(a.mode))setTwinMode(a.mode);
  if(a.weather)setWeatherOpen(true);
  setPage(a.view);setCopilotOpen(false);
 };
 const summary=[
  ['eta','Delivery estimates',fmt(improvement,1)+'% lower error','The predictive model improves on a historical regional/time-of-day rule, but average error is still substantial.'],
  ['demand','Rider planning',fmt(demandImprovement,1)+'% lower error','A seven-day average outperformed the same-day last-week comparison for recorded demand.'],
  ['routes','Route sequences','13 example routes','Compare modeled travel time and late stops; a shorter route is not always the best time-window plan.'],
  ['network','Warehouse locations',fmt(currentNetwork.test_mean_km,2)+' km',`Average straight-line distance with ${hubs} hypothetical ${hubs===1?'site':'sites'}.`],
  ['pricing','Network cost','4 scenarios','Test your own fixed cost, distance cost and fee assumptions.']
 ];
 return <><WorkspaceShell tabs={tabs} page={page} setPage={setPage} openCopilot={()=>setCopilotOpen(true)} openWeather={()=>setWeatherOpen(true)}>
 {(page==='twin'||page==='network')?<AtlasMap key={page} {...mapProps} networkOnly={page==='network'}/>:<main className="atlas-sheet analytics-main" key={page}>
 {page==='overview'&&<>
  <PageHead page={page} description="A decision-first briefing of the three historical logistics studies."/>
  <div className="briefing-layout"><section className="briefing-main"><span className="eyebrow">THE BIG PICTURE</span><h2>Understand your delivery network before changing it.</h2><p className="briefing-lede">ShipSense compares where orders occurred, how reliable delivery estimates were, and how different delivery or warehouse plans might perform.</p><div className="finding-rule"/><div className="findings"><Finding number={fmt(m.raw_orders)} label="Historical orders">Yantai · 184 observed dates</Finding><Finding number={fmt(e.test_n)} label="Later orders used for testing">Kept separate from training and calibration.</Finding><Finding number={fmt(routes.pilot_count)} label="Example routes">An independent Amazon–MIT historical pilot.</Finding></div><button className="primary" onClick={()=>{setTwinMode('network');setPage('twin')}}>Explore the atlas <ArrowRight size={16}/></button></section>
  <section className="briefing-index"><h2>Choose a decision</h2>{summary.map(([id,label,value,detail])=><button key={id} onClick={()=>setPage(id)}><div><span className="eyebrow">{label}</span><strong>{value}</strong><p>{detail}</p></div><ArrowRight size={19}/></button>)}</section></div>
  <Section title="Delivery estimate error over time" sub="Lower is better. Each point compares the two methods on later historical data."><Trend rows={eta.daily}/></Section><ExportReport overview={overview}/>
 </>}
 {page==='eta'&&<>
  <PageHead page={page} description="Original Yantai benchmark (v2), plus new v4 model inference and independent city reliability."/>
  <div className="decision-band"><div><p className="eyebrow">AVERAGE ABSOLUTE ERROR</p><div className="hero-number">{fmt(e.model_mae_min,1)} <em>min</em></div><p>On average, the estimate was off by about {Math.round(e.model_mae_min)} minutes in either direction.</p></div><div><p className="eyebrow">COMPARED WITH THE OLD RULE</p><strong className="medium-number">{fmt(improvement,1)}% lower error</strong><p>The historical regional/hour rule missed by {fmt(e.baseline_mae_min,1)} minutes on average. Lower is better, but this is not a precise live arrival estimate.</p></div><div><p className="eyebrow">ESTIMATED TIME RANGES</p><strong className="medium-number">{fmt(e.coverage*100,1)}%</strong><p>Actual delivery times fell inside the estimated ranges this often. The average range was {fmt(e.interval_width_min,0)} minutes wide, so uncertainty remains substantial.</p></div></div>
  <div className="editorial-split"><Section title="How reliable was it across dates?" sub="Use arrow keys or hover a date to compare average error in minutes."><Trend rows={eta.daily}/></Section><aside className="paper-note"><p className="eyebrow">READ THE CHART</p><h2>Less error is better.</h2><p>When the blue-green line is below the rust-colored reference, the model was more accurate on that historical date. This is measured across {fmt(e.test_n)} later orders.</p><button className="ghost full" onClick={()=>setCopilotOpen(true)}>Ask about delivery estimates <ArrowRight size={15}/></button></aside></div>
  <ETALab/><Evidence title="Detailed evidence · region by region"><Table rows={eta.regions} cols={[[ 'region_id','Region'],['orders','Orders',v=>fmt(v)],['mae','Model error (min)',v=>fmt(v,1)],['baseline_mae','Rule error (min)',v=>fmt(v,1)],['coverage','Inside range',v=>fmt(100*v,1)+'%']]}/></Evidence>
  <Evidence title="Model methodology · training and validation"><p>Only features known at order acceptance were used. No delivery GPS. Training, calibration and subsequent test periods were separated.</p><div className="metric-row"><span>Training orders</span><b>{fmt(e.train_n)}</b></div><div className="metric-row"><span>Calibration orders</span><b>{fmt(e.calibration_n)}</b></div><div className="metric-row"><span>Mean absolute error (MAE)</span><b>{fmt(e.model_mae_min,2)} min</b></div><div className="metric-row"><span>Empirical interval coverage / 90% target</span><b>{fmt(e.coverage*100,2)}%</b></div><p className="notice">The older ShipSense 70.85-minute result used a different retrospective split and delivery GPS. Not comparable.</p></Evidence>
  {transfer?.available&&<Evidence title="Independent city test · Jilin"><p>Separate distance/hour/type model trained on Yantai only. Compare model and global median within each city, not across unrelated feature sets.</p><Table rows={[{city:'Yantai later holdout',...transfer.evaluation.source_city_holdout},{city:'Jilin external city',...transfer.evaluation.external_city}]} cols={[[ 'city','Dataset'],['orders','Orders',v=>fmt(v)],['model_mae_min','Model error (min)',v=>fmt(v,1)],['global_median_mae_min','Baseline error (min)',v=>fmt(v,1)]]}/></Evidence>}
 </>}
 {page==='demand'&&<>
  <PageHead page={page} description="Look at a recorded day, compare expected orders, and estimate rider-equivalent capacity."/>
  <div className="decision-band compact"><div><p className="eyebrow">FORECAST AVG. ERROR</p><strong className="medium-number">{fmt(demand.metrics.test_mae,1)} orders</strong><p>Per region per day, versus {fmt(demand.metrics.baseline_mae,1)} using last week.</p></div><div><p className="eyebrow">WHAT TO DO</p><strong className="medium-number">{fmt(demandImprovement,1)}% lower error</strong><p>Choose a day and region below, then change the rider throughput assumption.</p></div><div><p className="eyebrow">HISTORICAL EVALUATION</p><strong className="medium-number">{demand.metrics.test_days} days</strong><p>One-day-ahead rolling prediction, not a live forecast.</p></div></div>
  <DemandWorkbench demand={demand} capacity={capacity} setCapacity={setCapacity} Trend={DemandTrend} Table={Table}/><ForecastLab/><AllocationLab dates={demand.daily.map(x=>x.date)}/>
  <Evidence title="Detailed evidence · all replay dates"><Table rows={demand.daily} cols={[[ 'date','Month-day'],['orders','Recorded orders',v=>fmt(v)],['forecast','Forecast orders',v=>fmt(v,1)],['baseline','Last-week orders',v=>fmt(v,1)],['forecast','Capacity units',v=>fmt(Math.ceil(v/capacity))]]}/><p className="fine-print">Chosen method: {demand.metrics.selection.replaceAll('_',' ')}. {fmt(demand.metrics.test_region_days)} test region-days. Capacity = predicted orders divided by assumed orders per rider-day, rounded up.</p></Evidence>
 </>}
 {page==='routes'&&<>
  <PageHead page={page} description="Select a route and compare stop sequences for driving time and modeled lateness."/>
  <div className="route-comparison">{overview.route_totals.map(r=><button className={routeMethod===r.method?'selected':''} key={r.method} aria-pressed={routeMethod===r.method} onClick={()=>setRouteMethod(r.method)}><span className="eyebrow">{methodName(r.method)}</span><strong>{fmt(r.matrix_travel_min,1)} <em>min</em></strong><span>{r.late_stops} modeled late stops · 13-route total</span></button>)}</div>
  <RouteWorkbench {...routeProps}/>
  <p className="plain-insight">Across these 13 examples, time-window planning produced fewer modeled late stops than the closest-next-stop method, while the actual driver sequence had lower total driving time. Choose according to the trade-off; no observed savings are claimed.</p>
  <RoutingLab/><Evidence title="Detailed evidence · compare each historical route"><Table rows={routes.benchmark} onRowClick={r=>{setRouteId(r.route);setRouteMethod(r.method)}} selectedRow={r=>r.route===routeId&&r.method===routeMethod} cols={[[ 'route','Route'],['station','Station'],['stops','Stops'],['method','Method',v=>methodName(v)],['matrix_travel_min','Driving min',v=>fmt(v,1)],['late_stops','Modeled late stops'],['soft_window_late_min','Late min',v=>fmt(v,1)]]}/><p className="fine-print">Time-window search objective: driving time + 2 × modeled lateness. Historical matrices and planned service; no global-optimality or road/GPS claims.</p></Evidence>
 </>}
 {page==='pricing'&&<>
  <PageHead page={page} description="Explore how distance and the cost of operating warehouses affect the modeled cost per order."/>
  <div className="decision-band compact"><div><p className="eyebrow">LOWEST MODELED TOTAL COST</p><strong className="medium-number">{best?fmt(best.cost)+' CU':'Calculating…'}</strong><p>Estimated cost using your assumptions.</p></div><div><p className="eyebrow">LOWEST-COST NETWORK</p><strong className="medium-number">{best?best.hub_count+' warehouses':'—'}</strong><p>Only among the four tested counts.</p></div><div><p className="eyebrow">BREAK-EVEN FEE</p><strong className="medium-number">{best?fmt(best.cost_per_order,2)+' CU':'—'}</strong><p>Per order, for the lowest-cost scenario.</p></div></div>
  <PricingWorkbench cost={cost} setCost={setCost} scenario={scenario} scenarioError={scenarioError} Table={Table}/><CostStressLab cost={cost}/>
  <Evidence title="How costs are calculated"><p>Total modeled cost = warehouse count × fixed warehouse cost + total straight-line distance × assumed cost per km. Modeled contribution = historical order count × assumed fee − modeled cost. No demand elasticity or observed profit.</p></Evidence>
 </>}
 <footer className="atlas-footer"><span>ShipSense · historical research portfolio</span><span>Data: <a href="https://huggingface.co/datasets/Cainiao-AI/LaDe-D" target="_blank" rel="noreferrer">LaDe-D</a> · <a href="https://registry.opendata.aws/amazon-last-mile-challenges/" target="_blank" rel="noreferrer">Amazon–MIT</a> (non-commercial research)</span></footer>
 </main>}
 </WorkspaceShell>
 <WeatherDialog open={weatherOpen} setOpen={setWeatherOpen} city={city} setCity={setCity}/>
 <Copilot open={copilotOpen} setOpen={setCopilotOpen} page={page} context={{hubs,route_id:routeId,route_method:routeMethod,city,...cost}} onAction={onCopilotAction}/>
 </>;
}
createRoot(document.getElementById('root')).render(<App/>);
