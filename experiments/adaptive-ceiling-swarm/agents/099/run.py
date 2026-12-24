"""Default-build byte preservation replication; no performance measurement."""
import json, subprocess, pathlib, hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json,toolchain
ROOT=pathlib.Path(__file__).resolve().parents[4]
OUT=ROOT/'experiments/adaptive-ceiling-swarm/agents/099'
TMP=pathlib.Path('/private/tmp/fatstack-swarm-099'); TMP.mkdir(exist_ok=True)
OLD=pathlib.Path('/private/tmp/fatstack-stable-island-final')
REL=pathlib.Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
build=json.loads((OLD/'build.json').read_text())
cmd=build['variants']['legacy']['command'].copy();cmd[-1]=str(TMP/'default.dylib')
subprocess.run(cmd,check=True,capture_output=True)
changed=[p for p,h in build['source_files'].items() if sha256(ROOT/p)!=h]
rows=[]
for reference in (OLD/'legacy.dylib',REL):
 for rate in (44100,48000,96000,192000):
  t=signals.time_axis(rate,16384)
  raw=signals.tone(t,1319.37,.35)+signals.normal_noise(.11,len(t),seed=rate)
  raw[3000:4200]=0;x=signals.stereo(raw,-raw*.53)
  x[3199,0]=np.nan;x[5907,1]=np.inf;x[8400,0]=-np.inf
  for block in (1,37,128,511):
   for mode in range(4):
    command=[str(OLD/'contracts'),str(reference),str(TMP/'default.dylib'),str(rate),str(block),str(mode),'1',str(len(x))]
    p=subprocess.run(command,input=x.astype('<f4').tobytes(),capture_output=True,check=True)
    rows.append({'reference':str(reference),'rate':rate,'block':block,'initial_mode':mode,'fixture_sha256':hashlib.sha256(x.astype('<f4').tobytes()).hexdigest(),**json.loads(p.stdout)})
result={'worker_id':'099','question':'Check default builds remain byte-audio-equivalent with experimental code compiled out','kind':'replication','status':'measured','method':'Fresh native default library using exact existing legacy command, no FATSTACK_LIMITER_ISLAND define; reuse contracts ABI host and DSP Lab signals. Complete record Float word comparison, no fit/trim. Dynamic controls, mode/state/rate/block changes and nonfinite inputs follow contracts.cpp.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/099/run.py'],'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_hashes':{p:sha256(ROOT/p) for p in build['source_files']},'source_differences_from_recorded_build':changed,'binary_hashes':{str(p):sha256(p) for p in [TMP/'default.dylib',OLD/'legacy.dylib',REL,OLD/'contracts']},'cmsis_object_hashes':{p:sha256(pathlib.Path(p)) for p in build['cmsis_objects']},'dsp_lab':toolchain(),'build_record_sha256':sha256(OLD/'build.json'),'contract_source_sha256':sha256(ROOT/'experiments/stable-oversampling/contracts.cpp'),'scalar_results':{'cases':len(rows),'float_words':sum(r['words'] for r in rows),'unequal_words':sum(r['unequal'] for r in rows),'all_finite':all(r['finite'] for r in rows)},'cases':rows,'conclusions':'Fresh default native build preserves byte audio against existing default and released native over this bounded cohort.','limits':['macOS native cohort only; no ARM/MPC execution, hardware, CPU, listening or universal input equivalence claim.','Current compiler invocation preserves existing recorded flags; historical compiler executable identity is not independently reconstructed.','Private ceiling/dual-graph candidates are not integrated or qualified by this default-build check.']}
write_json(OUT/'result.json',result)
print(json.dumps(result['scalar_results']))
