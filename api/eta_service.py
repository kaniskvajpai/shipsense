"""Versioned served ETA model; no network or data collection is needed for inference."""
import hashlib,json,logging,time,uuid,threading
from functools import lru_cache
from pathlib import Path
from typing import Optional,Literal
import joblib,numpy as np,pandas as pd,sklearn
from threadpoolctl import threadpool_limits
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field,ConfigDict,model_validator
from ml.eta_features import frame,feature_row,group_for
from api import operations_store
router=APIRouter(prefix='/api/v4',tags=['Version 4 ML service'])
ROOT=Path(__file__).resolve().parents[1];STORE=ROOT/'benchmarks/v4';log=logging.getLogger('uvicorn.error');lock=threading.Lock()
@lru_cache(maxsize=1)
def load():
 manifest=json.loads((STORE/'eta_manifest.json').read_text());required={'eta_bundle.joblib','eta_metrics.json'}
 if set(manifest)!=required:raise RuntimeError('ETA manifest mismatch')
 for name,expected in manifest.items():
  if hashlib.sha256((STORE/name).read_bytes()).hexdigest()!=expected:raise RuntimeError('ETA artifact integrity failure')
 b=joblib.load(STORE/'eta_bundle.joblib') # Trusted local artifact with explicit manifest; never accepts upload.
 if b['sklearn']!=sklearn.__version__:raise RuntimeError('Incompatible sklearn version; install requirements-web.txt')
 return b,json.loads((STORE/'eta_metrics.json').read_text())
@lru_cache(maxsize=1)
def load_specialist():
 manifest=json.loads((STORE/'planning_manifest.json').read_text())
 for n in ('eta_yantai.joblib','eta_yantai_metrics.json'):
  if hashlib.sha256((STORE/n).read_bytes()).hexdigest()!=manifest[n]:raise RuntimeError('Specialist artifact integrity failure')
 b=joblib.load(STORE/'eta_yantai.joblib')
 if b['sklearn']!=sklearn.__version__:raise RuntimeError('Incompatible specialist model version')
 return b,json.loads((STORE/'eta_yantai_metrics.json').read_text())
class ETAInput(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 city:Literal['Yantai','Chongqing','Jilin','Shanghai']='Yantai'
 model_scope:Literal['transfer','yantai_specialist']='transfer'
 lat:Optional[float]=Field(default=None,ge=-90,le=90)
 lng:Optional[float]=Field(default=None,ge=-180,le=180)
 planned_km:Optional[float]=Field(default=3,ge=0,le=500)
 accept_hour:float=Field(default=11,ge=0,lt=24)
 aoi_type:int=Field(default=1,ge=0,le=30)
 backlog:int=Field(default=15,ge=0,le=3000)
 accepted_hour:int=Field(default=10,ge=0,le=3000)
 completed_hour:int=Field(default=6,ge=0,le=3000)
 completed_day:int=Field(default=50,ge=0,le=10000)
 mean_completed_duration_day:Optional[float]=Field(default=160,ge=0,le=20000)
 @model_validator(mode='after')
 def matching_counts(self):
  if self.model_scope=='yantai_specialist' and (self.city!='Yantai' or self.lat is None or self.lng is None):raise ValueError('Yantai specialist requires Yantai destination latitude and longitude')
  if self.completed_hour>self.completed_day:raise ValueError('Completed last hour cannot exceed completed last day')
  if self.completed_day==0 and self.mean_completed_duration_day is not None:raise ValueError('Mean duration must be null if no previous delivery completed')
  if self.completed_day>0 and self.mean_completed_duration_day is None:raise ValueError('Enter average duration for previously completed deliveries')
  return self

def infer(b,v):
 p=feature_row(v);p.update({k:v[k] for k in ('lat','lng') if k in b['features']});alt=dict(p);alt['backlog']=min(3000,p['backlog']+5);x=frame(pd.DataFrame([p,alt]),b['levels'],b['features']);points=np.maximum(0,b['point'].predict(x));a=max(0,float(b['low'].predict(x.iloc[:1])[0]));z=max(0,float(b['high'].predict(x.iloc[:1])[0]));point=float(points[0]);q=b['group_q'].get(group_for(v['backlog']),b['global_q']);return point,max(0,min(a,z,point)-q),max(a,z,point)+q,float(points[1])
@router.get('/eta/model')
def metadata():
 try:b,m=load()
 except FileNotFoundError:raise HTTPException(503,'Model bundle unavailable; apply complete v4 patch')
 return {'specialist':json.loads((STORE/'eta_yantai_metrics.json').read_text()) if (STORE/'eta_yantai_metrics.json').exists() else None,'version':b['version'],'aoi_types':b['levels'],'features':b['features'],'evaluations':m['evaluations'],'validation':m['validation'],'training_rows':m['training_rows'],'rolling_development':m['rolling_development'],'note':m['note'],'ranges':m['train_ranges']}
@router.post('/eta/predict')
def predict(v:ETAInput):
 try:b,m=load()
 except FileNotFoundError:raise HTTPException(503,'Model bundle unavailable')
 start=time.perf_counter();d=v.model_dump();warnings=[]
 historical=m['evaluations'][v.city]
 if v.model_scope=='yantai_specialist':
  b,ms=load_specialist();historical=ms['evaluation']
  if not (35<=v.lat<=40 and 118<=v.lng<=124):raise HTTPException(422,'Destination coordinates outside Yantai regional bounds')
 if v.aoi_type not in b['levels']:raise HTTPException(422,'Unknown area type; use the model area types')
 if v.city not in ('Yantai','Chongqing'):warnings.append('External city: model not trained or calibrated here.')
 for k,bounds in b['ranges'].items():
  if k not in b['features']:continue
  val=d.get(k)
  if val is not None and (val<bounds['p01'] or val>bounds['p99']):warnings.append(f'{k} is outside the central 98% of training values')
 if v.planned_km is None:warnings.append('Distance missing; prediction is less informed.')
 with lock,threadpool_limits(limits=2):
  p,lo,hi,p2=infer(b,d)
 elapsed=(time.perf_counter()-start)*1000;rid=str(uuid.uuid4());recorded=True
 try:operations_store.record(rid,b['version'],elapsed,bool(warnings))
 except Exception:log.warning('Prediction telemetry storage unavailable');recorded=False
 return {'prediction_id':rid,'model_version':b['version'],'predicted_duration_min':round(p,2),'lower_min':round(lo,2),'upper_min':round(hi,2),'target_coverage_pct':90,'input_flags':warnings,'city':v.city,'historical_city_metrics':historical,'sensitivity':{'scenario':'5 additional previously accepted open tasks, all other supplied inputs held fixed','change_min':round(p2-p,2),'note':'Model sensitivity, not causal impact.'},'inference_ms':round(elapsed,2),'telemetry_recorded':recorded,'scope':'New inference for hypothetical acceptance-time inputs; not an actual or live shipment. No guaranteed arrival time.'}
@router.get('/eta/reliability')
def reliability():
 try:_,m=load()
 except FileNotFoundError:raise HTTPException(503,'Model bundle unavailable')
 return {'evaluations':m['evaluations'],'regions':m['regions'],'daily':m['daily'],'rolling_development':m['rolling_development'],'calibration':m['calibration'],'validation':m['validation']}
@router.get('/monitor')
def monitor():
 try:return operations_store.stats()
 except Exception:raise HTTPException(503,'Telemetry storage unavailable')
