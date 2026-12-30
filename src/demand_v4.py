"""Frozen multi-city one-day-ahead recorded-volume benchmark with independent calibration.
Known past counts only; no unmet demand or live stream. Shanghai held out for city transfer.
"""
import json,math
import numpy as np,pandas as pd
from src.train_eta_v4 import SOURCES,sha,CUT1,CUT2,CUT3,OUT
from src.benchmark_v2 import CACHE,parse
from ml.demand_features import METHODS,forecast

def panel(city):
 name,_,h=SOURCES[city];f=CACHE/name;assert sha(f)==h
 r=pd.read_parquet(f,columns=['order_id','region_id','accept_time']);r['date']=parse(r.accept_time).dt.normalize();r=r[r.date.notna()&~r.order_id.duplicated(keep=False)];days=pd.date_range(r.date.min(),r.date.max());regions=sorted(r.loc[r.date<CUT1,'region_id'].unique());idx=pd.MultiIndex.from_product([regions,days],names=['region_id','date']);d=r.groupby(['region_id','date']).size().reindex(idx,fill_value=0).rename('orders').reset_index();d['city']=city;g=d.groupby('region_id').orders
 d['last_week']=g.shift(7);d['mean7']=g.transform(lambda x:x.shift(1).rolling(7).mean());d['mean14']=g.transform(lambda x:x.shift(1).rolling(14).mean());d['median7']=g.transform(lambda x:x.shift(1).rolling(7).median());d['weighted7']=g.transform(lambda x:x.shift(1).rolling(7).apply(lambda v:np.average(v,weights=np.arange(1,8)),raw=True));return d.dropna().copy()
def run():
 dev=pd.concat([panel(c) for c in ('Yantai','Chongqing')],ignore_index=True);tune=dev[(dev.date>=CUT1)&(dev.date<CUT2)];cal=dev[(dev.date>=CUT2)&(dev.date<CUT3)];val={k:float(abs(tune.orders-tune[k]).mean()) for k in METHODS};best=min(val,key=val.get);r=(cal.orders-cal[best]).to_numpy();q=float(max(0,np.partition(r,min(len(r)-1,math.ceil(.9*(len(r)+1))-1))[min(len(r)-1,math.ceil(.9*(len(r)+1))-1)]));metrics={};tables=[]
 for city,d in [('Yantai',dev[dev.city=='Yantai']),('Chongqing',dev[dev.city=='Chongqing']),('Shanghai',panel('Shanghai'))]:
  t=d[d.date>=CUT3].copy();t['forecast']=t[best];t['upper']=t.forecast+q;t['baseline']=t.last_week;t['error']=abs(t.orders-t.forecast);metrics[city]={'region_days':len(t),'recorded_orders':int(t.orders.sum()),'mae':float(t.error.mean()),'baseline_mae':float(abs(t.orders-t.baseline).mean()),'wape_pct':float(t.error.sum()/t.orders.sum()*100),'upper_coverage_pct':float((t.orders<=t.upper).mean()*100),'underprediction_pct':float((t.orders>t.forecast).mean()*100),'split':'later replay' if city!='Shanghai' else 'external city later replay; not used in selection/calibration'};t['date']=t.date.dt.strftime('%m-%d');tables.append(t[['city','date','region_id','orders','forecast','upper','baseline']]);print(city,metrics[city],flush=True)
 (OUT/'demand_metrics.json').write_text(json.dumps({'selected':best,'tune_mae':val,'calibration_residual_buffer_orders':q,'calibration_region_days':len(cal),'evaluations':metrics,'note':'One-day-ahead observed 14-day input window, fixed training-era region universe; zero means no recorded acceptance. Shanghai not used to select or calibrate this forecast. Upper 90% empirical target, no guaranteed future coverage. Recorded deliveries do not represent all market demand.'},indent=2));pd.concat(tables).to_csv(OUT/'demand_replay.csv',index=False)
if __name__=='__main__':run()
