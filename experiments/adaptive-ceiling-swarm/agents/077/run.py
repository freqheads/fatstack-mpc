from pathlib import Path
import sys,subprocess,os,json,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent;TMP=Path('/private/tmp/fatstack-swarm-077');TMP.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
original=ROOT/'experiments/adaptive-oversampling/host.cpp'
src=original.read_text().replace('#include "mpc_vst2_abi.h"','#include "'+str(Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework/mpc_vst2_abi.h'))+'"\n#include <cstdlib>')
src=src.replace('e->setParameter(e,6,1);','e->setParameter(e,6,std::stof(std::getenv("PROBE_MIX")));')
src=src.replace('if(policy==7&&cursor>=std::size_t(rate*3/4))select(2);','if(policy==7&&cursor>=12288)select(0);')
(TMP/'host.cpp').write_text(src)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),str(TMP/'host.cpp'),'-o',str(TMP/'host')]
subprocess.run(cmd,check=True)
lib=Path('/private/tmp/fatstack-stable-island-final/island.dylib');N=24576;rate=48000;t=signals.time_axis(rate,N);rows=[]
# Entire record is scored, including startup, actual switch, final silence and filter tails.
for hz in (375,18000,22500):
 x=signals.tone(t,hz,.003);x[:2048]=0;x[22528:]=0;x=signals.stereo(x,-.79*x).astype(np.float32)
 for mix in (0.,.5,1.):
  os.environ['PROBE_MIX']=str(mix);out={};traces={}
  for label,policy in [('fixed1',0),('fixed8',3),('down8to1',7)]:
   trace=TMP/'trace.json';args=[str(TMP/'host'),'render',str(lib),str(rate),'128','0','0','0',str(policy),'0',str(N),'1',str(trace)]
   out[label]=render_float32(args,x);traces[label]=json.loads(trace.read_text())
  sl=slice(18432,22528);idx=np.arange(18432,22528);carrier=np.exp(-2j*np.pi*hz*idx/rate)
  ratios={}
  for label in ('fixed1','down8to1'):
   z=np.dot(out[label][sl,0].astype(float),carrier)/np.dot(out['fixed8'][sl,0].astype(float),carrier)
   ratios[label]={'relative8_gain_db':float(20*np.log10(abs(z))),'relative8_phase_radians':float(np.angle(z))}
  rows.append({'hz':hz,'mix':mix,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'outputs_sha256':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in out.items()},'whole_down_vs_fixed8':study.score(out['fixed8'],out['down8to1'],rate),'whole_fixed1_vs_fixed8':study.score(out['fixed8'],out['fixed1'],rate),'settled_secondary':ratios,'trace':traces})
report=dict(worker_id='077',question='Actual factor1 downshift bandwidth/phase/drywet counterexamples',kind='replication',status='measured',method={'rate':rate,'block':128,'frames':N,'controls_fat_color_gain':[0,0,0],'amplitude':.003,'change_frame':12288,'mix_normalized':[0,.5,1],'primary':'Whole original stereo Float record including startup, switch and tails; no gain/delay fit. Manual limiter-island native wrapper, actual parameter4 change from8x to1x.','secondary':'Fixed settled18432:22528 tone projection only; ratios descriptive, no score correction.'},commands=['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(HERE/'run.py')],build_command=cmd,source_hashes={'recipe':sha256(Path(__file__)),'original_host':sha256(original),'staged_host':sha256(TMP/'host.cpp'),'LimiterIsland':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h')},binary_hashes={str(lib):sha256(lib),str(TMP/'host'):sha256(TMP/'host')},reused_evidence=['006 low-level bandwidth counterexample','009 declared32frame latency/common-phase distinction','016 curvature-bound limitation','014 fused linear-filter context','050 SDK dual-graph state evidence; no new state qualification here'],results=rows,conclusions=['A real8x-to1x switch can change bandwidth even below clipping; matched latency and phase do not imply transparent response.','Dry/wet mixing changes magnitude of the counterexample; dry-only is an explicit control.','An actual1x decision must bound omitted FIR response plus output/mix controls; no-clipping alone is insufficient.'],limits=['Native macOS only; no CPU timings, hardware execution, music or listening.','Single rate/block, three synthetic tones, one low level/control setting; not universal safety validation.','Current limiter-only topology; not released full-core8x.','Worker016 analytic bound not implemented as a controller here.','No new SDK state migration test;050 evidence is reused and scoped separately.'])
report['summary']={'cases':len(rows),'screen_failures':sum(not r['whole_down_vs_fixed8']['screen_pass'] for r in rows),'dry_only_unequal_words':sum(r['whole_down_vs_fixed8']['unequal_float_words'] for r in rows if r['mix']==0),'22500hz_wet_gain_jump_db':next(r['settled_secondary']['down8to1']['relative8_gain_db'] for r in rows if r['hz']==22500 and r['mix']==1),'22500hz_half_mix_gain_jump_db':next(r['settled_secondary']['down8to1']['relative8_gain_db'] for r in rows if r['hz']==22500 and r['mix']==.5)}
write_json(HERE/'result.json',report)
print(json.dumps([{'hz':r['hz'],'mix':r['mix'],'pass':r['whole_down_vs_fixed8']['screen_pass'],'gain_db':r['settled_secondary']['down8to1']['relative8_gain_db'],'phase':r['settled_secondary']['down8to1']['relative8_phase_radians'],'rms':r['whole_down_vs_fixed8']['residual_rms_dbfs']} for r in rows],indent=2))
