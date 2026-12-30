import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

function bounds(points){
 const xs=points.map(p=>Number(p.lng??p.lng_bin)),zs=points.map(p=>Number(p.lat??p.lat_bin));
 const minX=Math.min(...xs),maxX=Math.max(...xs),minZ=Math.min(...zs),maxZ=Math.max(...zs);
 const scale=20/Math.max(maxX-minX,maxZ-minZ,0.001);
 return p=>[(Number(p.lng??p.lng_bin)-(minX+maxX)/2)*scale,-(Number(p.lat??p.lat_bin)-(minZ+maxZ)/2)*scale];
}
const stops=[{t:0,color:'#adc1b4'},{t:.35,color:'#638c8a'},{t:.75,color:'#315d61'},{t:1,color:'#a84428'}];
function thermal(t){
 const value=Math.min(1,Math.max(0,t));let i=0;
 while(i<stops.length-2&&value>stops[i+1].t)i++;
 const a=stops[i],b=stops[i+1];
 return new THREE.Color(a.color).lerp(new THREE.Color(b.color),(value-a.t)/(b.t-a.t));
}
function distanceKm(a,b){
 const radians=v=>v*Math.PI/180,la=radians(a.lat_bin),lb=radians(b.lat),dlat=lb-la,dlng=radians(b.lng-a.lng_bin);
 const u=Math.sin(dlat/2)**2+Math.cos(la)*Math.cos(lb)*Math.sin(dlng/2)**2;
 return 6371*2*Math.asin(Math.sqrt(Math.min(1,Math.max(0,u))));
}
function gridInfo(p,hubs,peak){
 const near=hubs.length?Math.min(...hubs.map(h=>distanceKm(p,h))):null;
 return {title:'Historical demand cell',rows:[['Grid ID',`G:${p.lat_bin.toFixed(2)},${p.lng_bin.toFixed(2)}`],['Order volume',Number(p.orders).toLocaleString('en-IN')],['Nearest hub distance',near===null?'—':near.toFixed(2)+' km'],['Peak share',((p.orders/peak)*100).toFixed(1)+'% of peak cell']]};
}
function simpleLabel(p){return {title:p.type==='Station'?'Historical station':`Stop sequence ${p.sequence}`,rows:[['Latitude',Number(p.lat).toFixed(4)],['Longitude',Number(p.lng).toFixed(4)]]}}
export default function SpatialScene({demand=[],candidates=[],selected=[],route=[],mode='network',resetKey=0,onSelect,replayIndex=null}){
 const mount=useRef(null),replayMarkerRef=useRef(null),renderRef=useRef(null),selectRef=useRef(onSelect);selectRef.current=onSelect;const [fallback,setFallback]=useState(false);const [focus,setFocus]=useState(null);
 const points=mode==='route'?route:[...demand,...candidates];
 const displayPeak=Math.max(1,...demand.map(d=>d.orders)),activeHubs=candidates.filter(p=>selected.includes(p.candidate_id));
 useEffect(()=>{
  if(!points.length||!mount.current)return;
  setFallback(false);setFocus(null);
  const box=mount.current;let renderer;
  try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});}catch{setFallback(true);return;}
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.setClearColor(0xece6d6,0);
  box.appendChild(renderer.domElement);
  const scene=new THREE.Scene();scene.fog=new THREE.FogExp2('#e9e3d2',0.012);
  const camera=new THREE.PerspectiveCamera(43,1,0.1,120);camera.position.set(17,19,21);
  const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;controls.minDistance=10;controls.maxDistance=60;controls.maxPolarAngle=Math.PI/2.05;controls.target.set(0,0,0);controls.update();
  scene.add(new THREE.AmbientLight(0xfff0d7,1.45));const light=new THREE.DirectionalLight(0xfff5e1,1.9);light.position.set(-5,12,8);scene.add(light);
  const grid=new THREE.GridHelper(28,28,0x9f9b88,0xb0a994);grid.material.opacity=.35;grid.material.transparent=true;scene.add(grid);
  const platform=new THREE.Mesh(new THREE.PlaneGeometry(28,28),new THREE.MeshBasicMaterial({color:0xd8d7be,transparent:true,opacity:.38}));platform.rotation.x=-Math.PI/2;platform.position.y=-.025;scene.add(platform);
  const project=bounds(points);const pick=[];
  if(mode==='network'){
   const peak=Math.max(1,...demand.map(d=>d.orders));const hubs=candidates.filter(p=>selected.includes(p.candidate_id));
   const inst=new THREE.InstancedMesh(new THREE.BoxGeometry(.24,1,.24),new THREE.MeshStandardMaterial({color:0xffffff,emissive:0x10232b,emissiveIntensity:.3}),demand.length);
   const item=new THREE.Object3D();
   demand.forEach((p,i)=>{const [x,z]=project(p),t=p.orders/peak,h=.13+Math.sqrt(t)*4.2;
    item.position.set(x,h/2,z);item.scale.set(1,h,1);item.updateMatrix();inst.setMatrixAt(i,item.matrix);inst.setColorAt(i,thermal(t));});
   inst.instanceMatrix.needsUpdate=true;if(inst.instanceColor)inst.instanceColor.needsUpdate=true;
   inst.userData.infos=demand.map(p=>gridInfo(p,hubs,peak));scene.add(inst);pick.push(inst);
   for(const p of candidates){
    const [x,z]=project(p),active=selected.includes(p.candidate_id);
    const mesh=new THREE.Mesh(new THREE.OctahedronGeometry(active?.46:.23),new THREE.MeshStandardMaterial({color:active?0xa84428:0xa9a48d,emissive:active?0xa84428:0xb0a994,emissiveIntensity:active?.65:.15}));
    mesh.position.set(x,active?5.0:.8,z);
    mesh.userData.info={title:`Candidate hub ${p.candidate_id+1}${active?' · selected':''}`,rows:[['Latitude',p.lat.toFixed(4)],['Longitude',p.lng.toFixed(4)],['Site','Hypothetical']]};scene.add(mesh);pick.push(mesh);
    if(active){
     const stem=new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x,0,z),new THREE.Vector3(x,5,z)]),new THREE.LineBasicMaterial({color:0xa84428,transparent:true,opacity:.7}));scene.add(stem);
     const ring=new THREE.Mesh(new THREE.RingGeometry(.58,.65,48),new THREE.MeshBasicMaterial({color:0xa84428,side:THREE.DoubleSide,transparent:true,opacity:.9}));ring.rotation.x=-Math.PI/2;ring.position.set(x,.01,z);scene.add(ring);
     const halo=new THREE.Mesh(new THREE.RingGeometry(.65,.97,48),new THREE.MeshBasicMaterial({color:0xa84428,side:THREE.DoubleSide,transparent:true,opacity:.13}));halo.rotation.x=-Math.PI/2;halo.position.set(x,.011,z);scene.add(halo);
    }
   }
  }else{
   const curve=route.map(p=>{const [x,z]=project(p);return new THREE.Vector3(x,.18,z)});
   scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(curve),new THREE.LineBasicMaterial({color:0x315d61,transparent:true,opacity:.9})));
   if(replayIndex!==null){
    // Stylized delivery van, visual playback of stop order only (not a tracked vehicle).
    const marker=new THREE.Group();
    const bodyMat=new THREE.MeshStandardMaterial({color:0xe2f8fc,emissive:0x315d61,emissiveIntensity:.4});
    const cabMat=new THREE.MeshStandardMaterial({color:0x628a8a,emissive:0x315d61,emissiveIntensity:.5});
    const tyreMat=new THREE.MeshStandardMaterial({color:0xece6d6});
    const body=new THREE.Mesh(new THREE.BoxGeometry(.36,.25,.48),bodyMat);body.position.set(0,.21,-.07);marker.add(body);
    const cab=new THREE.Mesh(new THREE.BoxGeometry(.33,.22,.22),cabMat);cab.position.set(0,.18,.27);marker.add(cab);
    for(const x of [-.18,.18])for(const z of [-.22,.24]){const wheel=new THREE.Mesh(new THREE.CylinderGeometry(.075,.075,.055,10),tyreMat);wheel.rotation.z=Math.PI/2;wheel.position.set(x,.075,z);marker.add(wheel);}
    const glow=new THREE.Mesh(new THREE.RingGeometry(.31,.39,32),new THREE.MeshBasicMaterial({color:0xa84428,side:THREE.DoubleSide,transparent:true,opacity:.9}));glow.rotation.x=-Math.PI/2;glow.position.y=.01;marker.add(glow);
    const pt=curve[Math.min(curve.length-1,Math.max(0,replayIndex))];marker.position.set(pt.x,.19,pt.z);scene.add(marker);replayMarkerRef.current={marker,curve};
   }
   route.forEach(p=>{const [x,z]=project(p),station=p.type==='Station';const mesh=new THREE.Mesh(new THREE.SphereGeometry(station?.34:.105,10,10),new THREE.MeshStandardMaterial({color:station?0xa84428:0x638c8a,emissive:station?0xa84428:0x087a81,emissiveIntensity:.45}));mesh.position.set(x,.18,z);mesh.userData.info=simpleLabel(p);scene.add(mesh);pick.push(mesh)});
  }
  const axes=new THREE.AxesHelper(1.3);axes.position.set(-13,0,13);scene.add(axes);
  const render=()=>renderer.render(scene,camera);renderRef.current=render;controls.addEventListener('change',render);
  const resize=()=>{const w=box.clientWidth,h=box.clientHeight||380;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);render();};
  const observer=new ResizeObserver(resize);observer.observe(box);resize();
  const ray=new THREE.Raycaster(),mouse=new THREE.Vector2();let frame=0;
  const hover=(event)=>{
   if(frame)cancelAnimationFrame(frame);
   if(event.buttons){setFocus(null);return;}
   const cx=event.clientX,cy=event.clientY;
   frame=requestAnimationFrame(()=>{
    frame=0;const r=renderer.domElement.getBoundingClientRect();
    mouse.x=(cx-r.left)/r.width*2-1;mouse.y=-(cy-r.top)/r.height*2+1;
    ray.setFromCamera(mouse,camera);const hit=ray.intersectObjects(pick)[0];
    const info=hit?.object.userData.infos?.[hit.instanceId]??hit?.object.userData.info;
    if(!info){setFocus(null);return;}
    setFocus({info,left:Math.max(6,Math.min(cx-r.left+14,r.width-234)),top:Math.max(6,Math.min(cy-r.top+12,r.height-147))});
   });
  };
  const leave=()=>{if(frame)cancelAnimationFrame(frame);frame=0;setFocus(null)};
  const select=(event)=>{if(!selectRef.current)return;const r=renderer.domElement.getBoundingClientRect();mouse.x=(event.clientX-r.left)/r.width*2-1;mouse.y=-(event.clientY-r.top)/r.height*2+1;ray.setFromCamera(mouse,camera);const hit=ray.intersectObjects(pick)[0];const info=hit?.object.userData.infos?.[hit.instanceId]??hit?.object.userData.info;if(info)selectRef.current(info);};
  renderer.domElement.addEventListener('click',select);renderer.domElement.addEventListener('pointermove',hover);renderer.domElement.addEventListener('pointerleave',leave);
  render();
  return()=>{replayMarkerRef.current=null;renderRef.current=null;if(frame)cancelAnimationFrame(frame);observer.disconnect();renderer.domElement.removeEventListener('click',select);renderer.domElement.removeEventListener('pointermove',hover);renderer.domElement.removeEventListener('pointerleave',leave);controls.removeEventListener('change',render);controls.dispose();scene.traverse(o=>{o.geometry?.dispose();if(o.material)o.material.dispose()});renderer.dispose();box.removeChild(renderer.domElement)};
 },[demand,candidates,selected,route,mode,resetKey]);
 useEffect(()=>{const obj=replayMarkerRef.current;if(obj&&replayIndex!==null){const point=obj.curve[Math.min(obj.curve.length-1,Math.max(0,replayIndex))];obj.marker.position.set(point.x,.19,point.z);const next=obj.curve[Math.min(obj.curve.length-1,replayIndex+1)];if(next&&Math.hypot(next.x-point.x,next.z-point.z)>.0001)obj.marker.rotation.y=Math.atan2(next.x-point.x,next.z-point.z);renderRef.current?.();}},[replayIndex]);
 if(!points.length)return <div className="scene-empty">No spatial points available</div>;
 const pr=bounds(points),svg=p=>[250+pr(p)[0]*19,180+pr(p)[1]*14];
 return <div className="scene-wrap"><div className="scene-canvas" ref={mount}/>{fallback&&<svg viewBox="0 0 500 360" className="fallback-map" role="img" aria-label="Two dimensional fallback spatial chart">
 {mode==='route'?<><polyline fill="none" stroke="#315d61" strokeWidth="2" points={route.map(p=>svg(p).join(',')).join(' ')}/>{route.map((p,i)=>{const [x,y]=svg(p);return <circle key={i} cx={x} cy={y} r={i===replayIndex?6:p.type==='Station'?5:2} fill={i===replayIndex?'#a84428':'#638c8a'}><title>{simpleLabel(p).title}</title></circle>})}</>:<>
 {demand.map((p,i)=>{const [x,y]=svg(p),info=gridInfo(p,activeHubs,displayPeak);return <circle key={i} cx={x} cy={y} r={Math.max(1,Math.sqrt(p.orders)/4)} fill={'#'+thermal(p.orders/displayPeak).getHexString()} opacity=".8"><title>{info.title+' · '+info.rows.map(r=>r.join(': ')).join(' · ')}</title></circle>})}
 {candidates.map(p=>{const [x,y]=svg(p);return <circle key={p.candidate_id} cx={x} cy={y} r={selected.includes(p.candidate_id)?6:3} fill={selected.includes(p.candidate_id)?'#a84428':'#64748B'}><title>{`Candidate hub ${p.candidate_id+1}`}</title></circle>})}</>}
 </svg>}<div className="scene-status">{fallback?'2D fallback · WebGL unavailable':'3D spatial view · drag to orbit · scroll to zoom'}</div>{focus&&<div className="scene-focus" role="status" style={{left:focus.left,top:focus.top}}><strong>{focus.info.title}</strong>{focus.info.rows.map(([label,value])=><div key={label} className="tooltip-row"><span>{label}</span><b>{value}</b></div>)}</div>}</div>
}
