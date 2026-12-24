import sys,json,shutil,subprocess,datetime,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];BASE=Path('/private/tmp/fatstack-r3-post-balanced');STAGE=Path('/private/tmp/fatstack-r4-004')
assert not STAGE.exists();STAGE.mkdir();shutil.copytree(BASE/'src',STAGE/'src');shutil.copytree(BASE/'dsp-lab',STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','build','dist','*.egg-info','__pycache__'))
proposal=HERE/'private-dsp-lab';proposal.mkdir(exist_ok=True)
h='''#pragma once
#include <cstddef>
namespace dsp_lab { namespace runtime {
// Nonowning prepared planar sink; caller retains buffers through unbind.
template<class Sample, std::size_t Channels> class PlanarOutputView {
 Sample* pointers[Channels]{}; std::size_t frames=0;
public:
 bool bind(Sample* const* p,std::size_t n) noexcept {clear();if(!p||!n)return false;for(std::size_t c=0;c<Channels;++c)if(!p[c])return false;for(std::size_t c=0;c<Channels;++c)pointers[c]=p[c];frames=n;return true;}
 void clear() noexcept {for(auto& p:pointers)p=nullptr;frames=0;}
 bool valid()const noexcept{return frames!=0;}
 Sample* channel(std::size_t c)const noexcept{return pointers[c];}
 std::size_t capacity()const noexcept{return frames;}
};
}}
'''
(proposal/'runtime_planar_output_view.hpp').write_text(h);(STAGE/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_planar_output_view.hpp').write_text(h)
p=STAGE/'src/LimiterIsland.h';s=p.read_text();s=s.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_planar_output_view.hpp>');s=s.replace('std::array<std::vector<float>,2> output;','std::array<std::vector<float>,2> output;\n    dsp_lab::runtime::PlanarOutputView<float,2> offOutput;')
s=s.replace('void begin(int selected){','void bindOffOutput(float*const* destination,int count){if(ceiling==0)offOutput.bind(destination,std::size_t(count));else offOutput.clear();}\n    void begin(int selected){')
s=s.replace('void copy(float*const* destination,int count)const {for','void copy(float*const* destination,int count)const {if(offOutput.valid())return;for')
s=s.replace('output[c][std::size_t(writeOffset+n)]=remaining?', '(offOutput.valid()?offOutput.channel(std::size_t(c)):output[c].data())[std::size_t(writeOffset+n)]=remaining?')
p.write_text(s)
p=STAGE/'src/Fatstack.cpp';s=p.read_text().replace('island.begin(desired);','island.begin(desired);island.bindOffOutput(mainOutput,count);');p.write_text(s)
cmds=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())['commands'];original=[c for c in cmds if '-dynamiclib' in c and c[-1].endswith('/adaptive.dylib')][0]
lock=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),objective='Off direct sink avoids final planar copy; retain all history, arithmetic and transition logic.',rates=[8000,44100,48000,96000],blocks=[1,37,128,511],workloads=['quiet_bass','busy_transients','quiet_to_hot','silence_wake'],factors=['1x'],events=True,policies=['off','sdkdefault'],sources={str(p.relative_to(STAGE)):sha256(p)for p in STAGE.rglob('*')if p.is_file()},limits='No new fidelity claim; same factor preservation only. No CPU clocks. Vendor objects retained; SDKdefault wrapper only.')
write_json(HERE/'LOCK.json',lock)
r=dict(status='running',commands=[],cases=[],failures=[],lock_sha256=sha256(HERE/'LOCK.json'))
try:
 for policy in lock['policies']:
  cmd=[v.replace(str(BASE),str(STAGE))for v in original]
  if policy=='sdkdefault':cmd=[v for v in cmd if v not in ['-ffp-contract=off','-fno-fast-math']]
  cmd[-1]=str(STAGE/(policy+'.dylib'));q=subprocess.run(cmd,capture_output=True,text=True);r['commands'].append(dict(argv=cmd,exit=q.returncode,stderr=q.stderr));assert q.returncode==0,q.stderr
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 for rate in lock['rates']:
  for name in lock['workloads']:
   x,controls=recipe.workload(name,rate)
   # Complete original fixture kept; no slicing or selected-sample omissions.
   for block in lock['blocks']:
    for policy in lock['policies']:
     ys=[]
     for plugin in [Path('/private/tmp/fatstack-r4-001')/policy/'adaptive.dylib',STAGE/(policy+'.dylib')]:
      y,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,rate,block,controls,'1x',True);ys.append(y)
     score=study.score(*ys,rate);row=dict(rate=rate,block=block,workload=name,policy=policy,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),output_hashes=[hashlib.sha256(y.tobytes()).hexdigest()for y in ys],score=score);r['cases'].append(row)
     if score['unequal_float_words']:r['failures'].append(row)
 r.update(status='complete',summary=dict(comparisons=len(r['cases']),exact=sum(c['score']['unequal_float_words']==0 for c in r['cases']),avoided_copy_samples_per_frame=2,history_retained=True,performance='Unmeasured; copy count only.'))
finally:write_json(HERE/'result.json',r)
print(r['summary'])
