import React,{useEffect,useRef} from 'react';
import {Map,NavigationControl,setWorkerUrl} from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
setWorkerUrl(workerUrl);
const STYLE='https://tiles.openfreemap.org/styles/positron';
function gridFeatures(demand){
 const peak=Math.max(1,...demand.map(p=>p.orders));
 return {type:'FeatureCollection',features:demand.map(p=>{
  const x=p.lng_bin,y=p.lat_bin,k=.0036,t=p.orders/peak;
  return {type:'Feature',geometry:{type:'Polygon',coordinates:[[[x-k,y-k],[x+k,y-k],[x+k,y+k],[x-k,y+k],[x-k,y-k]]]},properties:{orders:p.orders,ratio:t,height:70+Math.sqrt(t)*3200,lat:y,lng:x}};
 })};
}
function hubFeatures(candidates,selected){
 return {type:'FeatureCollection',features:candidates.map(p=>({type:'Feature',geometry:{type:'Point',coordinates:[p.lng,p.lat]},properties:{id:p.candidate_id,latitude:p.lat,longitude:p.lng,selected:selected.includes(p.candidate_id)}}))};
}
function km(lat,lng,p){
 const rad=x=>x*Math.PI/180,a=rad(lat),b=rad(p.lat),x=Math.sin((b-a)/2)**2+Math.cos(a)*Math.cos(b)*Math.sin(rad(p.lng-lng)/2)**2;return 6371*2*Math.asin(Math.sqrt(Math.min(1,Math.max(0,x))));
}
export default function GeoMap({demand,candidates,selected,onSelect,onFail}){
 const node=useRef(null),instance=useRef(null),sel=useRef(selected),selectRef=useRef(onSelect),failRef=useRef(onFail);
 sel.current=selected;selectRef.current=onSelect;failRef.current=onFail;
 useEffect(()=>{
  if(!node.current)return;let alive=true,loaded=false;let map;
  let timer;
  function fail(){if(!alive||loaded)return;clearTimeout(timer);failRef.current?.('OpenFreeMap is unavailable on this connection. Showing offline geographic map.');}
  try{
   map=new Map({container:node.current,style:STYLE,center:[121.20,37.48],zoom:9.1,pitch:57,bearing:-28,maxPitch:75,antialias:true,attributionControl:true});
   instance.current=map;map.addControl(new NavigationControl({visualizePitch:true}),'bottom-left');
  }catch{fail();return;}
  timer=setTimeout(fail,10000);
  map.on('error',()=>{if(!loaded)fail()});
  map.on('load',()=>{
   if(!alive)return;clearTimeout(timer);
   try{
    map.addSource('demand3d',{type:'geojson',data:gridFeatures(demand)});
    map.addLayer({id:'demand3d',type:'fill-extrusion',source:'demand3d',paint:{
     'fill-extrusion-height':['get','height'],'fill-extrusion-base':0,
     'fill-extrusion-color':['interpolate',['linear'],['get','ratio'],0,'#8caaa2',.35,'#527d7c',.75,'#315d61',1,'#183b43'],'fill-extrusion-opacity':.77
    }});
    map.addSource('hubs3d',{type:'geojson',data:hubFeatures(candidates,sel.current)});
    map.addLayer({id:'hubs3d',type:'circle',source:'hubs3d',paint:{'circle-radius':['case',['get','selected'],9,4],'circle-color':['case',['get','selected'],'#a84428','#a9a48d'],'circle-stroke-color':'#fff4dd','circle-stroke-width':2}});
    map.addLayer({id:'hub-label',type:'symbol',source:'hubs3d',filter:['==',['get','selected'],true],layout:{'text-field':['concat','Hub ',['to-string',['+',['get','id'],1]]],'text-size':12,'text-offset':[0,1.7]},paint:{'text-color':'#813018','text-halo-color':'#fff4dd','text-halo-width':1.5}});
    map.on('click','demand3d',e=>{
     const p=e.features?.[0]?.properties;if(!p)return;
     const active=candidates.filter(h=>sel.current.includes(h.candidate_id));
     const near=active.length?Math.min(...active.map(h=>km(p.lat,p.lng,h))):null;
     selectRef.current?.({title:'Historical demand cell',rows:[['Grid ID',`G:${Number(p.lat).toFixed(2)},${Number(p.lng).toFixed(2)}`],['Order volume',Number(p.orders).toLocaleString('en-IN')],['Nearest selected hub',near===null?'—':near.toFixed(2)+' km'],['Peak share',(p.ratio*100).toFixed(1)+'% of peak cell']]});
    });
    map.on('click','hubs3d',e=>{const p=e.features?.[0]?.properties;if(p)selectRef.current?.({title:`Candidate hub ${p.id+1}`,rows:[['Location',Number(p.latitude).toFixed(4)+', '+Number(p.longitude).toFixed(4)],['Selected',sel.current.includes(p.id)?'Yes':'No'],['Site','Hypothetical']]})});
    for(const layer of ['hubs3d','demand3d']){map.on('mouseenter',layer,()=>map.getCanvas().style.cursor='pointer');map.on('mouseleave',layer,()=>map.getCanvas().style.cursor='')}
    if(map.getCanvas().clientHeight<10||map.getCanvas().clientWidth<10){fail();return;}
    loaded=true;
   }catch{fail()}
  });
  const resize=new ResizeObserver(()=>map.resize());resize.observe(node.current);
  return()=>{alive=false;clearTimeout(timer);resize.disconnect();instance.current=null;map.remove()};
 },[demand,candidates]);
 useEffect(()=>{const s=instance.current?.getSource('hubs3d');if(s)s.setData(hubFeatures(candidates,selected))},[selected,candidates]);
 return <div className="geo-map" ref={node} aria-label="OpenStreetMap-based historical Yantai demand map"/>;
}
