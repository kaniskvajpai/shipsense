"""Minimal operational telemetry store: local SQLite or optional PostgreSQL.
Only aggregate-safe prediction metadata; never persist keys, prompts, addresses or feature values.
"""
import os,sqlite3,time
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parents[1]
DDL='''CREATE TABLE IF NOT EXISTS prediction_events (event_id TEXT PRIMARY KEY, created_at DOUBLE PRECISION NOT NULL, version TEXT NOT NULL, elapsed_ms DOUBLE PRECISION NOT NULL, out_of_range INTEGER NOT NULL)'''
@contextmanager
def connect():
 url=os.getenv('SHIPSENSE_DATABASE_URL','').strip()
 if url:
  import psycopg
  with psycopg.connect(url,connect_timeout=3) as db:yield db,'%s'
 else:
  folder=Path(os.getenv('SHIPSENSE_RUNTIME_DIR',str(ROOT/'.shipsense_runtime')));folder.mkdir(parents=True,exist_ok=True)
  db=sqlite3.connect(folder/'operations.sqlite',timeout=3)
  try:
   with db:
    db.execute('PRAGMA journal_mode=WAL');yield db,'?'
  finally:db.close()
def init():
 with connect() as (db,_):
  db.execute(DDL);db.execute('CREATE INDEX IF NOT EXISTS events_created ON prediction_events(created_at)')
def record(event_id,version,elapsed_ms,flag):
 with connect() as (db,q):
  db.execute(f'INSERT INTO prediction_events VALUES ({q},{q},{q},{q},{q})',(event_id,time.time(),version,elapsed_ms,int(flag)))
  db.execute(f'DELETE FROM prediction_events WHERE created_at < {q}',(time.time()-30*86400,))
def stats():
 with connect() as (db,q):
  rows=db.execute(f'SELECT elapsed_ms,out_of_range FROM prediction_events WHERE created_at >= {q}',(time.time()-86400,)).fetchall()
  total=len(rows);lat=sorted(float(r[0]) for r in rows)
  return {'predictions_24h':total,'flagged_inputs_24h':sum(r[1] for r in rows),'p95_inference_ms':lat[max(0,int(__import__('math').ceil(.95*total))-1)] if total else None,'storage':'PostgreSQL' if os.getenv('SHIPSENSE_DATABASE_URL') else 'SQLite','note':'Local API prediction telemetry only; no observed outcomes or live model accuracy.'}
