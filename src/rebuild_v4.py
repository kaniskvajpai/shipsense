"""Offline reproducible benchmark pipeline. No automatic retraining on app startup.
Run in a dedicated environment with benchmark and optimization requirements.
Use --download to allow official source downloads for ETA (route streaming fetches missing official subsets).
"""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];STORE=ROOT/'benchmarks/v4'
FILES=['eta_yantai.joblib','eta_yantai_metrics.json','demand_metrics.json','demand_replay.csv','routes_expanded.csv','routes_expanded_metrics.json','capacitated_routes.json']
def manifest():
 result={n:hashlib.sha256((STORE/n).read_bytes()).hexdigest() for n in FILES};(STORE/'planning_manifest.json').write_text(json.dumps(result,indent=2));return result
def main():
 p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');p.add_argument('--manifest-only',action='store_true');args=p.parse_args()
 if not args.manifest_only:
  from src.benchmark_v2 import get_sources
  get_sources(download=args.download)  # Original 13 Amazon research routes + checked Yantai
  for module,flags in [('src.train_eta_v4',['--download'] if args.download else []),('src.train_yantai_specialist',[]),('src.demand_v4',[]),('src.routes_v4',['--count','120']),('src.capacitated_routes_v4',[])]:subprocess.run([sys.executable,'-m',module,*flags],cwd=ROOT,check=True)
 print(json.dumps(manifest(),indent=2))
if __name__=='__main__':main()
