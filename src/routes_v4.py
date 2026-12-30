"""Expanded route benchmark on 120 deterministically selected official training-area routes.
Stream top-level JSON, retain only the selected instances; never publish raw route/package/matrix files.
A separate benchmark from the original 13-route demonstration, not an official challenge score.
"""
import argparse,hashlib,io,json,urllib.request,time,collections
from pathlib import Path
import numpy as np,pandas as pd
from src.benchmark_v2 import CACHE,ROOT,route_problem,nearest,improve,evaluate
BASE='https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/model_build_inputs/'
OUT=ROOT/'benchmarks/v4'
# Streaming decoder for top-level mapping; bounded by one route object plus one chunk.
def stream_mapping(stream):
 dec=json.JSONDecoder();buf='';pos=0
 def refill():
  nonlocal buf,pos
  chunk=stream.read(131072)
  if not chunk:return False
  buf=buf[pos:]+chunk;pos=0;return True
 def ws():
  nonlocal pos
  while True:
   while pos<len(buf) and buf[pos].isspace():pos+=1
   if pos<len(buf):return
   if not refill():raise EOFError('unexpected end of mapping')
 def token():
  nonlocal pos
  ws()
  while True:
   try:v,end=dec.raw_decode(buf,pos);pos=end;return v
   except json.JSONDecodeError:
    if not refill():raise
 ws();assert buf[pos]=='{';pos+=1
 while True:
  ws()
  if buf[pos]=='}':return
  key=token();ws();assert buf[pos]==':';pos+=1;value=token();yield key,value;ws()
  if buf[pos]=='}':return
  assert buf[pos]==',';pos+=1

def acquire(name,keys=None,count=120):
 p=CACHE/('v4_'+str(count)+'_'+name)
 if p.exists():
  cached=json.loads(p.read_text());assert (set(cached)==keys if keys is not None else len(cached)==count);return cached
 source=BASE+name;print('streaming',name,flush=True);result={}
 with urllib.request.urlopen(source,timeout=60) as response,io.TextIOWrapper(response,encoding='utf-8') as stream:
  for i,(k,v) in enumerate(stream_mapping(stream)):
   if keys is None or k in keys:result[k]=v
   if len(result)==(count if keys is None else len(keys)):break
   if i%500==0:print(name,'scanned',i,'selected',len(result),flush=True)
 assert len(result)==(count if keys is None else len(keys)),name
 temp=p.with_suffix('.partial');temp.write_text(json.dumps(result,separators=(',',':')));temp.replace(p);return result

def run(n):
 OUT.mkdir(parents=True,exist_ok=True)
 # Deterministic first N instances in matrix file order; explicitly not random or population estimate.
 m=acquire('travel_times.json',count=n);keys=set(m);r=acquire('route_data.json',keys,n);p=acquire('package_data.json',keys,n);a=acquire('actual_sequences.json',keys,n)
 rows=[];skipped=[];stations=collections.Counter();lengths=[]
 for index,key in enumerate(sorted(keys)):
  try:
   ids,dep,T,svc,early,late=route_problem(r[key],p[key],m[key]);actual=sorted(a[key]['actual'],key=a[key]['actual'].get);assert len(actual)==len(ids) and set(actual)==set(ids) and actual[0]==ids[dep]
   hist=[ids.index(x) for x in actual]+[dep];near=nearest(T,dep);opt=improve(near,T,svc,early,late,seed=42+index,iterations=3500)
   # Local search on a second deterministic candidate; only planned inputs used, never driver sequence.
   # Build a greedy time-window sequence, account for arrival/service/wait and select earliest feasible priority.
   remain=set(range(len(T)))-{dep};greedy=[dep];clock=0.
   while remain:
    i=greedy[-1]
    def keyfn(j):
     start=max(clock+svc[i]+T[i,j],early[j]);late_min=max(0.,start-late[j]);return (T[i,j]+2*late_min+max(0.,early[j]-(clock+svc[i]+T[i,j]))*.1,late[j],j)
    j=min(remain,key=keyfn);clock=max(clock+svc[i]+T[i,j],early[j]);greedy.append(j);remain.remove(j)
   greedy.append(dep);opt2=improve(greedy,T,svc,early,late,seed=120+index,iterations=3500)
   best=min([opt,opt2],key=lambda q:evaluate(q,T,svc,early,late)[0]+2*evaluate(q,T,svc,early,late)[1]);assert sorted(best[:-1])==list(range(len(ids)))
   station=r[key]['station_code'];stations[station]+=1;lengths.append(len(ids)-1)
   for name,seq in [('driver',hist),('nearest',near),('local_search',opt),('two_start_search',best)]:
    start,end,late_stops,duration=evaluate(seq,T,svc,early,late);rows.append({'route':index+1,'station':station,'stops':len(ids)-1,'method':name,'driving_min':start/60,'lateness_min':end/60,'late_stops':late_stops,'objective_min':start/60+2*end/60,'replay_duration_min':duration/60})
  except (ValueError,KeyError,AssertionError) as e:skipped.append({'index':index+1,'reason':type(e).__name__})
  if index%20==0:print('evaluated',index+1,flush=True)
 t=pd.DataFrame(rows);t.to_csv(OUT/'routes_expanded.csv',index=False);agg=t.groupby('method').agg(routes=('route','nunique'),stops=('stops','sum'),driving_min=('driving_min','sum'),lateness_min=('lateness_min','sum'),late_stops=('late_stops','sum'),objective_min=('objective_min','sum')).reset_index();wide=t.pivot(index='route',columns='method',values='objective_min');metrics={'selected_routes':n,'evaluated_routes':int(t.route.nunique()),'stations':dict(stations),'skipped':skipped,'summary':agg.to_dict('records'),'two_start_beats_driver_objective':int((wide.two_start_search<wide.driver).sum()),'two_start_beats_nearest_objective':int((wide.two_start_search<wide.nearest).sum()),'sources':{f:{'url':BASE+f,'selected_subset_sha256':hashlib.sha256((CACHE/('v4_'+str(n)+'_'+f)).read_bytes()).hexdigest()} for f in ('route_data.json','package_data.json','travel_times.json','actual_sequences.json')},'note':'Deterministic first N official matrix instances; baseline driver sequence scored only after optimization. Objective travel + 2×soft-window lateness; not hard vehicle capacities, actual travel, global optimality or measured savings. Separate from 13-route geometry demo.'};(OUT/'routes_expanded_metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--count',type=int,default=120);run(p.parse_args().count)
