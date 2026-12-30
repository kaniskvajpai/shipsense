"""Reproducible multi-city ETA training, evaluation and frozen versioned inference bundle.
Train Yantai + Chongqing; Shanghai is never fitted, selected or calibrated on.
Jilin is a prior inspected stress dataset; source-city holdout is a retrospective comparison.
"""
import argparse,hashlib,json,math,sys,urllib.request,time
from pathlib import Path
import joblib,numpy as np,pandas as pd,sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits
from src.benchmark_v2 import prepare,CACHE,ROOT,EXPECTED_HASHES,LADE
from ml.eta_features import FEATURES,BASIC,add_workload,frame,group_for,GROUPS
OUT=ROOT/'benchmarks/v4'
BASE='https://huggingface.co/datasets/Cainiao-AI/LaDe-D/resolve/main/data/'
SOURCES={'Yantai':('lade_yt.parquet',LADE,EXPECTED_HASHES['lade_yt.parquet']), 'Chongqing':('lade_cq.parquet',BASE+'delivery_cq-00000-of-00001-465887add76aeabc.parquet','ea503be5d475aa9a3ceb27f09ce6f910f48a02e78122428fbb4f9c724820323b'), 'Shanghai':('lade_sh.parquet',BASE+'delivery_sh-00000-of-00001-ad9a4b1d79823540.parquet','a0561b186b924ffb6ac2612acbd8fd94ab75a752b3bd70276e5fa7b335a778f7'), 'Jilin':('lade_jl.parquet',BASE+'delivery_jl-00000-of-00001-a4fbefe3c368583c.parquet','ed0296b83d84f739bb91ab3d3cf1a430cf71e3793e25ddf50f88aa3ef34b51fc')}
CUT1=pd.Timestamp('2000-08-19'); CUT2=pd.Timestamp('2000-09-06'); CUT3=pd.Timestamp('2000-09-25')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(city,download):
 name,url,hash_=SOURCES[city];p=CACHE/name
 if not p.exists():
  if not download:raise FileNotFoundError(name)
  CACHE.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.partial');urllib.request.urlretrieve(url,tmp);assert sha(tmp)==hash_;tmp.replace(p)
 if sha(p)!=hash_:raise ValueError(f'Source hash mismatch {city}')
 raw=pd.read_parquet(p);d=prepare(raw);assert set(d.city)=={city};d=add_workload(d)
 # Minimize RAM and avoid storing user-level rows in outputs.
 cols=['city','region_id','accepted','completed','date','duration','hour',*FEATURES]
 print(city,'raw',len(raw),'valid',len(d),flush=True);return d[cols].copy(),{'url':url,'sha256':hash_,'raw':len(raw),'valid':len(d)}
def split(d):
 a=d.accepted;c=d.completed
 return (d[(a<CUT1)&(c<CUT1)],d[(a>=CUT1)&(a<CUT2)&(c<CUT2)],d[(a>=CUT2)&(a<CUT3)&(c<CUT3)],d[a>=CUT3])
def sample(d,n):return d.sample(n=min(n,len(d)),random_state=42)
def model_fit(d,levels,features=FEATURES,leaves=31,q=.5):
 model=HistGradientBoostingRegressor(loss='quantile',quantile=q,categorical_features='from_dtype',max_iter=120,max_leaf_nodes=leaves,min_samples_leaf=40,learning_rate=.1,early_stopping=False,random_state=42)
 with threadpool_limits(limits=4):model.fit(frame(d,levels,features),d.duration)
 return model
def predict(model,d,levels,features=FEATURES):
 with threadpool_limits(limits=4):return np.maximum(0,model.predict(frame(d,levels,features)))
def quantile(a,p=.9):return float(np.partition(a,min(len(a)-1,math.ceil(p*(len(a)+1))-1))[min(len(a)-1,math.ceil(p*(len(a)+1))-1)])
def scores(y,p,lo=None,hi=None):
 er=abs(y-p);result={'orders':len(y),'mae_min':float(er.mean()),'median_abs_error_min':float(np.median(er)),'p90_abs_error_min':float(np.quantile(er,.9)),'rmse_min':float(np.sqrt(np.mean((y-p)**2))),'bias_min':float(np.mean(p-y)),'within_30_min_pct':float(np.mean(er<=30)*100)}
 if lo is not None:result.update(coverage_pct=float(np.mean((y>=lo)&(y<=hi))*100),mean_interval_width_min=float(np.mean(hi-lo)))
 return result
def base_predict(d,med):return np.full(len(d),med)
def bounds(bundle,d):
 f=bundle['features'];levels=bundle['levels'];p=predict(bundle['point'],d,levels,f);a=predict(bundle['low'],d,levels,f);b=predict(bundle['high'],d,levels,f);lo=np.minimum(np.minimum(a,b),p);hi=np.maximum(np.maximum(a,b),p);gr=[group_for(n) for n in d.backlog];q=np.array([bundle['group_q'].get(k,bundle['global_q']) for k in gr]);return p,np.maximum(0,lo-q),hi+q
def run(download=False):
 OUT.mkdir(parents=True,exist_ok=True);sources={};splits=[]
 for city in ('Yantai','Chongqing'):
  d,s=read(city,download);sources[city]=s;splits.append(split(d));del d
 train,tune,cal,test=[pd.concat([x[i] for x in splits],ignore_index=True) for i in range(4)];del splits
 counts={k:{str(c):int(n) for c,n in x.city.value_counts().items()} for k,x in zip(['train','tune','calibration','test'],[train,tune,cal,test])}
 # Stratified train sample prevents the larger city dominating CPU and retains all Yantai training rows.
 tr=pd.concat([sample(x,300000) for _,x in train.groupby('city')],ignore_index=True)
 levels=sorted(int(i) for i in train.aoi_type.unique());med=float(tr.duration.median());validation={'global_median':scores(tune.duration.to_numpy(),base_predict(tune,med))};models={}
 for name,f,leaves in [('distance_hour_type',BASIC,31),('workload_31',FEATURES,31),('workload_63',FEATURES,63)]:
  print('training',name,len(tr),flush=True);m=model_fit(tr,levels,f,leaves);models[name]=(m,f,leaves);validation[name]=scores(tune.duration.to_numpy(),predict(m,tune,levels,f));print(name,validation[name]['mae_min'],flush=True)
 # Prefer strongest validation result; if baseline wins, still provide point model with explicit comparison.
 best=min(models,key=lambda k:validation[k]['mae_min']);point,f,leaves=models[best];print('selected',best,flush=True)
 # Independent earlier rolling validation folds for chosen specification, not final test.
 rolling=[]
 for cutoff,nextcut in [(pd.Timestamp('2000-07-01'),pd.Timestamp('2000-07-19')),(pd.Timestamp('2000-07-19'),pd.Timestamp('2000-08-06'))]:
  a=train[(train.accepted<cutoff)&(train.completed<cutoff)];b=train[(train.accepted>=cutoff)&(train.accepted<nextcut)&(train.completed<nextcut)]
  if len(a)>100 and len(b)>100:
   sm=pd.concat([sample(x,120000) for _,x in a.groupby('city')]);mod=model_fit(sm,levels,f,leaves);rolling.append({'from':str(cutoff.date())[5:],'until':str(nextcut.date())[5:],**scores(b.duration.to_numpy(),predict(mod,b,levels,f))});print('rolling',rolling[-1],flush=True)
 low=model_fit(tr,levels,f,leaves,.05);high=model_fit(tr,levels,f,leaves,.95)
 p=predict(point,cal,levels,f);a=predict(low,cal,levels,f);b=predict(high,cal,levels,f);lo=np.minimum(np.minimum(a,b),p);hi=np.maximum(np.maximum(a,b),p);y=cal.duration.to_numpy();r=np.maximum(0,np.maximum(lo-y,y-hi));g=np.array([group_for(n) for n in cal.backlog]);global_q=quantile(r);group_q={k:quantile(r[g==k]) for k in GROUPS if (g==k).sum()>=500}
 ranges={k:{'p01':float(tr[k].quantile(.01)),'p99':float(tr[k].quantile(.99))} for k in FEATURES if k not in ('aoi_type','hour_sin','hour_cos') and tr[k].notna().any()}
 bundle={'point':point,'low':low,'high':high,'levels':levels,'features':f,'global_q':global_q,'group_q':group_q,'version':'eta-v4.0','sklearn':sklearn.__version__,'ranges':ranges}
 # Preserve test integrity by freezing all model and calibration choices before external evaluation.
 path=OUT/'eta_bundle.joblib';joblib.dump(bundle,path,compress=3)
 metrics={'version':bundle['version'],'selected':best,'training_rows':len(tr),'source_counts':counts,'features':f,'validation':validation,'rolling_development':rolling,'calibration':{'orders':len(cal),'global_adjustment_min':global_q,'group_adjustments_min':group_q},'evaluations':{},'regions':[],'daily':[],'sources':sources,'train_ranges':ranges,'software':{'sklearn':sklearn.__version__,'numpy':np.__version__,'pandas':pd.__version__,'joblib':joblib.__version__},'note':'Accept-to-complete minutes. Known earlier events only, no same-timestamp ordering. Yantai/Chongqing later replay; Jilin previously inspected; Shanghai independent city not used in training, selection or calibration; external interval coverage is not guaranteed. No production data. Training sampled at up to 300k per city.'}
 def evaluate(city,d,split_label):
  y=d.duration.to_numpy();p,lo,hi=bounds(bundle,d);m=scores(y,p,lo,hi);m.update(baseline_mae_min=float(abs(y-med).mean()),split=split_label);metrics['evaluations'][city]=m;print('EVAL',city,m,flush=True)
  # Aggregation by date/region; no order rows or identifiers published.
  a=pd.DataFrame({'date':d.date.dt.strftime('%m-%d').to_numpy(),'region':d.region_id.to_numpy(),'err':abs(y-p),'covered':(y>=lo)&(y<=hi),'width':hi-lo})
  for group,label,target in [('region','region_id','regions'),('date','date','daily')]:
   z=a.groupby(group).agg(orders=('err','size'),mae_min=('err','mean'),coverage_pct=('covered','mean'),mean_interval_width_min=('width','mean')).reset_index();z['coverage_pct']*=100;z=z.rename(columns={group:label});z['city']=city;metrics[target].extend(z.to_dict('records'))
 for city,d in test.groupby('city'):evaluate(city,d,'later_time_holdout (retrospective for Yantai)')
 del train,tune,cal,tr,test,models
 for city in ('Jilin','Shanghai'):
  d,s=read(city,download);sources[city]=s;evaluate(city,d,'external_city (Jilin previously inspected)' if city=='Jilin' else 'untouched_external_city');del d
 (OUT/'eta_metrics.json').write_text(json.dumps(metrics,indent=2,allow_nan=False))
 manifest={n:sha(OUT/n) for n in ['eta_bundle.joblib','eta_metrics.json']};(OUT/'eta_manifest.json').write_text(json.dumps(manifest,indent=2));print('FROZEN',manifest,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');run(p.parse_args().download)
