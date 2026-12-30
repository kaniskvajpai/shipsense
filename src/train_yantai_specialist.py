"""Local specialist challenger; selection and calibration before known retrospective test.
Only Yantai, not selected against external city holdout. Coordinate-aware input contract.
"""
import json,math
import numpy as np,pandas as pd,joblib,sklearn
from src.train_eta_v4 import OUT,SOURCES,split,model_fit,predict,scores,quantile,sha
from src.benchmark_v2 import CACHE,prepare
from ml.eta_features import FEATURES,add_workload,group_for,GROUPS
LOCAL=FEATURES+['lat','lng','region_id']
def run():
 name,_,h=SOURCES['Yantai'];f=CACHE/name;assert sha(f)==h
 d=add_workload(prepare(pd.read_parquet(f)));# Region represented as numeric ID, not geographic magnitude; one-hot via pandas category contract below.
 tr,va,cal,test=split(d);levels=sorted(int(i) for i in tr.aoi_type.unique());med=float(tr.duration.median())
 # Strong coordinate-aware model with point-in-time workload. Region not ordinal: let lat/lng represent geography; use region only for diagnostics.
 features=FEATURES+['lat','lng'];variants={}
 for leaves in (31,63):
  m=model_fit(tr,levels,features,leaves);v=scores(va.duration.to_numpy(),predict(m,va,levels,features));variants[leaves]=(m,v);print('specialist',leaves,v['mae_min'],flush=True)
 leaves=min(variants,key=lambda k:variants[k][1]['mae_min']);point=variants[leaves][0];low=model_fit(tr,levels,features,leaves,.05);high=model_fit(tr,levels,features,leaves,.95)
 p=predict(point,cal,levels,features);a=predict(low,cal,levels,features);z=predict(high,cal,levels,features);lo=np.minimum(np.minimum(a,z),p);hi=np.maximum(np.maximum(a,z),p);y=cal.duration.to_numpy();r=np.maximum(0,np.maximum(lo-y,y-hi));groups=np.array([group_for(n) for n in cal.backlog]);q=quantile(r);qs={k:quantile(r[groups==k]) for k in GROUPS if (groups==k).sum()>=500};ranges={k:{'p01':float(tr[k].quantile(.01)),'p99':float(tr[k].quantile(.99))} for k in features if k not in ('aoi_type','hour_sin','hour_cos') and tr[k].notna().any()}
 p=predict(point,test,levels,features);a=predict(low,test,levels,features);z=predict(high,test,levels,features);qq=np.array([qs.get(group_for(n),q) for n in test.backlog]);lo=np.maximum(0,np.minimum(np.minimum(a,z),p)-qq);hi=np.maximum(np.maximum(a,z),p)+qq;y=test.duration.to_numpy();m=scores(y,p,lo,hi);m['baseline_mae_min']=float(abs(y-med).mean())
 artifact={'point':point,'low':low,'high':high,'levels':levels,'features':features,'global_q':q,'group_q':qs,'version':'eta-v4-yantai-specialist','sklearn':sklearn.__version__,'ranges':ranges};joblib.dump(artifact,OUT/'eta_yantai.joblib',compress=3);met={'version':artifact['version'],'training_rows':len(tr),'validation':{str(k):v[1] for k,v in variants.items()},'selected_leaves':leaves,'calibration_rows':len(cal),'evaluation':m,'note':'Yantai coordinate-aware specialist; held-out dates previously inspected, so retrospective improvement, not a new independent test. Quantile interval with independent calibration, no live guarantee.'};(OUT/'eta_yantai_metrics.json').write_text(json.dumps(met,indent=2));print('SPECIALIST',m,flush=True)
if __name__=='__main__':run()
