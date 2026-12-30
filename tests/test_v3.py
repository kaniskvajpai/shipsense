import json
from io import BytesIO
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app
from api import copilot,live_weather

def test_grounded_hubs_and_route_actions():
 with TestClient(app) as c:
  x=c.post('/api/copilot/ask',json={'question':'Compare 3 hubs'}).json()
  assert x['engine']=='local_data_assistant' and x['action']['hubs']==3
  assert '14.68 km' in x['answer'] and '27.55 km' in x['answer']
  r=c.post('/api/copilot/ask',json={'question':'Route 7 best method'}).json()
  assert r['action']['routeId']==7 and len(r['facts'])==3
  assert c.post('/api/copilot/ask',json={'question':'','context':{}}).status_code==422
  assert c.post('/api/copilot/ask',json={'question':'a','context':{'hubs':9}}).status_code==422

def test_weather_success_cache_and_failure():
 sample={'city':'Yantai','temperature':12.,'local_time':'2026-12-29T10:00','source':'Open-Meteo','source_url':'https://open-meteo.com','units':{'temperature':'°C','wind_speed':'km/h','precipitation':'mm'},'wind_speed':5.,'precipitation':0.,'forecast':[]}
 live_weather._cache.clear()
 with TestClient(app) as c,patch('api.live_weather.fetch_open_meteo',return_value=sample) as mock:
  a=c.get('/api/live/weather?city=Yantai').json();b=c.get('/api/live/weather?city=Yantai').json()
  assert a['freshness']=='fresh' and b['freshness']=='cached' and mock.call_count==1
  assert c.get('/api/live/weather?city=invalid').status_code==400
 live_weather._cache.clear()
 with TestClient(app) as c,patch('api.live_weather.fetch_open_meteo',side_effect=OSError('fail')):
  assert c.get('/api/live/weather?city=Yantai').status_code==503

def test_optional_gemini_intent_and_default_no_external():
 with TestClient(app) as c,patch.dict('os.environ',{'SHIPSENSE_GEMINI_FREE_CONFIRMED':'1','GEMINI_API_KEY':'TEST_PLACEHOLDER_ONLY'}),patch('api.copilot.urllib.request.urlopen') as remote:
  default=c.post('/api/copilot/ask',json={'question':'3 hubs'}).json()
  assert default['engine']=='local_data_assistant' and not remote.called
  remote.return_value.__enter__.return_value=BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'functionCall':{'name':'choose_topic','args':{'topic':'hubs','number':3}}}]}}]}).encode())
  result=c.post('/api/copilot/ask',json={'question':'Compare the three-facility scenario','use_gemini':True}).json()
  assert result['engine']=='gemini_intent_verified_local' and '14.68' in result['answer']
  req=remote.call_args.args[0];payload=json.loads(req.data)
  assert 'googleSearch' not in json.dumps(payload) and payload['tools'][0]['functionDeclarations'][0]['name']=='choose_topic'
  before=remote.call_count
  c.post('/api/copilot/ask',json={'question':'my password is private','use_gemini':True})
  assert remote.call_count==before
 copilot.calls.clear()

def test_external_city_snapshot():
 with TestClient(app) as c:
  x=c.get('/api/transfer').json()
  assert x['available'] and x['evaluation']['external_city']['orders']==31415
  assert 'lat' not in x['features'] and 'region_id' not in x['features']
  reply=c.post('/api/copilot/ask',json={'question':'Show Jilin transfer'}).json()
  assert reply['action']['view']=='eta' and '31,415' in reply['answer']
