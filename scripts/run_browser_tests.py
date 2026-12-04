"""Run the existing browser coverage in independent, bounded parallel workers."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
profile=os.environ.get('TEST_PROFILE','full')
if profile not in ('fast','full'):
    raise SystemExit('Invalid TEST_PROFILE: '+profile)
workers=['layout-a','layout-b','interactions'] if profile=='full' else ['layout-a','interactions']

def run(worker):
    started=time.monotonic()
    env={**os.environ,'BROWSER_TEST_WORKER':worker,'PYTHONUNBUFFERED':'1'}
    result=subprocess.run([sys.executable,str(ROOT/'scripts/test_browser.py')],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    return worker,result.returncode,result.stdout,time.monotonic()-started

if __name__=='__main__':
    start=time.monotonic()
    print(f'Parallel browser validation: {profile}, {len(workers)} workers',flush=True)
    with ThreadPoolExecutor(max_workers=len(workers)) as pool:
        results=list(pool.map(run,workers))
    for worker,code,output,seconds in results:
        print(f'::group::{worker} ({seconds:.1f}s; exit {code})',flush=True)
        print(output,end='' if output.endswith('\n') else '\n',flush=True)
        print('::endgroup::',flush=True)
    print(f'Browser validation elapsed: {time.monotonic()-start:.1f}s',flush=True)
    if any(code for _,code,_,_ in results):
        raise SystemExit(1)
