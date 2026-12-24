"""Task095 bounded Float/provenance/fitting audit; no production mutation."""
from pathlib import Path
import sys, json, inspect, hashlib
import numpy as np
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
from dsp_lab.waveform import compare
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256
import dsp_lab.metrics as metrics
base=Path('/private/tmp/fatstack-stable-island-final')
x=study.fixture('mid_sine',48000,.6)
x=x.astype('f8')+np.where(x!=0,1e-12,0)
args=SimpleNamespace(output=base,plugin=base/'island.dylib')
y,_=study.render(args,x,48000,37,[30,20,-6],'8x')
z,_=study.render(args,x.astype('<f4'),48000,37,[30,20,-6],'8x')
assert np.array_equal(y.view('u4'),z.view('u4'))
auto=SimpleNamespace(output=base,plugin=base/'auto.dylib')
a,_=study.render(auto,x,48000,37,[30,20,-6],'8x')
raw=study.score(y,a,48000)
wide=compare(y.astype('f8'),a.astype('f8'),48000)
# Deliberate fitting demonstration, not a candidate quality score.
test=np.zeros((2048,2),dtype='f4');test[1024]=[.5,-.25]
delayed=np.roll(test,1,axis=0);scaled=test*2
before_delay=compare(test,delayed,48000)
after_delay=compare(test,delayed,48000,offset=1)
before_gain=compare(test,scaled,48000)
after_gain=compare(test,scaled*.5,48000)
assert before_delay['residual_rms_dbfs']>-70 and after_delay['residual_rms_dbfs']==-240
assert before_gain['residual_rms_dbfs']>-70 and after_gain['residual_rms_dbfs']==-240
report=json.loads((ROOT/'experiments/stable-oversampling/results/auto-quality.json').read_text())
rows=report['cases']
paths=[Path(study.__file__),Path(inspect.getfile(compare)),Path(inspect.getfile(render_float32)),Path(inspect.getfile(metrics)),ROOT/'experiments/stable-oversampling/auto_quality.py',ROOT/'experiments/stable-oversampling/auto_host.cpp',base/'host',base/'auto.dylib',base/'island.dylib']
r={'worker_id':'095','question':'Audit Float rounding/normalization and effect of alignment fitting on claimed results','kind':'audit','status':'measured','method':'Inspected installed shared metrics and actual host adapters; rendered identical Float wire input from float64/float32 fixtures; measured current auto vs fixed8x; separately demonstrated fitting on synthetic diagnostic impulses. Recomputed archived aggregate scalars.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/095/audit.py'],'hashes':{str(p):sha256(p) for p in paths},'scalar_results':{'fixture_dtype':str(x.dtype),'wire_dtype':'<f4','fixture_hash':hashlib.sha256(x.tobytes()).hexdigest(),'wire_input_hash':hashlib.sha256(x.astype('<f4').tobytes()).hexdigest(),'wire_equivalent_output_unequal_words':int(np.count_nonzero(y.view('u4')!=z.view('u4'))),'actual_render_frames':len(y),'actual_auto_vs_fixed8x_raw':raw,'float64_accumulated_residual_dbfs':wide['residual_rms_dbfs'],'archived_cases':len(rows),'archived_passes':sum(v['metrics']['screen_pass'] for v in rows),'archived_worst_raw_rms_dbfs':max(v['metrics']['residual_rms_dbfs'] for v in rows),'archived_worst_raw_peak_dbfs':max(v['metrics']['residual_peak_dbfs'] for v in rows),'delay_demo_raw_dbfs':before_delay['residual_rms_dbfs'],'delay_demo_explicit_offset1_dbfs':after_delay['residual_rms_dbfs'],'gain_demo_raw_dbfs':before_gain['residual_rms_dbfs'],'gain_demo_explicit_half_gain_dbfs':after_gain['residual_rms_dbfs']},'conclusions':['Primary stable score uses default zero offset and no normalization, gain or delay fitting; startup/tails retained.','Host intentionally rounds to Float32 once at wire boundary; raw Float outputs are not renormalized. Standard fixture uses Float32 stereo already. Deliberately promoted/perturbed float64 fixture demonstrates distinct source/wire hashes with identical actual Float input/output; retain wire hashes when source dtype differs.','Shared compare retains Float32 subtraction/energy/RMS when Float inputs supplied; Fatstack peak and worst10ms residual paths explicitly promote to Float64. Extremely tiny squared values can underflow in Float32; dB amplitude floor is -240 dBFS.','Separate fitting demos erase deliberate errors and must never replace raw complete-record scores.'],'limits':['One0.6-second actual native48kHz/37-frame diagnostic; not a full cohort rerun or CPU/hardware/listening qualification.','Archived aggregate agreement audits existing scalar report only, not recapture of all186 cases.','No source or metric changes proposed; general metric precision policy requires explicit historical compatibility review.']}
Path(__file__).with_name('result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r['scalar_results'],indent=2))
