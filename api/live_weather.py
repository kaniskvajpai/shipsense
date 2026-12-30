"""Read-only, no-key Open-Meteo non-commercial weather context.
Current model estimates are never joined to historical demand or past ETA data.
"""
from datetime import datetime,timezone
from threading import Lock
import json,time,urllib.parse,urllib.request
from fastapi import APIRouter,HTTPException
router=APIRouter(prefix='/api/live',tags=['Live conditions'])
CITIES={'Yantai':(37.46,121.45),'Delhi':(28.6139,77.2090),'Noida':(28.5355,77.3910),'Bengaluru':(12.9716,77.5946)}
SOURCE='https://open-meteo.com/en/docs'
CACHE_TTL=600
STALE_TTL=3600
_cache={};_lock=Lock()

def fetch_open_meteo(city):
 lat,lng=CITIES[city]
 params={'latitude':lat,'longitude':lng,'current':'temperature_2m,precipitation,weather_code,wind_speed_10m','hourly':'precipitation_probability,temperature_2m','forecast_days':1,'timezone':'auto'}
 url='https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode(params)
 req=urllib.request.Request(url,headers={'User-Agent':'ShipSense-research-demo/3.0','Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=12) as result:
  data=json.load(result)
 current=data['current'];units=data['current_units']
 keys=['temperature_2m','precipitation','weather_code','wind_speed_10m']
 if not all(k in current and isinstance(current[k],(int,float)) for k in keys) or not current.get('time'):raise ValueError('Missing weather data')
 hourly=data.get('hourly',{});times=hourly.get('time',[])
 forecast=[]
 for i,t in enumerate(times):
  if t>=current['time'] and len(forecast)<4:
   forecast.append({'time':t,'temperature':hourly.get('temperature_2m',[None]*len(times))[i],'precipitation_probability':hourly.get('precipitation_probability',[None]*len(times))[i]})
 return {'city':city,'location':{'latitude':lat,'longitude':lng},'source':'Open-Meteo','source_url':SOURCE,'fetched_at_utc':datetime.now(timezone.utc).isoformat(),'local_time':current['time'],'timezone':data.get('timezone'),'temperature':current['temperature_2m'],'precipitation':current['precipitation'],'wind_speed':current['wind_speed_10m'],'weather_code':current['weather_code'],'units':{'temperature':units.get('temperature_2m','°C'),'precipitation':units.get('precipitation','mm'),'wind_speed':units.get('wind_speed_10m','km/h')},'forecast':forecast,'meaning':'Current numerical weather-model estimates, not live delivery status or a validated ETA input.'}

def get_weather(city):
 if city not in CITIES:raise HTTPException(400,'Unknown city')
 # Single flight under one bounded lock; caches public weather only.
 with _lock:
  now=time.monotonic();cached=_cache.get(city)
  if cached and now-cached[0]<CACHE_TTL:return {**cached[1],'freshness':'cached','cache_age_seconds':round(now-cached[0])}
  try:
   x=fetch_open_meteo(city);_cache[city]=(time.monotonic(),x)
   return {**x,'freshness':'fresh','cache_age_seconds':0}
  except Exception:
   if cached and now-cached[0]<STALE_TTL:return {**cached[1],'freshness':'stale','cache_age_seconds':round(now-cached[0])}
   raise HTTPException(503,'Current weather service unavailable; no substitute values shown.')

@router.get('/weather')
def weather(city:str='Yantai'):
 return get_weather(city)
@router.get('/cities')
def cities():
 return {'cities':list(CITIES)}
