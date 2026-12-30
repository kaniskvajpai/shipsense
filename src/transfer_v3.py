"""Non-geographic transfer model: Yantai development -> Jilin external-city evaluation.
This uses different feature set from the main benchmark; no model is trained on Jilin.
"""
from pathlib import Path
import argparse,hashlib,json,urllib.request
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from threadpoolctl import threadpool_limits
from src.benchmark_v2 import prepare,partition,CACHE,EXPECTED_HASHES,LADE
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'benchmarks/v3'
JILIN='https://huggingface.co/datasets/Cainiao-AI/LaDe-D/resolve/main/data/delivery_jl-00000-of-00001-a4fbefe3c368583c.parquet'
JILIN_SHA='ed0296b83d84f739bb91ab3d3cf1a430cf71e3793e25ddf50f88aa3ef34b51fc'
FEATURES=['planned_km','hour_sin','hour_cos','aoi_type']
def checked(name,url,digest,download):
 p=CACHE/name
 if not p.exists():
  if not download:raise FileNotFoundError(f'{p.name} missing; run --download')
  CACHE.mkdir(parents=True,exist_ok=True);temp=p.with_suffix('.partial')
  urllib.request.urlretrieve(url,temp);temp.replace(p)
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 if h!=digest:raise ValueError('Source hash mismatch')
 return p
def run(download=False):
 yt=checked('lade_yt.parquet',LADE,EXPECTED_HASHES['lade_yt.parquet'],download)
 jl=checked('lade_jl.parquet',JILIN,JILIN_SHA,download)
 tr,val,test,*_=partition(prepare(pd.read_parquet(yt)))
 ext=prepare(pd.read_parquet(jl))
 assert set(ext.city)=={'Jilin'} and set(tr.city)=={'Yantai'}
 # exclude coordinates and region/courier identity to permit a defensible transfer comparison.
 cats=sorted(tr.aoi_type.unique().tolist())
 def x(d):
  out=d[FEATURES].copy();out['aoi_type']=pd.Categorical(out.aoi_type,categories=cats);return out
 median=float(tr.duration.median())
 model=HistGradientBoostingRegressor(loss='quantile',quantile=.5,categorical_features='from_dtype',max_iter=150,max_leaf_nodes=31,random_state=42)
 with threadpool_limits(limits=4):model.fit(x(tr),tr.duration)
 def evaluate(d):
  p=np.maximum(0,model.predict(x(d)))
  return {'orders':len(d),'model_mae_min':float(mean_absolute_error(d.duration,p)),'global_median_mae_min':float(mean_absolute_error(d.duration,np.full(len(d),median))),'mean_actual_min':float(d.duration.mean()),'missing_planned_distance_pct':float(d.planned_km.isna().mean()*100)}
 result={'model':'Yantai-only HGB median, transferable features','features':FEATURES,'train_orders':len(tr),'validation':evaluate(val),'evaluation':{'source_city_holdout':evaluate(test),'external_city':evaluate(ext)},'sources':{'Yantai':{'sha256':EXPECTED_HASHES['lade_yt.parquet'],'url':LADE},'Jilin':{'sha256':JILIN_SHA,'url':JILIN}},'raw_external_orders':len(pd.read_parquet(jl)),'limitations':'Entire Jilin sample evaluated without fitting or calibration on Jilin. This is a cross-city shift test; separate transferable model, not comparable to the main coordinate-aware benchmark. Source dates lack year. No real-world deployment.'}
 OUT.mkdir(parents=True,exist_ok=True);p=OUT/'transfer_metrics.json';p.write_text(json.dumps(result,indent=2,allow_nan=False))
 (OUT/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()},indent=2))
 print(json.dumps(result,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--download',action='store_true');run(ap.parse_args().download)
