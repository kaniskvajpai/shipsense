import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from src.benchmark_v2 import prepare,partition,FEATURES,nearest,improve,evaluate,route_problem

def test_leakage_safe_features():
 assert 'delivery_gps_lat' not in FEATURES and 'delivery_time' not in FEATURES and 'distance_km' not in FEATURES
 d=pd.DataFrame({'order_id':[1,2], 'accept_time':['05-01 10:00:00']*2,'delivery_time':['05-01 11:00:00']*2,'accept_gps_time':['05-01 10:00:00','05-01 10:01:00'],'lat':[37.5]*2,'lng':[121.5]*2,'accept_gps_lat':[37.4]*2,'accept_gps_lng':[121.4]*2})
 out=prepare(d)
 assert out.planned_km.iloc[0]>0
 assert np.isnan(out.planned_km.iloc[1])

def test_split_embargo():
 raw=pd.DataFrame({'order_id':range(10),'accepted':pd.date_range('2000-05-01',periods=10),'completed':pd.date_range('2000-05-01',periods=10)+pd.Timedelta(hours=1)})
 raw.loc[5,'completed']=pd.Timestamp('2000-05-09');raw['date']=raw.accepted
 tr,va,te,c1,c2=partition(raw)
 assert tr.completed.max()<c1 and va.completed.max()<c2
 assert 5 not in tr.order_id.values
 assert len(te)==2

def test_route_complete_and_nonworsening():
 T=np.array([[0,4,10,8],[4,0,2,6],[9,7,0,3],[1,8,2,0]],float)
 svc=np.array([0,2,3,4]);lo=np.array([-np.inf]*4);hi=np.array([np.inf,8,20,30])
 n=nearest(T,0);b=improve(n,T,svc,lo,hi,iterations=100)
 assert sorted(b[:-1])==list(range(4)) and b[0]==b[-1]==0
 calc=lambda x: evaluate(x,T,svc,lo,hi)[0]+2*evaluate(x,T,svc,lo,hi)[1]
 assert calc(b)<=calc(n)

def test_wait_and_lateness():
 T=np.array([[0,3,3],[3,0,2],[3,2,0]],float)
 travel,tardy,count,duration=evaluate([0,1,2,0],T,np.array([0,4,1]),np.array([-np.inf,5,-np.inf]),np.array([np.inf,4,10]))
 assert (travel,tardy,count,duration)==(8,2,2,15)

def test_artifact_integrity():
 root=Path(__file__).resolve().parents[1]/'benchmarks/v2'
 r=pd.read_csv(root/'route_benchmark.csv');assert len(r)==39 and r.route.nunique()==13
 assert (r.groupby('route').method.nunique()==3).all()
 w=pd.read_csv(root/'warehouse_scenarios.csv');assert w.hub_count.tolist()==[1,2,3,4]
 assert w.test_orders.nunique()==1
