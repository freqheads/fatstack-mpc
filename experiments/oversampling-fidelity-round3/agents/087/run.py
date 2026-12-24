from pathlib import Path
import json,sys,subprocess,shutil,os,hashlib,difflib
import numpy as np
P=Path(__file__).resolve().parent; R=P.parents[3]; W=Path('/private/tmp/fatstack-r3-087'); B=Path('/private/tmp/fatstack-r3-balanced')
from dsp_lab.provenance import sha256,write_json
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
if not (W/'src').exists():shutil.copytree(B/'src',W/'src')
if not (W/'dsp-lab').exists():shutil.copytree(B/'dsp-lab',W/'dsp-lab',ignore=shutil.ignore_patterns('__pycache__','.git','build','*.egg-info'))
# Generic explicit-record diagnostic sink. Caller controls path and schema.
h=W/'dsp-lab/src/dsp_lab/include/dsp_lab/diagnostic_record087.hpp'
h.write_text('''#pragma once
#include <cstdio>
#include <initializer_list>
namespace dsp_lab { namespace diagnostic087 {
inline void record(std::FILE* sink,std::initializer_list<double> values){if(sink)std::fwrite(values.begin(),sizeof(double),values.size(),sink);}
}}
''')
(W/'dsp-lab/DIAGNOSTIC087.md').write_text('Private diagnostic proposal: record(FILE*, initializer_list<double>) writes supplied native doubles verbatim in supplied order. Caller owns stream/lifetime/schema/errors; null sink is ignored; no state/reset/latency guarantees, no audio-thread safety or timing suitability. Used only for disposable offline tracing. No DSP arithmetic changes.\n')
p=W/'src/LimiterIsland.h'; original=(B/'src/LimiterIsland.h').read_text();s=original.replace('#pragma once','#pragma once\n#include <dsp_lab/diagnostic_record087.hpp>\n#include <cstdlib>\ninline std::FILE* trace087(){static auto f=[](){auto p=std::getenv("TRACE087");return p?std::fopen(p,"wb"):nullptr;}();return f;}')
needle='        static_cast<FatstackLimiterIsland*>(state)->capture(left,right,knees,legacyL,legacyR,gains,active,post,count);'
s=s.replace(needle,'''        auto self=static_cast<FatstackLimiterIsland*>(state);
        for(int n=0;n<count;++n)dsp_lab::diagnostic087::record(trace087(),{0.,double(self->cursor+n),left[n],right[n],double(knees[n]),gains[n],double(active),double(post)});
'''+needle)
needle='                down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));'
s=s.replace(needle,needle+'''\n                for(int n=0;n<count;++n)dsp_lab::diagnostic087::record(trace087(),{1.,double(start+n),double(factor),double(c),double(output[c][n]),double(count),double(start),0.});''')
p.write_text(s);(P/'instrumentation.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
commands=[]
for c in json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands']:
 if '-dynamiclib' not in c or c[-1].endswith('default.dylib'):continue
 cmd=[v.replace(str(B),str(W)) for v in c];commands.append(cmd);t=subprocess.run(cmd,capture_output=True,text=True);(W/(Path(cmd[-1]).stem+'.build.log')).write_text(t.stdout+t.stderr);t.check_returncode()
inputs=np.load('/private/tmp/fatstack-r3-079/inputs.npz');frozen=np.load('/private/tmp/fatstack-r3-079/records.npz')
rows=[];raw={};traces={};failures=[]
for fixture in ['positive_hot','negative_hot','near_nyquist_hot']:
 for mode in ['fixed','adaptive']:
  for factor in ['1x','2x','4x','8x']:
   for block in [37,128]:
    key=f'48000_{fixture}_balanced_{mode}_{factor}_{block}';out=W/(key+'.trace');os.environ['TRACE087']=str(out)
    from types import SimpleNamespace
    y,meta=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=W/(mode+'.dylib')),inputs[fixture],48000,block,[0,0,-6],factor)
    bad=np.argwhere(y.view('u4')!=frozen[key].view('u4')); row=dict(key=key,preservation_unequal_words=len(bad),audio_sha256=hashlib.sha256(y.tobytes()).hexdigest(),original_audio_sha256=hashlib.sha256(frozen[key].tobytes()).hexdigest(),trace_path=str(out),trace_sha256=sha256(out),host_metadata=meta)
    rows.append(row);raw[key]=y
    if len(bad):failures.append(row);continue
    t=np.fromfile(out,dtype='f8').reshape(-1,8);traces[fixture,mode,factor,block]=t
np.savez(W/'audio.npz',**raw)
write_json(W/'preservation.json',dict(rows=rows,failures=failures))
assert not failures,'Instrumentation failed preservation; do not interpret traces'
# Compare actual observer records by absolute frame; Path records may include replay.
comparisons=[]
for fixture in ['positive_hot','negative_hot','near_nyquist_hot']:
 for mode in ['fixed','adaptive']:
  for factor in ['1x','2x','4x','8x']:
   pair=[traces[fixture,mode,factor,b] for b in [37,128]];obs=[t[t[:,0]==0][:,1:]for t in pair]
   assert all(len(o)==16384 for o in obs)
   a,b=obs;bad=np.argwhere(a.view('u8')!=b.view('u8'));cols=['frame','left','right','knee','gain','active','post']
   detail={}
   for j,col in enumerate(cols):
    indices=np.flatnonzero(a[:,j].view('u8')!=b[:,j].view('u8'));detail[col]=dict(unequal_words=len(indices),first_frame=int(indices[0])if len(indices)else None,max_abs=float(abs(a[:,j]-b[:,j]).max()))
   yy=[raw[f'48000_{fixture}_balanced_{mode}_{factor}_{bl}']for bl in [37,128]];sc=study.score(*yy,48000)
   path=[]
   for channel in [0,1]:
    # Last render per frame avoids counting replay as fresh output.
    maps=[{int(z[1]):z[4] for z in t if z[0]==1 and z[2]==int(factor[:-1]) and z[3]==channel}for t in pair]
    frames=sorted(set(maps[0])&set(maps[1]));different=[n for n in frames if maps[0][n]!=maps[1][n]]
    path.append(dict(channel=channel,common_frames=len(frames),first_difference=different[0]if different else None,unequal_values=len(different),peak=max((abs(maps[0][n]-maps[1][n]) for n in frames),default=0)))
   comparisons.append(dict(fixture=fixture,mode=mode,factor=factor,observer=detail,first_observer_values=[a[bad[0,0]].tolist(),b[bad[0,0]].tolist()]if len(bad)else None,path=path,audio=sc))
hashes={str(q):sha256(q)for q in [P/'run.py',P/'instrumentation.patch',Path('/private/tmp/fatstack-r3-079/inputs.npz'),Path('/private/tmp/fatstack-r3-079/records.npz'),W/'audio.npz',W/'preservation.json',* (W/'src').glob('*'),*(W/'dsp-lab/src/dsp_lab/include').rglob('*.hpp'),W/'fixed.dylib',W/'adaptive.dylib']if q.is_file()}
for c in commands:
 for v in c:
  q=Path(v)
  if q.is_file()and q.suffix=='.o':hashes[str(q)]=sha256(q)
result=dict(worker_id='087',question='Localize frozen079 48k signed hot impulse and near-Nyquist callback37/128 failures using preserved private observer/Path traces',kind='causal_diagnostic',status='complete_with_retained_failures',method=dict(rate=48000,fixtures=['positive_hot','negative_hot','near_nyquist_hot'],frames=16384,blocks=[37,128],factors=[1,2,4,8],modes=['fixed','adaptive'],trace_schema=['tag(0 observer;1 Path)','absolute frame','observer:left / Path:factor','observer:right / Path:channel','observer:knee / Path:output','observer:gain / Path:render count','observer:active / Path:render start','observer:post / Path:zero'],first_gate='All48 complete instrumented outputs word-exact to frozen079; interpret traces only after gate',flags='Recorded BALANCED contraction-off/fno-fast-math unchanged',fit='none'),commands=commands,hashes=hashes,scalar_metrics=comparisons,preservation=rows,full_failures=[c for c in comparisons if not c['audio']['screen_pass']],conclusion='Pending bounded analysis; exact observer checkpoints and Path outputs retained.',limitations=['Only three frozen48k fixtures; no44.1k attribution.','Path traces include replay; last per-frame value used only as localization diagnostic.','No CPU, hardware, listening or source fix.','No contraction-on comparison; the failing frozen binaries explicitly disable contraction.'],artifacts=dict(runnable=str(P/'run.py'),private_stage=str(W),preservation=str(W/'preservation.json'),audio=str(W/'audio.npz')))
write_json(P/'result.json',result)
for c in comparisons:print(c['fixture'],c['mode'],c['factor'],{k:v for k,v in c['observer'].items()if v['unequal_words']},c['path'],c['audio']['residual_peak_dbfs'],flush=True)
