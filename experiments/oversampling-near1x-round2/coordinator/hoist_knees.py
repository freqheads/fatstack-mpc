"""Private Fatstack phase-control reuse; no resampling or curve changes/clocks."""
import difflib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('/private/tmp/fatstack-r2-knee-hoist')
BASE = Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau')
shutil.copytree(BASE/'src', OUT/'src', dirs_exist_ok=True)
header = OUT/'src/LimiterIsland.h'
old = header.read_text()
start = old.index('        void render(')
channel = old.index('            for(int c=0;c<2;++c){', start)
setup = '''            // Both channels use the same knee timeline. Keep the original
            // double expression for ramps; finite positive constants cast exactly.
            const float firstKnee=history[(start-16)&127].knee;
            bool constantKnee=!linearOnly&&firstKnee>0.f&&std::isfinite(firstKnee);
            if(constantKnee)for(int n=1;n<=count;++n)
                if(history[(start+std::uint64_t(n)-16)&127].knee!=firstKnee){constantKnee=false;break;}
            std::array<float,512> phaseKnees;
            if(!linearOnly&&!constantKnee)for(int n=0;n<count;++n){
                const auto t=start+std::uint64_t(n);
                const auto& a=history[(t-16)&127];const auto& b=history[(t-15)&127];
                for(int phase=0;phase<factor;++phase)
                    phaseKnees[n*factor+phase]=float(double(a.knee)+(double(b.knee)-a.knee)*double(phase)/factor);
            }
'''
text = old[:channel]+setup+old[channel:]
begin = text.index('                for(int n=0;n<count;++n){const auto t=', channel)
end = text.index('                down[c].process', begin)
text = text[:begin]+'''                if(constantKnee){
                    for(int p=0;p<count*factor;++p)
                        hi[p]=dsp_lab::runtime::softClipWithTanh(hi[p],firstKnee,fatstackIslandTanhTable);
                }else{
                    for(int p=0;p<count*factor;++p)
                        hi[p]=dsp_lab::runtime::softClipWithTanh(hi[p],phaseKnees[p],fatstackIslandTanhTable);
                }
'''+text[end:]
header.write_text(text)
(HERE/'knee-hoist.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),
    fromfile='a/composed-cmsis-lut-plateau/LimiterIsland.h',tofile='b/knee-hoist/LimiterIsland.h')))
parent = next(row for row in json.loads((HERE/'results/composed-quality.json').read_text())['cases']
              if row['name']=='cmsis-lut-plateau')
build = [v.replace(str(BASE)+'/',str(OUT)+'/') for v in parent['build_command']]
subprocess.run(build,check=True,capture_output=True)
sdk_test=OUT/'sdk-test.cpp'
sdk_test.write_text((BASE/'sdk-test.cpp').read_text().replace(str(BASE)+'/src',str(OUT)+'/src'))
sdk_build=[v.replace(str(BASE)+'/',str(OUT)+'/') for v in parent['sdk_build']]
subprocess.run(sdk_build,check=True,capture_output=True)
sdk=subprocess.run([str(OUT/'test')],check=True,capture_output=True,text=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
spec=importlib.util.spec_from_file_location('recipe002',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
cases=[(rate,block,workload,'8x',workload in ('busy_transients','quiet_to_hot'))
       for rate in (44100,48000,96000,192000) for block in (37,511)
       for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake')]
cases += [(48000,37,w,f,True) for w in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake') for f in ('2x','4x')]
cases += [(48000,1,w,'8x',True) for w in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake')]
for rate,block,workload,factor,events in cases:
    x,controls=recipe.workload(workload,rate)
    reference,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib'),
                             x,rate,block,controls,factor,events)
    y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),
                         x,rate,block,controls,factor,events)
    score=study.score(reference,y,rate)
    rows.append({'rate':rate,'block':block,'workload':workload,'factor':factor,'events':events,'metrics':score,'trace':trace,
                 'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest()})
    write_json(HERE/'results/knee-hoist-quality.json',{'status':'running','cases':rows})
write_json(HERE/'results/knee-hoist-quality.json',{
    'status':'complete','method':'Exact constant-knee broadcast; original variable Float phase expression computed once for both channels',
    'candidate':str(OUT/'auto.dylib'),'parent':str(BASE/'auto.dylib'),'commands':[build,sdk_build],
    'sdk':json.loads(sdk.stdout),'sdk_stderr':sdk.stderr,
    'hashes':{'header':sha256(header),'binary':sha256(OUT/'auto.dylib'),'recipe':sha256(Path(__file__))},
    'cases':rows,'exact_cases':sum(r['metrics']['unequal_float_words']==0 for r in rows),
    'word_mismatches':sum(r['metrics']['unequal_float_words'] for r in rows),
    'limits':['No CPU timing or hardware/listening claim. Additional phase-control scratch is512Floats on stack.',
              'Native strict contraction-off; global FP settings unchanged; no universal compiler/fenv claim.',
              'Current049 ceiling-change discontinuity policy remains a separate qualification gap.']})
print('Exact cases',sum(r['metrics']['unequal_float_words']==0 for r in rows),'/',len(rows),flush=True)
