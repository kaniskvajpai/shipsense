"""Constrained planning with explicit assumptions, not dispatch of any real fleet."""
import itertools,json,math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field,ConfigDict
router=APIRouter(prefix='/api/v4',tags=['Constrained planning'])
ROOT=Path(__file__).resolve().parents[1];STORE=ROOT/'benchmarks/v4'
class Allocation(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 date:str=Field(pattern=r'^\d{2}-\d{2}$')
 riders:int=Field(default=24,ge=1,le=500)
 capacity:int=Field(default=50,ge=10,le=150)
 buffer_pct:float=Field(default=10,ge=0,le=50)
def allocate(records,riders,capacity,buffer_pct):
 # Exact marginal-gain allocation for separable capped service with integer riders and equal capacity/cost.
 demand=[max(0.,x['forecast']*(1+buffer_pct/100)) for x in records];alloc=[0]*len(records)
 for _ in range(riders):
  gains=[max(0,min(capacity,demand[i]-capacity*n)) for i,n in enumerate(alloc)];i=max(range(len(gains)),key=lambda j:(gains[j],-j))
  if gains[i]<=0:break
  alloc[i]+=1
 uniform=[riders//len(records)+int(i<riders%len(records)) for i in range(len(records))]
 result=[]
 for i,r in enumerate(records):
  result.append({'region_id':r['region_id'],'forecast':r['forecast'],'recorded':r['orders'],'buffered_forecast':round(demand[i],2),'allocated_riders':alloc[i],'uniform_riders':uniform[i],'forecast_uncovered':round(max(0,demand[i]-alloc[i]*capacity),2),'replay_uncovered':max(0,r['orders']-alloc[i]*capacity),'uniform_replay_uncovered':max(0,r['orders']-uniform[i]*capacity)})
 return {'regions':result,'allocated':sum(alloc),'unallocated':riders-sum(alloc),'forecast_uncovered':round(sum(x['forecast_uncovered'] for x in result),2),'replay_uncovered':sum(x['replay_uncovered'] for x in result),'uniform_replay_uncovered':sum(x['uniform_replay_uncovered'] for x in result),'note':'Same rider cap, equal throughput per rider, integer allocations; decision uses forecast only. Recorded order counts used afterwards for illustrative replay, not real fleet outcomes.'}
@router.post('/allocation')
def allocation(v:Allocation):
 from api.main import rows
 records=[r for r in rows('demand_daily_regions.csv') if r['date']==v.date]
 if not records:raise HTTPException(404,'Unknown replay date')
 return {**allocate(records,v.riders,v.capacity,v.buffer_pct),'assumptions':v.model_dump()}
class Network(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 hubs:int=Field(default=2,ge=1,le=4)
 capacity_per_hub:int=Field(default=65000,ge=1,le=250000)
 road_multiplier:float=Field(default=1.3,ge=1,le=3)
 demand_multiplier:float=Field(default=1,ge=.5,le=2)
@router.post('/network/capacity')
def network(v:Network):
 from api.main import rows
 def haversine(lat1,lng1,lat2,lng2):
  p1,p2,dl,dp=np.radians(lat1),np.radians(lat2),np.radians(lng2-lng1),np.radians(lat2-lat1)
  return 6371*2*np.arcsin(np.sqrt(np.clip(np.sin(dp/2)**2+np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2,0,1)))
 sc=next(x for x in rows('warehouse_scenarios.csv') if x['hub_count']==v.hubs);ids=list(map(int,sc['candidate_ids'].split(',')));c=[x for x in rows('warehouse_candidates.csv') if x['candidate_id'] in ids];d=rows('warehouse_demand_grid.csv');n=len(d);k=len(c)
 dist=haversine(np.array([x['lat_bin'] for x in d])[:,None],np.array([x['lng_bin'] for x in d])[:,None],np.array([x['lat'] for x in c])[None,:],np.array([x['lng'] for x in c])[None,:])*v.road_multiplier
 demand=np.rint(np.array([x['orders'] for x in d])*v.demand_multiplier).astype(int);# LP transportation, total unimodularity for integer supply/capacity, penalty ensures served orders first.
 cost=np.r_[dist.ravel(),np.full(n,dist.max()+1)];eq=lil_matrix((n,n*k+n));ub=lil_matrix((k,n*k+n))
 for i in range(n):
  eq[i,i*k:(i+1)*k]=1;eq[i,n*k+i]=1
 for j in range(k):ub[j,j:n*k:k]=1
 res=linprog(cost,A_ub=ub.tocsr(),b_ub=np.full(k,v.capacity_per_hub),A_eq=eq.tocsr(),b_eq=demand,bounds=(0,None),method='highs',options={'time_limit':5})
 if not res.success:raise HTTPException(503,'Capacity solver did not finish')
 x=res.x[:n*k].reshape(n,k);unserved=int(round(res.x[n*k:].sum()));served=int(demand.sum())-unserved;mean=float((x*dist).sum()/served) if served else None
 return {'assumptions':v.model_dump(),'training_grid_orders':int(demand.sum()),'served':served,'unserved':unserved,'mean_distance_proxy_km':mean,'sites':[{'candidate_id':s['candidate_id'],'assigned':int(round(x[:,j].sum())),'capacity':v.capacity_per_hub} for j,s in enumerate(c)],'note':'Capacity-constrained assignment to fixed hypothetical training candidates. Aggregate training-period orders (not per day). Distance multiplier is an assumption, not measured roads; no real feasibility or cost claim.'}
@router.get('/routes/expanded')
def expanded():
 p=STORE/'routes_expanded_metrics.json'
 if not p.exists():return {'available':False}
 return {'available':True,**json.loads(p.read_text())}
@router.get('/routes/capacitated')
def capacitated():
 p=STORE/'capacitated_routes.json'
 if not p.exists():return {'available':False}
 return {'available':True,**json.loads(p.read_text())}

# Multi-city one-day forecast and replay. No forecast on unseen input years without explicit scenario counts.
from typing import Annotated
from functools import lru_cache
import csv
from ml.demand_features import forecast
@lru_cache(maxsize=1)
def demand_metrics():return json.loads((STORE/'demand_metrics.json').read_text())
@lru_cache(maxsize=1)
def demand_records():
 with (STORE/'demand_replay.csv').open() as f:
  return [{**x,'region_id':int(x['region_id']),'orders':int(x['orders']),'forecast':float(x['forecast']),'upper':float(x['upper']),'baseline':float(x['baseline'])} for x in csv.DictReader(f)]
@router.get('/demand/model')
def demand_model():
 m=demand_metrics();return {**m,'dates':{city:sorted({x['date'] for x in demand_records() if x['city']==city}) for city in m['evaluations']}}
class DemandInput(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 city:str=Field(max_length=30)
 prior_counts:list[Annotated[int,Field(ge=0,le=1000000)]]=Field(min_length=14,max_length=14)
@router.post('/demand/predict')
def demand_predict(v:DemandInput):
 m=demand_metrics()
 if v.city not in m['evaluations']:raise HTTPException(422,'Unknown evaluation city')
 pred=forecast(v.prior_counts,m['selected']);return {'forecast_orders':round(pred,2),'upper_orders':round(pred+m['calibration_residual_buffer_orders'],2),'method':m['selected'],'city':v.city,'evaluation':m['evaluations'][v.city],'note':m['note']}
class MultiAllocation(Allocation):
 city:str=Field(max_length=30)
@router.post('/demand/allocation')
def multi_allocation(v:MultiAllocation):
 records=[r for r in demand_records() if r['date']==v.date and r['city']==v.city]
 if not records:raise HTTPException(404,'Unknown city/replay day')
 return {**allocate(records,v.riders,v.capacity,v.buffer_pct),'assumptions':v.model_dump()}
class StressCost(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 fixed_hub_cost:float=Field(default=5000,ge=0,le=1e9)
 proxy_cost_per_km:float=Field(default=1,ge=0,le=1e5)
 fee_per_order:float=Field(default=8,ge=0,le=1e5)
 demand_deviation_pct:float=Field(default=20,ge=0,le=50)
 distance_cost_deviation_pct:float=Field(default=25,ge=0,le=100)
@router.post('/cost/stress')
def cost_stress(s:StressCost):
 from api.main import rows
 grid=[];regret={n:[] for n in range(1,5)}
 for demand in (1-s.demand_deviation_pct/100,1.,1+s.demand_deviation_pct/100):
  for cost in (1-s.distance_cost_deviation_pct/100,1.,1+s.distance_cost_deviation_pct/100):
   vals=[]
   for r in rows('warehouse_scenarios.csv'):
    n=r['hub_count'];volume=r['test_orders']*demand;expense=s.fixed_hub_cost*n+s.proxy_cost_per_km*cost*r['test_weighted_km']*demand
    vals.append({'hub_count':n,'cost_cu':expense,'break_even_fee':expense/volume,'contribution_proxy':volume*s.fee_per_order-expense})
   best=min(vals,key=lambda x:(x['cost_cu'],x['hub_count']))
   for x in vals:regret[x['hub_count']].append(x['cost_cu']-best['cost_cu'])
   grid.append({'demand_multiplier':demand,'distance_cost_multiplier':cost,**best})
 robust=min(regret,key=lambda n:(max(regret[n]),n))
 return {'assumptions':s.model_dump(),'scenarios':grid,'minimax_regret_hubs':robust,'worst_regret_cu':max(regret[robust]),'note':'Nine hypothetical cost/demand scenarios on frozen distance summaries, constant fee and linear volume. Minimizes worst cost regret among the four candidates. No elasticity or observed profit.'}
