"""24 local concurrent actual HTTP predictions, not a production load benchmark."""
import subprocess,sys,time,json,urllib.request,concurrent.futures,statistics
p=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port','8768'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
base='http://127.0.0.1:8768'
try:
 for _ in range(100):
  try:urllib.request.urlopen(base+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('startup failed')
 m=json.load(urllib.request.urlopen(base+'/api/v4/eta/model'));payload={'aoi_type':m['aoi_types'][0]}
 def run(i):
  start=time.perf_counter();q=urllib.request.Request(base+'/api/v4/eta/predict',data=json.dumps({**payload,'backlog':10+i}).encode(),headers={'Content-Type':'application/json'});r=json.load(urllib.request.urlopen(q,timeout=25));return (time.perf_counter()-start)*1000,r['prediction_id'],r['predicted_duration_min']
 with concurrent.futures.ThreadPoolExecutor(4) as e:values=list(e.map(run,range(24)))
 lat=sorted(v[0] for v in values);out={'requests':len(values),'concurrent_workers':4,'successful_unique_ids':len({v[1] for v in values}),'prediction_variants':len({v[2] for v in values}),'p50_http_ms':statistics.median(lat),'p95_http_ms':lat[22],'max_http_ms':max(lat),'note':'Local cloud single-process smoke only, not public load certification.'};print(json.dumps(out,indent=2));assert out['successful_unique_ids']==24
finally:p.terminate();p.wait(timeout=10)
