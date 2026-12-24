"""Fatstack-specific default-path replication, no clocks or source mutations."""
import json,pathlib,subprocess,shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json,toolchain
ROOT=pathlib.Path(__file__).resolve().parents[4]
OUT=pathlib.Path(__file__).resolve().parent
TMP=pathlib.Path('/private/tmp/fatstack-r2-087');TMP.mkdir(exist_ok=True)
OLD=pathlib.Path('/private/tmp/fatstack-stable-island-final')
REL=pathlib.Path('/private/tmp/fatstack-1.3.0/Fatstack')
build=json.loads((OLD/'build.json').read_text())
stages={'production':ROOT/'mpc-skin/plugins/Fatstack/src','bounded-proxy':pathlib.Path('/private/tmp/fatstack-r2-bounded-proxy/src'),'uniform-clip':pathlib.Path('/private/tmp/fatstack-r2-uniform-clip/src')}
rows=[];commands=[];hashes={};failures=[]
for name,source in stages.items():
 if not source.exists():failures.append({'stage':name,'error':'source unavailable'});continue
 stage=TMP/name/'src';shutil.copytree(source,stage,dirs_exist_ok=True)
 hashes[name]={p.name:sha256(p) for p in stage.iterdir() if p.is_file()}
 lib=TMP/name/'default.dylib';cmd=build['variants']['legacy']['command'].copy()
 idx=next(i for i,v in enumerate(cmd) if v.endswith('/src/Fatstack.cpp'));cmd[idx]=str(stage/'Fatstack.cpp');cmd[-1]=str(lib)
 commands.append(cmd)
 proc=subprocess.run(cmd,capture_output=True,text=True)
 if proc.returncode:failures.append({'stage':name,'build_error':proc.stderr});continue
 hashes[name]['default.dylib']=sha256(lib)
 for rate in (44100,48000,96000,192000):
  t=signals.time_axis(rate,16384);raw=signals.tone(t,1319.37,.35)+signals.normal_noise(.11,len(t),seed=rate);raw[3000:4200]=0
  x=signals.stereo(raw,-raw*.53);x[3199,0]=np.nan;x[5907,1]=np.inf;x[8400,0]=-np.inf
  data=x.astype('<f4').tobytes();ih=__import__('hashlib').sha256(data).hexdigest()
  for block in (1,37,128,511):
   for mode in range(4):
    cmd=[str(OLD/'contracts'),str(REL/'build/native/fatstack.dylib'),str(lib),str(rate),str(block),str(mode),'1',str(len(x))]
    p=subprocess.run(cmd,input=data,capture_output=True)
    if p.returncode:failures.append({'stage':name,'command':cmd,'error':p.stderr.decode()});continue
    rows.append({'stage':name,'rate':rate,'block':block,'mode':mode,'input_sha256':ih,**json.loads(p.stdout)})
# Byte comparison of package-visible resources; README excluded (documentation).
ui=[]
for subtree in ('skins','Content'):
 for p in (ROOT/'mpc-skin/plugins/Fatstack'/subtree).rglob('*'):
  if p.is_file():
   rel=p.relative_to(ROOT/'mpc-skin/plugins/Fatstack');old=REL/rel
   ui.append({'path':str(rel),'current':sha256(p),'released':sha256(old) if old.exists() else None,'exact':old.exists() and sha256(p)==sha256(old)})
p=ROOT/'mpc-skin/plugins/Fatstack/plugin.json';ui.append({'path':'plugin.json','current':sha256(p),'released':sha256(REL/'plugin.json'),'exact':sha256(p)==sha256(REL/'plugin.json')})
result={'worker_id':'087','question':'Default compiled-out production audio and UI/schema remain unchanged after proposed experimental integrations','kind':'replication','status':'measured','method':'Fresh full-wrapper native Apple ARM64 libraries from private copies, legacy build flags with no FATSTACK_LIMITER_ISLAND define. Complete unfitted stereo records via existing contracts ABI host and DSP Lab signals; automation/reset/rate/block/nonfinite cases. Frozen released native baseline. UI/schema byte hashes against frozen release package.','commands':commands,'source_binary_hashes':hashes,'reference_hashes':{str(p):sha256(p) for p in (REL/'build/native/fatstack.dylib',OLD/'contracts',ROOT/'experiments/stable-oversampling/contracts.cpp')},'dsp_lab':toolchain(),'scalar_results':{'cases':len(rows),'float_words':sum(r['words'] for r in rows),'unequal_words':sum(r['unequal'] for r in rows),'finite':all(r['finite'] for r in rows),'ui_files':len(ui),'ui_changed':sum(not r['exact'] for r in ui)},'cases':rows,'ui_hashes':ui,'failures':failures,'conclusion':'See scalar results: exact words, no threshold relaxation. Default-only test; enabled candidates have separate behavior.','limits':['Native Apple ARM64 only; no MPC/SDK/device/hardware/listening/CPU qualification.','Frozen release resource comparison establishes current production UI/schema only; private candidates stage source only and do not carry separate UI copies.','Macro-enabled adaptation and graph lineage are outside this default-only regression.'],'runnable_candidate_path':str(TMP)}
write_json(OUT/'result.json',result);print(json.dumps(result['scalar_results']));print(json.dumps(failures))
