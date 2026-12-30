"""OR-Tools constrained fleet scenarios using real Amazon package dimensions and travel matrices.
Hypothetical split into two vehicles each half source volume; no actual multi-vehicle dispatch.
"""
import json,math,itertools
from pathlib import Path
import numpy as np
import ortools
from ortools.constraint_solver import pywrapcp,routing_enums_pb2
from src.benchmark_v2 import CACHE,ROOT,route_problem,nearest,evaluate
OUT=ROOT/'benchmarks/v4'
def solve(T,svc,early,late,vol,cap,dep):
 n=len(T);fleet=2;manager=pywrapcp.RoutingIndexManager(n,fleet,dep);routing=pywrapcp.RoutingModel(manager)
 travel=routing.RegisterTransitCallback(lambda i,j:int(round(T[manager.IndexToNode(i),manager.IndexToNode(j)])))
 routing.SetArcCostEvaluatorOfAllVehicles(travel)
 demand=routing.RegisterUnaryTransitCallback(lambda i:int(vol[manager.IndexToNode(i)]));routing.AddDimensionWithVehicleCapacity(demand,0,[cap]*fleet,True,'Volume')
 duration=routing.RegisterTransitCallback(lambda i,j:int(round(T[manager.IndexToNode(i),manager.IndexToNode(j)]+svc[manager.IndexToNode(i)])))
 finite=np.r_[early[np.isfinite(early)],late[np.isfinite(late)],0];horizon=int(max(86400*2,float(finite.max())+86400));routing.AddDimension(duration,horizon,horizon,True,'Time');dim=routing.GetDimensionOrDie('Time')
 for i in range(n):
  if i==dep:continue
  ix=manager.NodeToIndex(i)
  if np.isfinite(early[i]):dim.CumulVar(ix).SetMin(max(0,int(math.ceil(early[i]))))
  if np.isfinite(late[i]):dim.SetCumulVarSoftUpperBound(ix,max(0,int(late[i])),2)
 params=pywrapcp.DefaultRoutingSearchParameters();params.first_solution_strategy=routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION;params.local_search_metaheuristic=routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH;params.time_limit.FromSeconds(2)
 result=routing.SolveWithParameters(params)
 if not result:return None
 routes=[]
 for v in range(fleet):
  i=routing.Start(v);seq=[]
  while not routing.IsEnd(i):seq.append(manager.IndexToNode(i));i=result.Value(routing.NextVar(i))
  seq.append(dep);routes.append(seq)
 assert sorted(i for seq in routes for i in seq[1:-1])==sorted(i for i in range(n) if i!=dep)
 assert all(sum(vol[seq[1:-1]])<=cap for seq in routes)
 return routes

def main():
 r,p,m=[json.loads((CACHE/k).read_text()) for k in ('new_route_data.json','new_package_data.json','new_travel_times.json')];records=[];facilities=[]
 for i,key in enumerate(sorted(r)):
  ids,dep,T,svc,early,late=route_problem(r[key],p[key],m[key]);vol=[]
  for stop in ids:
   v=0
   for pkg in p[key].get(stop,{}).values():
    z=pkg['dimensions'];v+=math.ceil(z['depth_cm']*z['height_cm']*z['width_cm'])
   vol.append(v)
  vol=np.array(vol,dtype=int);cap=int(r[key]['executor_capacity_cm3']//2);row={'route':i+1,'stops':len(ids)-1,'total_package_volume_cm3':int(vol.sum()),'vehicle_capacity_cm3':cap,'vehicles_available':2}
  # Greedy capacity split baseline using only planned data; failure is explicitly recorded.
  seq=nearest(T,dep)[1:-1];bins=[[],[]];loads=[0,0]
  for x in seq:
   valid=[j for j in range(2) if loads[j]+vol[x]<=cap]
   if not valid:break
   j=valid[0];bins[j].append(x);loads[j]+=vol[x]
  base=[[dep]+b+[dep] for b in bins] if sum(map(len,bins))==len(seq) else None
  try:routes=solve(T,svc,early,late,vol,cap,dep) if vol.sum()<=2*cap and vol.max()<=cap else None
  except Exception as e:print('solver error',i+1,type(e).__name__);routes=None
  def summarize(seqs):
   if seqs is None:return None
   v=[evaluate(s,T,svc,early,late) for s in seqs];travel=sum(x[0] for x in v)/60;late_min=sum(x[1] for x in v)/60
   return {'driving_min':travel,'lateness_min':late_min,'late_stops':sum(x[2] for x in v),'objective_min':travel+2*late_min,'vehicles_used':sum(len(s)>2 for s in seqs),'volume_by_vehicle_cm3':[int(sum(vol[s[1:-1]])) for s in seqs],'served_stops':sum(len(s)-2 for s in seqs)}
  row.update(nearest_capacity_split=summarize(base),ortools=summarize(routes));records.append(row);print('route',i+1,'solved',bool(routes),flush=True)
  # Separate matrix-based facility experiment; candidate stop positions selected solely from random development half.
  # Benchmark uses real source matrix travel times, not sites or road distances in Yantai. Unit stop weights.
  rng=np.random.default_rng(42+i);stops=np.array([j for j in range(len(T)) if j!=dep]);stops=rng.permutation(stops);cut=len(stops)//2;train,test=stops[:cut],stops[cut:];cand=train[:min(12,len(train))]
  for k in range(1,min(4,len(cand))+1):
   choices=itertools.combinations(cand,k);chosen=min(choices,key=lambda c:T[np.ix_(c,train)].min(axis=0).mean());facilities.append({'route':i+1,'hubs':k,'test_stops':len(test),'mean_test_matrix_minutes':float(T[np.ix_(chosen,test)].min(axis=0).mean()/60)})
 result={'solver':f'OR-Tools {ortools.__version__}', 'scenarios':records,'solved':sum(x['ortools'] is not None for x in records),'total':len(records),'facility_time_matrix':[{'hubs':k,'weighted_mean_min':float(np.average([v['mean_test_matrix_minutes'] for v in facilities if v['hubs']==k],weights=[v['test_stops'] for v in facilities if v['hubs']==k]))} for k in range(1,5)],'note':'Two hypothetical vehicles each half original executor volume, identical departure, hard volume limits, soft upper time windows and conservative earliest windows; two-second OR-Tools search, feasible solution not globally optimal. Facility matrix scenario uses stop-to-stop historical matrix and random half split, not Yantai locations or actual depots. No observed operational savings.'}
 (OUT/'capacitated_routes.json').write_text(json.dumps(result,indent=2));print('solved',result['solved'],flush=True)
if __name__=='__main__':main()
