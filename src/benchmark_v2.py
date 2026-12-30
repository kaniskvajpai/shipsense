"""ShipSense 2.0 historical benchmarks. No production claims.
Run: python -m src.benchmark_v2 --download (raw cache excluded from Git).
"""
from pathlib import Path
import argparse, hashlib, json, itertools, urllib.request
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.cluster import KMeans
from sklearn.metrics import mean_absolute_error
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'data/benchmark_cache'
OUT=ROOT/'benchmarks/v2'
LADE='https://huggingface.co/datasets/Cainiao-AI/LaDe-D/resolve/main/data/delivery_yt-00000-of-00001-cc85c1fcb1d10955.parquet'
AMAZON='https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/'
SOURCES={'lade_yt.parquet':LADE,'new_route_data.json':AMAZON+'model_apply_inputs/new_route_data.json',
'new_package_data.json':AMAZON+'model_apply_inputs/new_package_data.json',
'new_travel_times.json':AMAZON+'model_apply_inputs/new_travel_times.json',
'new_actual_sequences.json':AMAZON+'model_score_inputs/new_actual_sequences.json'}
EXPECTED_HASHES={'lade_yt.parquet': '2c5e5566ca8e4976e215822d8d5f3d5db157aba0dfe85a952b0cb357dee0ec5d', 'new_route_data.json': '5b6292cf03ed6abc1a8e37a61405c05e14751dc2820a0856f04fd14563f362a3', 'new_package_data.json': '27fc132c7f9de5498301844e27e0d57eba7898bd2f2a247c51742d5b87400c95', 'new_travel_times.json': '3a96c295d70f1eb372c89126e77e69f60d7bb1b9d38b2a913777d9341d560ab6', 'new_actual_sequences.json': '174625ccf3e0aed722f1129feee558ee5672372a3757d475072f7e04c300c2db'}
SEED=42

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get_sources(download=False):
 CACHE.mkdir(parents=True,exist_ok=True)
 info={}
 for name,url in SOURCES.items():
  p=CACHE/name
  if not p.exists():
   if not download:raise FileNotFoundError(f'{name} missing; rerun --download.')
   tmp=p.with_suffix(p.suffix+'.partial')
   urllib.request.urlretrieve(url,tmp);tmp.replace(p)
  info[name]={'url':url,'sha256':digest(p),'bytes':p.stat().st_size}
 for name,expected in EXPECTED_HASHES.items():
  if info[name]['sha256']!=expected:raise ValueError(f'Source digest mismatch: {name}')
 return info

def parse(s):return pd.to_datetime('2000-'+s.astype(str),format='%Y-%m-%d %H:%M:%S',errors='coerce')
def haversine(lat1,lng1,lat2,lng2):
 p1,p2,dl,dp=np.radians(lat1),np.radians(lat2),np.radians(lng2-lng1),np.radians(lat2-lat1)
 return 6371*2*np.arcsin(np.sqrt(np.clip(np.sin(dp/2)**2+np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2,0,1)))

def prepare(raw):
 d=raw.copy()
 d['accepted']=parse(d.accept_time);d['completed']=parse(d.delivery_time);gps=parse(d.accept_gps_time)
 d['duration']=(d.completed-d.accepted).dt.total_seconds()/60
 d['gps_valid']=((gps<=d.accepted)&d.accept_gps_lat.between(-90,90)&d.accept_gps_lng.between(-180,180))
 valid=d.accepted.notna()&d.completed.notna()&d.duration.ge(0)&d.lat.between(-90,90)&d.lng.between(-180,180)&~d.order_id.duplicated(keep=False)
 d=d.loc[valid].copy()
 d['planned_km']=haversine(d.accept_gps_lat.to_numpy(),d.accept_gps_lng.to_numpy(),d.lat.to_numpy(),d.lng.to_numpy())
 d.loc[~d.gps_valid,'planned_km']=np.nan
 d['hour']=d.accepted.dt.hour+d.accepted.dt.minute/60
 d['hour_sin']=np.sin(2*np.pi*d.hour/24);d['hour_cos']=np.cos(2*np.pi*d.hour/24)
 d['date']=d.accepted.dt.normalize();d['hour_bin']=d.accepted.dt.hour
 return d

def partition(d):
 days=sorted(d.date.unique()); cut1=pd.Timestamp(days[int(.6*len(days))]);cut2=pd.Timestamp(days[int(.8*len(days))])
 train=d[(d.accepted<cut1)&(d.completed<cut1)].copy()
 val=d[(d.accepted>=cut1)&(d.accepted<cut2)&(d.completed<cut2)].copy()
 test=d[d.accepted>=cut2].copy()
 assert train.completed.max()<cut1 and val.completed.max()<cut2
 assert set(train.order_id).isdisjoint(test.order_id)
 return train,val,test,cut1,cut2

FEATURES=['lat','lng','planned_km','hour_sin','hour_cos','region_id','aoi_type']
def features(d,maps):
 x=d[FEATURES].copy()
 for name,levels in maps.items(): x[name]=pd.Categorical(x[name],categories=levels)
 return x

def eta_benchmark(train,val,test):
 # Train-only group median baseline; no future delivery GPS or timestamps as features.
 med=float(train.duration.median())
 groups=train.groupby(['region_id','hour_bin']).duration.median()
 def baseline(d):
  idx=pd.MultiIndex.from_frame(d[['region_id','hour_bin']]);return groups.reindex(idx).fillna(med).to_numpy()
 maps={k:sorted(train[k].unique().tolist()) for k in ['region_id','aoi_type']}
 assert max(map(len,maps.values()))<=255
 model=HistGradientBoostingRegressor(loss='quantile',quantile=.5,categorical_features='from_dtype',max_iter=150,max_leaf_nodes=31,random_state=SEED)
 with threadpool_limits(limits=4):model.fit(features(train,maps),train.duration)
 pv=np.maximum(0,model.predict(features(val,maps)))
 pt=np.maximum(0,model.predict(features(test,maps)))
 res=np.abs(val.duration.to_numpy()-pv)
 # Finite-sample quantile for an empirical interval; no independence guarantee.
 q=float(np.partition(res,min(len(res)-1,int(np.ceil(.9*(len(res)+1)))-1))[min(len(res)-1,int(np.ceil(.9*(len(res)+1)))-1)])
 lo=np.maximum(0,pt-q);hi=pt+q
 target=test.duration.to_numpy();base=baseline(test)
 test_daily=pd.DataFrame({'date':test.date.dt.strftime('%m-%d'),'actual':target,'prediction':pt,'baseline':base,'abs_error':abs(target-pt),'baseline_error':abs(target-base),'covered':(target>=lo)&(target<=hi)})
 daily=test_daily.groupby('date').agg(orders=('actual','size'),actual_mean=('actual','mean'),prediction_mean=('prediction','mean'),mae=('abs_error','mean'),baseline_mae=('baseline_error','mean'),coverage=('covered','mean')).reset_index()
 daily.to_csv(OUT/'eta_daily.csv',index=False)
 # No order-level raw data or location released.
 segments=test.assign(error=abs(target-pt),baseline_error=abs(target-base),covered=(target>=lo)&(target<=hi)).groupby('region_id').agg(orders=('duration','size'),mae=('error','mean'),baseline_mae=('baseline_error','mean'),coverage=('covered','mean')).reset_index()
 segments.to_csv(OUT/'eta_regions.csv',index=False)
 return {'train_n':len(train),'calibration_n':len(val),'test_n':len(test),'baseline_mae_min':float(mean_absolute_error(target,base)),'model_mae_min':float(mean_absolute_error(target,pt)),'global_median_mae_min':float(mean_absolute_error(target,np.full(len(target),med))), 'interval_halfwidth_min':q,'coverage':float(np.mean((target>=lo)&(target<=hi))),'interval_width_min':float(np.mean(hi-lo)),
 'validation_mae_min':float(mean_absolute_error(val.duration,pv)),'feature_names':FEATURES}

def demand_benchmark(d,c1,c2):
 # Real observed acceptance-date counts, not unconstrained market demand.
 # A zero indicates no recorded orders in that date/region within this dataset.
 regions=sorted(d.loc[d.accepted<c1,'region_id'].unique().tolist())
 days=pd.date_range(d.date.min(),d.date.max(),freq='D')
 idx=pd.MultiIndex.from_product([regions,days],names=['region_id','date'])
 panel=d.groupby(['region_id','date']).size().reindex(idx,fill_value=0).rename('orders').reset_index()
 g=panel.groupby('region_id').orders
 panel['lag1']=g.shift(1);panel['lag7']=g.shift(7)
 panel['mean7']=g.transform(lambda x:x.shift(1).rolling(7).mean())
 panel['mean28']=g.transform(lambda x:x.shift(1).rolling(28).mean())
 panel=panel.dropna().copy()
 train=panel[panel.date<c1].copy();val=panel[(panel.date>=c1)&(panel.date<c2)].copy();test=panel[panel.date>=c2].copy()
 cols=['region_id','lag1','lag7','mean7','mean28']
 def x(v):
  a=v[cols].copy();a['region_id']=pd.Categorical(a.region_id,categories=regions);return a
 model=HistGradientBoostingRegressor(loss='absolute_error',categorical_features='from_dtype',max_iter=100,max_leaf_nodes=15,min_samples_leaf=15,random_state=SEED)
 with threadpool_limits(limits=4):model.fit(x(train),train.orders)
 def predictions(v):
  return {'last_week':v.lag7.to_numpy(),'trailing_mean7':v.mean7.to_numpy(),'gradient_boosting':np.maximum(0,model.predict(x(v)))}
 candidates=predictions(val);scores={k:float(mean_absolute_error(val.orders,v)) for k,v in candidates.items()}
 best=min(scores,key=scores.get);p=predictions(test)
 out=test[['region_id','date','orders']].copy();out['forecast']=p[best];out['baseline']=p['last_week'];out['error']=abs(out.orders-out.forecast);out['baseline_error']=abs(out.orders-out.baseline)
 out['date']=out.date.dt.strftime('%m-%d')
 out.to_csv(OUT/'demand_daily_regions.csv',index=False)
 daily=out.groupby('date',as_index=False).agg(orders=('orders','sum'),forecast=('forecast','sum'),baseline=('baseline','sum'))
 daily.to_csv(OUT/'demand_daily.csv',index=False)
 return {'selection':best,'validation_mae':scores,'test_mae':float(out.error.mean()),'baseline_mae':float(out.baseline_error.mean()),'test_region_days':len(out),'test_days':len(daily),'test_orders':int(out.orders.sum()),'note':'One-day-ahead rolling historical replay; observed prior days available, not recursive multi-day forecast.'}

def warehouse(train,test):
 # Demand-weighted candidate coordinates are hypothetical, not real depots.
 # Grid aggregates reduce resource use; use train-only candidates and objective.
 def zones(d):
  return d.assign(lat_bin=d.lat.round(2),lng_bin=d.lng.round(2)).groupby(['lat_bin','lng_bin']).size().rename('orders').reset_index()
 tr,te=zones(train),zones(test)
 with threadpool_limits(limits=4):km=KMeans(n_clusters=12,random_state=SEED,n_init=10).fit(tr[['lat_bin','lng_bin']],sample_weight=tr.orders)
 candidates=km.cluster_centers_
 def costs(z):return haversine(z.lat_bin.to_numpy()[:,None],z.lng_bin.to_numpy()[:,None],candidates[:,0][None,:],candidates[:,1][None,:])
 dt,ds=costs(tr),costs(te)
 rows=[]
 for n in range(1,5):
  opts=list(itertools.combinations(range(len(candidates)),n))
  best=min(opts,key=lambda ix:float(np.dot(dt[:,ix].min(axis=1),tr.orders)))
  tr_dist=dt[:,best].min(axis=1);te_dist=ds[:,best].min(axis=1)
  rows.append({'hub_count':n,'train_mean_km':float(np.average(tr_dist,weights=tr.orders)),'test_mean_km':float(np.average(te_dist,weights=te.orders)),'test_weighted_km':float(np.dot(te_dist,te.orders)),'test_orders':int(te.orders.sum()),'candidate_ids':','.join(map(str,best))})
 pd.DataFrame(rows).to_csv(OUT/'warehouse_scenarios.csv',index=False)
 pd.DataFrame({'candidate_id':range(len(candidates)),'lat':candidates[:,0],'lng':candidates[:,1]}).to_csv(OUT/'warehouse_candidates.csv',index=False)
 tr.to_csv(OUT/'warehouse_demand_grid.csv',index=False)
 return rows

def route_problem(route,packages,mat):
 ids=list(route['stops']);dep=[k for k in ids if route['stops'][k]['type']=='Station']
 if len(dep)!=1:raise ValueError('must have one station')
 depot=ids.index(dep[0]); n=len(ids)
 T=np.array([[mat[i][j] for j in ids] for i in ids],float)
 if T.shape!=(n,n) or np.any(~np.isfinite(T)) or np.any(T<0):raise ValueError('invalid travel matrix')
 departure=pd.Timestamp(route['date_YYYY_MM_DD']+' '+route['departure_time_utc'],tz='UTC')
 service=np.zeros(n);earliest=np.full(n,-np.inf);latest=np.full(n,np.inf)
 for i,k in enumerate(ids):
  for pkg in packages.get(k,{}).values():
   service[i]+=float(pkg['planned_service_time_seconds'])
   tw=pkg['time_window']
   for key,target,fn in [('start_time_utc',earliest,max),('end_time_utc',latest,min)]:
    if pd.notna(tw.get(key)):
     ts=pd.Timestamp(tw[key]);ts=ts.tz_localize('UTC') if ts.tzinfo is None else ts.tz_convert('UTC')
     target[i]=fn(target[i],(ts-departure).total_seconds())
 # windows are conservative intersections for serving packages at same stop.
 return ids,depot,T,service,earliest,latest

def evaluate(order,T,service,earliest,latest):
 o=np.asarray(order,int); leg=T[o[:-1],o[1:]]
 # route starts/ends depot. Arrival plus required waiting; service given at each internal stop.
 base=np.cumsum(leg+service[o[:-1]])
 wait=np.maximum.accumulate(np.maximum(0,earliest[o[1:]]-base))
 start=base+wait
 late=np.maximum(0,start-latest[o[1:]])
 return float(leg.sum()),float(late.sum()),int(np.count_nonzero(late)),float(start[-1])

def nearest(T,depot):
 remaining=set(range(len(T)))-{depot};seq=[depot]
 while remaining:
  node=min(remaining,key=lambda j:(T[seq[-1],j],j));seq.append(node);remaining.remove(node)
 return seq+[depot]

def improve(seq,T,service,earliest,latest,seed=SEED,iterations=10000):
 # Deterministic local search using reversal/relocation, scoring only input data.
 rng=np.random.default_rng(seed);best=list(seq)
 def score(s):
  travel,late,_,_=evaluate(s,T,service,earliest,latest)
  return travel+2*late
 best_score=score(best)
 for _ in range(iterations):
  i,j=sorted(rng.integers(1,len(best)-1,2))
  if i==j:continue
  if rng.random()<.5:trial=best[:i]+best[i:j+1][::-1]+best[j+1:]
  else:
   trial=best.copy();node=trial.pop(i);trial.insert(j,node)
  s=score(trial)
  if s<best_score-1e-8:best,best_score=trial,s
 return best

def routing():
 docs={k:json.loads((CACHE/k).read_text()) for k in SOURCES if k.endswith('.json')}
 r,p,m,a=[docs[k] for k in ('new_route_data.json','new_package_data.json','new_travel_times.json','new_actual_sequences.json')]
 assert set(r)==set(p)==set(m)==set(a)
 results=[]; example=[]
 for index,key in enumerate(sorted(r)):
  ids,dep,T,svc,early,late=route_problem(r[key],p[key],m[key])
  actual=sorted(a[key]['actual'],key=a[key]['actual'].get)
  assert len(actual)==len(ids) and set(actual)==set(ids) and actual[0]==ids[dep]
  base=nearest(T,dep);opt=improve(base,T,svc,early,late,seed=SEED+index)
  hist=[ids.index(x) for x in actual]+[dep]
  assert sorted(opt[:-1])==list(range(len(ids))) and opt[0]==opt[-1]==dep
  for method,seq in [('Historical driver sequence',hist),('Nearest neighbor',base),('Local search (soft windows)',opt)]:
   travel,tardy,count,duration=evaluate(seq,T,svc,early,late)
   results.append({'route':index+1,'station':r[key]['station_code'],'stops':len(ids)-1,'method':method,'matrix_travel_min':travel/60,'soft_window_late_min':tardy/60,'late_stops':count,'replay_duration_min':duration/60})
   for position,i in enumerate(seq):
    s=r[key]['stops'][ids[i]]
    example.append({'route':index+1,'method':method,'sequence':position,'lat':s['lat'],'lng':s['lng'],'type':s['type']})
 pd.DataFrame(results).to_csv(OUT/'route_benchmark.csv',index=False)
 pd.DataFrame(example).to_csv(OUT/'route_example.csv',index=False)
 return len(r)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--download',action='store_true');args=ap.parse_args()
 OUT.mkdir(parents=True,exist_ok=True)
 sources=get_sources(args.download)
 raw=pd.read_parquet(CACHE/'lade_yt.parquet');d=prepare(raw);tr,va,te,c1,c2=partition(d)
 print('Raw',len(raw),'valid',len(d),'train/cal/test',len(tr),len(va),len(te),flush=True)
 metrics=eta_benchmark(tr,va,te); print('ETA',metrics,flush=True)
 dem=demand_benchmark(d,c1,c2); print('Demand',dem,flush=True)
 hubs=warehouse(tr,te); print('Warehouse',hubs,flush=True)
 routes=routing();print('Route pilot',routes,flush=True)
 import sklearn,pyarrow,threadpoolctl
 meta={'benchmark_version':'2.0.0','software_versions':{'numpy':np.__version__,'pandas':pd.__version__,'scikit-learn':sklearn.__version__,'pyarrow':pyarrow.__version__,'threadpoolctl':threadpoolctl.__version__},'source_files':sources,'raw_orders':len(raw),'valid_orders':len(d),'excluded_at_split_for_completion':len(d)-len(tr)-len(va)-len(te),'date_note':'Month-day order only; source does not establish a calendar year. No weekday inferred.','split':{'train_before':c1.strftime('%m-%d'),'test_from':c2.strftime('%m-%d'),'train_end':tr.date.max().strftime('%m-%d'),'test_end':te.date.max().strftime('%m-%d')},'eta':metrics,'demand':dem,'route_pilot_n':routes,'seed':SEED,'warehouse_note':'Hypothetical uncapacitated p-median among 12 train-only cluster candidates; straight-line distances, no lease costs or road networks.'}
 (OUT/'metrics.json').write_text(json.dumps(meta,indent=2,allow_nan=False))
if __name__=='__main__':main()
