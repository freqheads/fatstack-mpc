from pathlib import Path
import sys,json,shutil,subprocess,difflib,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
R=Path(__file__).resolve().parents[4]; H=Path(__file__).resolve().parent; O=Path('/private/tmp/fatstack-r3-046'); B=Path('/private/tmp/fatstack-r3-guardband')
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
commands=[];rows=[];counts=[]
base=(B/'src/LimiterIsland.h').read_text()
copy='bool copied=linearOnly?fused[1].copySignalStateFrom(fused[0]):\n                        (up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]));'
assert copy in base
candidate=base.replace('std::uint64_t sharedFrames=0;','std::uint64_t sharedFrames=0;bool rightDeferred=false;').replace('equalSinceReset=true;sharedFrames=0;','equalSinceReset=true;sharedFrames=0;rightDeferred=false;')
marker='            for(int c=0;c<2;++c){\n                if(c==1 && equalSinceReset)'
candidate=candidate.replace(marker,'''            // Restore owned state before either channel consumes divergent input.
            if(!equalSinceReset && rightDeferred){
                bool copied=linearOnly?fused[1].copySignalStateFrom(fused[0]):
                    (up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]));
                if(!copied)std::abort();
                ++physicalCopies;rightDeferred=false;
            }
'''+marker)
candidate=candidate.replace(copy,'bool copied=true;rightDeferred=true;')
parent=json.loads((R/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json').read_text());bc=next(c for c in parent['commands'] if str(B/'adaptive.dylib') in c)
for label,text in [('baseline',base.replace(copy,'++physicalCopies;'+copy)),('candidate',candidate),('negative',base.replace(copy,'bool copied=true;'))]:
 stage=O/label;shutil.copytree(B/'src',stage/'src',dirs_exist_ok=True)
 text=text.replace('#include <cstring>','#include <cstring>\n#include <cstdlib>\ninline unsigned long long physicalCopies=0;').replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
 (stage/'src/LimiterIsland.h').write_text(text)
 cmd=[v.replace(str(B),str(stage)) for v in bc];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
# Real compiled Path exercises all three factors, linear/nonlinear, reset, delayed divergence,
# signed-zero divergence, variable spans and knee interpolation. No DSP substitute.
harness=r'''
#include "src/Fatstack.cpp"
#include <fstream>
#include <iostream>
int main(int argc,char**argv){
 std::ofstream out(argv[1],std::ios::binary);unsigned long long shared=0;
 for(int f:{2,4,8})for(bool linear:{false,true})for(int witness=0;witness<4;++witness){
  FatstackLimiterIsland::Path p;p.linearOnly=linear;p.configure(f);p.reset();
  std::array<FatstackLimiterIsland::Frame,128> h{};
  for(int n=0;n<2048;){int count=std::min(1+(n*17+36)%64,2048-n);
   for(int j=0;j<count;++j){int t=n+j;double l=.31*std::sin(t*.143)+.17*std::cos(t*.317),r=l;
    if(witness==0&&t>=877)r+=.19;
    if(witness==1&&t>=501&&t<503){l=0.;r=-0.;}
    if(witness==2&&t>=1333)r=-.6*l;
    auto&v=h[t&127];v.input[0]=l;v.input[1]=r;v.knee=float(.91+.07*std::sin(t*.007));
   }
   p.render(h,n,count);for(int j=0;j<count;++j)for(int c=0;c<2;++c)out.write(reinterpret_cast<char*>(&p.output[c][j]),4);
   n+=count;
   if(n>1600&&n-count<=1600){shared+=p.sharedFrames;p.reset();}
  }shared+=p.sharedFrames;
 }
 std::cout<<"{\"physical_copies\":"<<physicalCopies<<",\"shared_frames\":"<<shared<<"}";
}
'''
for label in ['baseline','candidate','negative']:
 stage=O/label;(stage/'harness.cpp').write_text(harness)
 cmd=[v.replace(str(B),str(stage)) for v in bc];cmd=[v for v in cmd if v not in ['-shared','-dynamiclib']];cmd[cmd.index(str(stage/'src/Fatstack.cpp'))]=str(stage/'harness.cpp');cmd[-1]=str(stage/'harness');commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
 run=[str(stage/'harness'),str(stage/'path.f32')];commands.append(run);counts.append(dict(label=label,**json.loads(subprocess.check_output(run))))
for label in ['candidate','negative']:
 a=np.fromfile(O/'baseline/path.f32',dtype='<u4');b=np.fromfile(O/label/'path.f32',dtype='<u4');rows.append(dict(scope='actual_path',candidate=label,words=len(a),unequal_words=int(np.count_nonzero(a!=b))))
for case,pos,amp in [('midfade_early',12031,.00015),('midfade_late',12441,.00015),('unequal_attack',12247,1.3),('rejoin_then_attack',14563,1.3),('right_only_attack',12619,1.8),('antiphase',12031,.00015),('hot_mono_then_unequal',3657,1.5),('signed_zero',12031,0)]:
 t=np.arange(19237)/48000;wave=.0001*np.sin(2*np.pi*113*t)+.00002*np.sin(2*np.pi*791*t);x=np.column_stack([wave,wave]).astype('<f4')
 if case=='hot_mono_then_unequal':x*=8000
 if case=='antiphase':x[:,1]=-x[:,0]
 elif case=='signed_zero':x[pos:pos+39,0]=0.;x[pos:pos+39,1]=-0.
 elif case=='rejoin_then_attack':x[1703:1811,1]*=-.7;x[pos:pos+39,1]+=amp
 else:x[pos:pos+39,1]+=amp
 x[17000:]=0
 for block in [37,128]:
  for factor in ['4x','8x']:
   ys={label:study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=O/label/'adaptive.dylib'),x,48000,block,[0,0,0],factor,False)[0] for label in ['baseline','candidate','negative']}
   for label in ['candidate','negative']:
    rows.append(dict(scope='actual_sdk',case=case,block=block,factor=factor,candidate=label,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),unequal_words=int(np.count_nonzero(ys[label].view('u4')!=ys['baseline'].view('u4'))),metrics=study.score(ys['baseline'],ys[label],48000)))
(H/'candidate.patch').write_text(''.join(difflib.unified_diff(base.splitlines(True),candidate.replace('++physicalCopies;','').splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
fail=[r for r in rows if r['candidate']=='candidate' and r['unequal_words']]
write_json(H/'result.json',dict(worker_id='046',question='Exact mono right state copy on first divergence before left advancement',kind='actual_sdk_and_kernel_state_experiment',status='failed' if fail else 'tested_exact_on_bounded_corpus',method='Private guardband source uses existing shared copySignalStateFrom API. On shared blocks retain left owned state and mark right deferred. On first bitwise float input divergence copy left to right before either advances, then process independently. Reset clears deferred flag. Negative omits copy as in prior075. Native compiler settings unchanged.',commands=commands,hashes={str(p):sha256(p) for p in [Path(__file__),B/'src/LimiterIsland.h',*O.glob('*/src/LimiterIsland.h'),*O.glob('*/adaptive.dylib'),*O.glob('*/harness'),*O.glob('*/path.f32'),*Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')]},scalar_metrics=dict(candidate_cases=sum(r['candidate']=='candidate' for r in rows),candidate_failed_cases=len(fail),negative_failed_cases=sum(r['candidate']=='negative' and r['unequal_words']>0 for r in rows)),physical_copy_counts=counts,cases=rows,failures=fail,conclusion='Copy-on-divergence is byte-exact only within recorded complete SDK and Path corpus; inspect counts for physical-copy reduction. No speed claim.',limitations=['Native macOS only; no CPU timing, MPC, hardware or listening evidence.','No floating exception/trap equivalence established.','Copy failure is fatal in this bounded configured-path prototype; generic APIs return false on incompatible configuration, which is not expected after matching configure.','Path tests cover reset and signedzero; SDK witness targets fade period but remaining fade counter not independently traced.','Plugin-specific routing only, no new reusable generic API required; shared existing APIs used unchanged.'],artifact=str(H/'run.py')))
print(json.dumps(dict(failures=len(fail),counts=counts,rows=len(rows))))
