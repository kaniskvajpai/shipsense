import json,math,os,tempfile
import numpy as np,pandas as pd
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app,_buckets
from api.planning_v4 import allocate
from ml.eta_features import add_workload
from ml.demand_features import forecast

def test_point_in_time_workload():
 d=pd.DataFrame({'city':['Yantai']*4,'courier_id':[1]*4,'accepted':pd.to_datetime(['2000-05-01 10:00','2000-05-01 10:05','2000-05-01 10:20','2000-05-01 10:20']),'completed':pd.to_datetime(['2000-05-01 10:10','2000-05-01 10:50','2000-05-01 11:00','2000-05-01 11:30']),'duration':[10,45,40,70]})
 f=add_workload(d);assert f.backlog.tolist()==[0,1,1,1];assert f.accepted_hour.tolist()==[0,1,2,2];assert f.completed_hour.tolist()==[0,0,1,1];assert f.mean_completed_duration_day.iloc[2]==10;assert np.isnan(f.mean_completed_duration_day.iloc[1]);# Future completion time cannot change past features
 d.loc[3,'completed']=pd.Timestamp('2000-05-02');d.loc[3,'duration']=900;g=add_workload(d);pd.testing.assert_frame_equal(f.iloc[:,:][['backlog','accepted_hour','completed_hour','completed_day','mean_completed_duration_day']],g[['backlog','accepted_hour','completed_hour','completed_day','mean_completed_duration_day']])

def test_real_prediction_and_monitoring():
 with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'SHIPSENSE_RUNTIME_DIR':d,'SHIPSENSE_DATABASE_URL':'','SHIPSENSE_PUBLIC_MODE':'0'}),TestClient(app) as c:
  m=c.get('/api/v4/eta/model').json();assert m['training_rows']>400000 and len(m['evaluations'])==4 and m['evaluations']['Shanghai']['orders']==1483864
  a=c.post('/api/v4/eta/predict',json={'aoi_type':m['aoi_types'][0]});assert a.status_code==200,a.text;r=a.json();assert 0<=r['lower_min']<=r['predicted_duration_min']<=r['upper_min'];assert r['telemetry_recorded'];assert r['model_version']=='eta-v4.0'
  b=c.post('/api/v4/eta/predict',json={'aoi_type':m['aoi_types'][0],'planned_km':30,'backlog':100});assert b.status_code==200 and b.json()['predicted_duration_min']!=r['predicted_duration_min']
  z=c.post('/api/v4/eta/predict',json={'model_scope':'yantai_specialist','city':'Yantai','lat':37.5,'lng':121.4,'aoi_type':m['aoi_types'][0]});assert z.status_code==200,z.text;assert z.json()['model_version']=='eta-v4-yantai-specialist'
  assert c.post('/api/v4/eta/predict',json={'backlog':-1}).status_code==422
  assert c.post('/api/v4/eta/predict',json={'completed_hour':20,'completed_day':1}).status_code==422
  assert c.get('/api/v4/monitor').json()['predictions_24h']==3
  rel=c.get('/api/v4/eta/reliability').json();assert len(rel['regions'])>10 and len(rel['rolling_development'])==2

def test_allocation_exact_for_small_case():
 d=[{'region_id':1,'forecast':11.,'orders':20},{'region_id':2,'forecast':6.,'orders':8},{'region_id':3,'forecast':25.,'orders':22}];res=allocate(d,3,10,0);best=min(sum(max(0,x['forecast']-n*10) for n,x in zip(a,d)) for a in __import__('itertools').product(range(4),repeat=3) if sum(a)<=3);assert abs(res['forecast_uncovered']-best)<1e-8;assert res['allocated']<=3

def test_batch_demand_and_network():
 with TestClient(app) as c:
  m=c.get('/api/v4/demand/model').json();assert len(m['evaluations'])==3;v=list(range(1,15));r=c.post('/api/v4/demand/predict',json={'city':'Yantai','prior_counts':v});assert r.status_code==200 and abs(r.json()['forecast_orders']-forecast(v,m['selected']))<.01
  assert c.post('/api/v4/demand/predict',json={'city':'Yantai','prior_counts':[1]}).status_code==422
  a=c.post('/api/v4/demand/allocation',json={'city':'Chongqing','date':m['dates']['Chongqing'][-1],'riders':20,'capacity':50});assert a.status_code==200,a.text;assert a.json()['allocated']<=20
  n=c.post('/api/v4/network/capacity',json={'hubs':2,'capacity_per_hub':30000,'road_multiplier':1.4});assert n.status_code==200,n.text;v=n.json();assert v['served']+v['unserved']==v['training_grid_orders'];assert v['served']==60000;assert all(x['assigned']<=x['capacity'] for x in v['sites'])
  stress=c.post('/api/v4/cost/stress',json={});assert stress.status_code==200 and len(stress.json()['scenarios'])==9 and 1<=stress.json()['minimax_regret_hubs']<=4
  e=c.get('/api/v4/routes/expanded').json();assert e['evaluated_routes']==120 and e['two_start_beats_nearest_objective']==120
  cv=c.get('/api/v4/routes/capacitated').json();assert cv['solved']==13
  for row in cv['scenarios']:
   assert row['ortools']['served_stops']==row['stops'];assert all(v<=row['vehicle_capacity_cm3'] for v in row['ortools']['volume_by_vehicle_cm3'])

def test_public_mode_disables_gemini_and_limits_payloads():
 with patch.dict(os.environ,{'SHIPSENSE_PUBLIC_MODE':'1','SHIPSENSE_GEMINI_FREE_CONFIRMED':'1','GEMINI_API_KEY':'FAKE_TEST_KEY'}),TestClient(app) as c:
  assert not c.get('/api/copilot/status').json()['gemini_configured'];r=c.post('/api/copilot/ask',json={'question':'compare 3 hubs','use_gemini':True});assert r.json()['engine']=='local_data_assistant' and not r.json()['external_attempted']
  assert c.post('/api/v4/eta/predict',content='a'*17000).status_code==413
  _buckets.clear()
  for i in range(10):assert c.post('/api/copilot/ask',json={'question':'help'}).status_code==200
  assert c.post('/api/copilot/ask',json={'question':'help'}).status_code==429
  _buckets.clear()
