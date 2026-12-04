"""Run browser coverage and optional independent unit/site checks in parallel."""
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
# Keep the browser-only CLI available for local development.
include_unit=os.environ.get('INCLUDE_UNIT_TESTS','0')
if include_unit not in ('0','1'):
    raise SystemExit('Invalid INCLUDE_UNIT_TESTS: '+include_unit)
if include_unit=='1':
    workers=['site-validation','form-unit-tests',*workers]

def run(worker):
    started=time.monotonic()
    env={**os.environ,'BROWSER_TEST_WORKER':worker,'PYTHONUNBUFFERED':'1'}
    commands={
        'site-validation':[sys.executable,str(ROOT/'scripts/test_site.py')],
        'form-unit-tests':['node',str(ROOT/'scripts/test_website_forms.js')],
    }
    command=commands.get(worker,[sys.executable,str(ROOT/'scripts/test_browser.py')])
    result=subprocess.run(command,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    return worker,result.returncode,result.stdout,time.monotonic()-started

if __name__=='__main__':
    start=time.monotonic()
    print(f'Parallel website validation: {profile}, {len(workers)} workers',flush=True)
    with ThreadPoolExecutor(max_workers=len(workers)) as pool:
        results=list(pool.map(run,workers))
    for worker,code,output,seconds in results:
        print(f'::group::{worker} ({seconds:.1f}s; exit {code})',flush=True)
        print(output,end='' if output.endswith('\n') else '\n',flush=True)
        print('::endgroup::',flush=True)
    print(f'Validation elapsed: {time.monotonic()-start:.1f}s',flush=True)
    if any(code for _,code,_,_ in results):
        raise SystemExit(1)
