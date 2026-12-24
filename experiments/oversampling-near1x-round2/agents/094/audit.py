"""Fatstack-specific inspection of frozen native candidate entry boundaries; no clocks."""
from pathlib import Path
import hashlib,json,re,sys
sys.path.insert(0,'/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src')
from dsp_lab.workspace import run_case
OUT=Path('/private/tmp/fatstack-r2-094');OUT.mkdir(exist_ok=True)
rows=[]
for name,folder in [('cmsis','/private/tmp/fatstack-r2-composed/cmsis-lut-plateau'),('uniform','/private/tmp/fatstack-r2-uniform-clip'),('bounded','/private/tmp/fatstack-r2-bounded-proxy'),('043','/private/tmp/fatstack-r2-043'),('041','/private/tmp/fatstack-r2-041')]:
 p=Path(folder);lib=p/'auto.dylib';r=run_case(['/usr/bin/otool','-tvV',str(lib)],capture_output=True,text=True,check=True)
 (OUT/(name+'.asm')).write_text(r.stdout)
 owner='';calls=[];symbols=[]
 for line in r.stdout.splitlines():
  if line.endswith(':') and not line.startswith('/'):
   owner=line[:-1];symbols.append(owner)
  if re.search(r'\t(?:bl|blr|b)\t',line) and any(s in line for s in ['arm_fir','tanh','FatstackCore','LimiterIsland','softClip','process']):calls.append({'owner':owner,'instruction':line.strip()})
 hashes={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [lib,p/'src/Fatstack.cpp',p/'src/LimiterIsland.h',p/'src/FatstackCore.h'] if f.exists()}
 rows.append({'candidate':name,'binary':str(lib),'hashes':hashes,'relevant_symbols':[s for s in symbols if any(x in s for x in ['FatstackCore','LimiterIsland','softClip','tanh','arm_fir'])],'call_sites':calls,'raw_disassembly_sha256':hashlib.sha256(r.stdout.encode()).hexdigest()})
report={'worker_id':'094','question':'Core/resampling/tanh operation attribution and compiled boundaries','kind':'audit','status':'completed','method':'Actual existing native ARM64 Mach-O disassembly using DSP Lab run_case; static call-site inspection, no execution/timing/SDK invocation. Five full-wrapper artifacts inspected.','commands':[['/private/tmp/fatstack-1.3-release-venv/bin/python',str(Path(__file__).resolve())],['/usr/bin/otool','-tvV','<each recorded binary>']],'input_hashes':{},'scalar_results':rows,'limits':['Static sites are not dynamic operation counts or CPU shares. Inlining, tail calls and branch eligibility affect attribution.','No performance projection, quality test, hardware execution, source mutation or new candidate.','Binaries include legacy full-core and modern limiter-only branches; image-wide tanh presence does not imply adaptive-path tanh use.'],'conclusion':'See compiled call-site records; dynamic weighting and whole-callback CPU remain unmeasured.'}
Path(__file__).with_name('result.json').write_text(json.dumps(report,indent=2)+'\n')
for r in rows:
 print(r['candidate'],len(r['call_sites']))
 for c in r['call_sites']:
  print(c['owner'],c['instruction'])
