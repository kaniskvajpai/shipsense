"""Point-in-time workload features. A count is based only on events before acceptance.
Same-timestamp events are excluded (conservative: their ordering is unknown).
No raw IDs or outcomes are exposed by the inference service.
"""
import numpy as np
import pandas as pd
FEATURES=['planned_km','hour_sin','hour_cos','aoi_type','backlog','accepted_hour','completed_hour','completed_day','mean_completed_duration_day']
BASIC=FEATURES[:4]
GROUPS=['0–5','6–20','21–50','51+']
def group_for(n):
 return GROUPS[int(n>5)+int(n>20)+int(n>50)]
def frame(d,levels,features=FEATURES):
 x=d[features].copy();x['aoi_type']=pd.Categorical(x.aoi_type,categories=levels)
 return x
def feature_row(v):
 h=v['accept_hour'];return {'planned_km':v['planned_km'],'hour_sin':np.sin(2*np.pi*h/24),'hour_cos':np.cos(2*np.pi*h/24),'aoi_type':v['aoi_type'],**{k:v[k] for k in FEATURES[4:]}}
def add_workload(d):
 d=d.reset_index(drop=True).copy();out=np.zeros((len(d),5),dtype=float);out[:,4]=np.nan
 # Convert explicitly to seconds: pandas timestamp precision can vary by version.
 accepted=d.accepted.to_numpy(dtype='datetime64[s]').astype('int64');completed=d.completed.to_numpy(dtype='datetime64[s]').astype('int64');duration=d.duration.to_numpy(float)
 for ix in d.groupby(['city','courier_id'],sort=False).indices.values():
  a=accepted[ix];c=completed[ix];a_sort=np.sort(a);order=np.argsort(c,kind='stable');c_sort=c[order]
  na=np.searchsorted(a_sort,a,side='left');nc=np.searchsorted(c_sort,a,side='left');lo1=np.searchsorted(c_sort,a-3600,side='left');lo24=np.searchsorted(c_sort,a-86400,side='left')
  olda=np.searchsorted(a_sort,a-3600,side='left');count=nc-lo24;prefix=np.r_[0.,np.cumsum(duration[ix][order])]
  out[ix,0]=na-nc;out[ix,1]=na-olda;out[ix,2]=nc-lo1;out[ix,3]=count
  out[ix,4]=np.divide(prefix[nc]-prefix[lo24],count,out=np.full(len(ix),np.nan),where=count>0)
 assert np.min(out[:,:4])>=0, 'Invalid chronological workload'
 for i,k in enumerate(FEATURES[4:]):d[k]=out[:,i]
 return d
