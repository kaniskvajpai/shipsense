"""Atomically materialize immutable, typed analytical snapshots in SQLite."""
import csv,hashlib,json,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'benchmarks/v2'
SCHEMAS={
'demand_daily':('date TEXT PRIMARY KEY,orders INTEGER,forecast REAL,baseline REAL'),
'demand_daily_regions':('region_id INTEGER,date TEXT,orders INTEGER,forecast REAL,baseline REAL,error REAL,baseline_error REAL,PRIMARY KEY(region_id,date)'),
'eta_daily':('date TEXT PRIMARY KEY,orders INTEGER NOT NULL CHECK(orders>0),actual_mean REAL,prediction_mean REAL,mae REAL,baseline_mae REAL,coverage REAL CHECK(coverage BETWEEN 0 AND 1)'),
'eta_regions':('region_id INTEGER PRIMARY KEY,orders INTEGER NOT NULL CHECK(orders>0),mae REAL,baseline_mae REAL,coverage REAL CHECK(coverage BETWEEN 0 AND 1)'),
'route_benchmark':('route INTEGER,station TEXT,stops INTEGER CHECK(stops>0),method TEXT,matrix_travel_min REAL,soft_window_late_min REAL,late_stops INTEGER,replay_duration_min REAL,PRIMARY KEY(route,method)'),
'route_example':('route INTEGER,method TEXT,sequence INTEGER,lat REAL,lng REAL,type TEXT,PRIMARY KEY(route,method,sequence)'),
'warehouse_candidates':('candidate_id INTEGER PRIMARY KEY,lat REAL,lng REAL'),
'warehouse_demand_grid':('lat_bin REAL,lng_bin REAL,orders INTEGER CHECK(orders>0),PRIMARY KEY(lat_bin,lng_bin)'),
'warehouse_scenarios':('hub_count INTEGER PRIMARY KEY,train_mean_km REAL,test_mean_km REAL,test_weighted_km REAL,test_orders INTEGER CHECK(test_orders>0),candidate_ids TEXT')
}
def build():
 target=OUT/'analytics.sqlite';temp=OUT/'analytics.tmp.sqlite'
 if temp.exists():temp.unlink()
 with sqlite3.connect(temp) as db:
  for table,schema in SCHEMAS.items():
   db.execute(f'CREATE TABLE {table} ({schema})')
   with (OUT/(table+'.csv')).open(newline='',encoding='utf-8') as f:
    reader=csv.reader(f);header=next(reader)
    db.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in header)})',reader)
  assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
  assert db.execute('SELECT count(*) FROM route_benchmark').fetchone()[0]==39
  assert db.execute('SELECT count(*) FROM warehouse_scenarios').fetchone()[0]==4
 temp.replace(target)
 files=[p for p in OUT.iterdir() if p.suffix in ('.csv','.json','.sqlite') and p.name!='manifest.json']
 (OUT/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)},indent=2))
if __name__=='__main__':build()
