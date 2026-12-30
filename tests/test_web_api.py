from fastapi.testclient import TestClient
from api.main import app

def test_api_endpoints_and_headers():
 with TestClient(app) as c:
  for name in ['health','overview','eta','demand','routes','warehouse']:
   response=c.get('/api/'+name)
   assert response.status_code==200
   assert response.headers['x-request-id']
   assert response.headers['x-content-type-options']=='nosniff'
  assert c.get('/api/demand').json()['metrics']['test_region_days']==629
  assert c.get('/api/eta').json()['metrics']['test_n']==42994

def test_cost_scenario_is_sensitive_and_validated():
 with TestClient(app) as c:
  low=c.post('/api/scenario',json={'fixed_hub_cost':5000,'proxy_cost_per_km':1,'fee_per_order':8})
  high=c.post('/api/scenario',json={'fixed_hub_cost':100000000,'proxy_cost_per_km':1,'fee_per_order':8})
  assert low.status_code==high.status_code==200
  assert low.json()['lowest_cost_hubs']==4 and high.json()['lowest_cost_hubs']==1
  assert c.post('/api/scenario',json={'fixed_hub_cost':-1}).status_code==422
