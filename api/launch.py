"""Local development launcher. Secret is entered without echo and only in process environment."""
import argparse,getpass,os
import uvicorn

def main():
 p=argparse.ArgumentParser();p.add_argument('--gemini-free',action='store_true');args=p.parse_args()
 os.environ.pop('GEMINI_API_KEY',None);os.environ['SHIPSENSE_GEMINI_FREE_CONFIRMED']='0'
 if args.gemini_free and os.getenv('SHIPSENSE_PUBLIC_MODE')!='1':
  print('Only use an eligible unbilled Gemini FREE project. Never enable billing.')
  if input('Confirmed free eligibility and no billing? (Y/N): ').strip().lower()=='y':
   key=getpass.getpass('Enter API key locally (hidden): ').strip()
   if key:os.environ['GEMINI_API_KEY']=key;os.environ['SHIPSENSE_GEMINI_FREE_CONFIRMED']='1';print('Gemini optional mode configured. No key saved.')
 if os.environ['SHIPSENSE_GEMINI_FREE_CONFIRMED']!='1':print('Using built-in local data assistant.')
 uvicorn.run('api.main:app',host='127.0.0.1',port=8000)
if __name__=='__main__':main()
