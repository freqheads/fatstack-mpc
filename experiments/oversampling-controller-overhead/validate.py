"""Frozen original controls/inputs/calendar, exact audio and routing preservation."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[1];T=Path('/private/tmp/fatstack-controller-eligibility-first');assert not(A/'VALIDATION-PLAN.json').exists();build=json.loads((A/'build.json').read_text());base=json.loads((A/'PLAN.json').read_text());oldhost=Path('/private/tmp/fatstack-r4-prospective-host-final/host');host=T/'counter-host'
recipes={}
for name,worker in [('sparse','059'),('biased','060'),('automation','061')]:
 path=R/'experiments/oversampling-efficiency-round4/agents'/worker/'recipe.py';spec=importlib.util.spec_from_file_location('eligibility_'+name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);recipes[name]=(m,path)
command=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I/private/tmp/fatstack-r4-noise-package/wheel-venv/lib/python3.13/site-packages/dsp_lab/include',str(A/'counter_host.cpp'),'-o',str(host)]
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Require complete word-exact output and same seven actual routing counters, preserving all rates/callbacks/ceilings/events; no gate relaxation.',rates=[8000,44100,48000,96000],callbacks=[1,37,128,511],ceilings=[1,2,4,8],profiles=list(recipes),policies=['off','sdkdefault'],comparisons=384,captures=768,host_qualification='Eight extra current-parent renders compare extended-counter host to original prospective host: rates44100/48000 callbacks37/511 ceilings1/8, sparse profile. Outputs and original trace fields exact.',capture='Original16397-frame stereo, complete startup/events/tails; no fitted alignment/gain/trim. Original nominal callback grid union exact five Color events.',locks=dict(runner=sha256(A/'validate.py'),counter_host_source=sha256(A/'counter_host.cpp'),old_host=sha256(oldhost),build=sha256(A/'build.json'),recipes={n:sha256(p)for n,(m,p)in recipes.items()},libraries={**{'parent-'+p:v['sha256']for p,v in base['baseline'].items()},**{'candidate-'+p:v['sha256']for p,v in build['libraries'].items()}}),command=command)
write_json(A/'VALIDATION-PLAN.json',plan);result=dict(status='running',host_qualification=[],comparisons=[])
def digest(y):return hashlib.sha256(y.tobytes()).hexdigest()
def render(h,lib,x,rate,block,factor,events,work):
 cmd=[str(h),lib,str(rate),str(block),str(factor),str(int(events)),str(len(x)),str(work/'trace.json')];y=render_float32(cmd,x);return y,json.loads((work/'trace.json').read_text())
try:
 q=subprocess.run(command,capture_output=True,text=True);result['build']=dict(returncode=q.returncode,stderr=q.stderr);assert q.returncode==0,q.stderr;result['host_sha256']=sha256(host)
 with audio_workspace()as work:
  for rate in [44100,48000]:
   x=recipes['sparse'][0].workload(rate)[0]
   for block in [37,511]:
    for factor in [1,8]:
     a,ta=render(oldhost,base['baseline']['off']['path'],x,rate,block,factor,False,work);b,tb=render(host,base['baseline']['off']['path'],x,rate,block,factor,False,work);counts=tb.pop('island_counters');assert ta==tb and np.array_equal(a.view(np.uint32),b.view(np.uint32));result['host_qualification'].append(dict(rate=rate,block=block,ceiling=factor,exact=True,output_sha256=digest(a),counters=counts))
  #2rates x2callbacks x2ceilings =8 qualifications.
  for profile,(m,path)in recipes.items():
   for rate in plan['rates']:
    x=m.workload(rate)[0]
    for block in plan['callbacks']:
     for factor in plan['ceilings']:
      for policy in plan['policies']:
       a,ta=render(host,base['baseline'][policy]['path'],x,rate,block,factor,profile=='automation',work);b,tb=render(host,build['libraries'][policy]['path'],x,rate,block,factor,profile=='automation',work);words=int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32)));row=dict(profile=profile,rate=rate,block=block,ceiling=factor,policy=policy,input_sha256=digest(x),parent_sha256=digest(a),candidate_sha256=digest(b),unequal_words=words,trace_exact=ta==tb,nonfinite_words=int((~np.isfinite(b)).sum()),island_counters=tb['island_counters']);result['comparisons'].append(row)
       assert words==0 and row['trace_exact']and row['nonfinite_words']==0,row
    write_json(A/'validation.json',result);print(profile,rate,len(result['comparisons']),'exact',flush=True)
 result.update(status='complete_exact',summary=dict(qualified_host_cases=len(result['host_qualification']),comparisons=len(result['comparisons']),candidate_source_validated=True))
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'validation.json',result)
