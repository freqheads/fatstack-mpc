"""Fatstack changed residual target: preserve the selected ceiling's LTI path."""
import difflib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=Path('/private/tmp/fatstack-r3-corrected-residual-v2')
BASE=Path('/private/tmp/fatstack-r2-uniform-clip')
REPORT=HERE/'results/corrected-residual.json'
if REPORT.exists() or OUT.exists():raise SystemExit('Fresh report/stage required')
OUT.mkdir()
write_json(HERE/'corrected-residual-plan.json',{
 'hypothesis':'For ceilings4/8 use clipped2x + (g_ceiling-g_2)*input, where g is the actual designed up/down linear impulse response. Keep selected2x unchanged. This removes the rejected delayed-input residual baseline error.',
 'prior_failure':'r2worker002 used delay(input)+D(clip(Uinput)-Uinput), violating actual filtered LTI response; preserve hostile HF witnesses and old-filter fidelity failures.',
 'bounds':'No claim low-factor nonlinear residual approximates ceiling universally. Gate against original samefactor engineering screens, include complete stereo records/startup/tails, no fitting. Independent long-reference improvement is separately required.',
 'scope':'Private actual optimized wrapper composition; no original music, CPU timing, device, production or pin changes. Existing shared CMSIS FIRs only; coefficient/topology design remains Fatstack-specific.',
 'factor_map':{'1x':'base core delayed32','2x':'2x','4x':'2x plus g4-g2','8x':'2x plus g8-g2'},
 'counters':'Existing selected-route counters are NOT physical-factor telemetry. Source explicitly maps nonlinear4/8 to2, with extra65tap base-rate FIR per channel. No work-saving inference from selected counters.'})
try:
 shutil.copytree(BASE/'src',OUT/'src');shutil.copytree(Path('/private/tmp/fatstack-r2-096/dsp-lab'),OUT/'dsp-lab')
 p=OUT/'src/LimiterIsland.h';old=p.read_text();s=old
 s=s.replace('std::array<Kernel,2> down,fused;','std::array<Kernel,2> down,fused,compensation;\n        bool compensate=false;')
 s=s.replace('factor=f;std::vector<double> taps','const int selectedFactor=f; if(!linearOnly && f>2)f=2;\n            factor=f;std::vector<double> taps')
 needle='            for(int c=0;c<2;++c)fused[c].configure(g,64);'
 replacement=needle+'''
            compensate=!linearOnly && selectedFactor!=factor;
            if(compensate){
                const int cf=selectedFactor;std::vector<double> ct(32*cf+1);double sum=0;
                for(std::size_t k=0;k<ct.size();++k){double t=double(k)-double(ct.size()-1)/2;
                    double cut=.46/cf;ct[k]=(t==0?2*cut:std::sin(2*pi*cut*t)/(pi*t))
                       *(.42-.5*std::cos(2*pi*k/(ct.size()-1))+.08*std::cos(4*pi*k/(ct.size()-1)));sum+=ct[k];}
                std::vector<float> cu(ct.size()),cd(ct.size());for(std::size_t k=0;k<ct.size();++k){ct[k]/=sum;cu[k]=float(ct[k]*cf);cd[k]=float(ct[k]);}
                std::vector<float> delta(65);
                for(int n=0;n<65;++n){double sum=0;for(int k=0;k<int(cu.size());++k){int j=n*cf-k;if(j>=0&&j<int(cd.size()))sum+=double(cu[k])*double(cd[j]);}delta[n]=float(sum)-g[n];}
                for(auto& kernel:compensation)kernel.configure(delta,64);
            }
'''
 assert s.count(needle)==1;s=s.replace(needle,replacement)
 s=s.replace('up[c].reset();down[c].reset();fused[c].reset();','up[c].reset();down[c].reset();fused[c].reset();if(compensate)compensation[c].reset();')
 s=s.replace('if(c==1 && equalSinceReset){','if(false && c==1 && equalSinceReset){')
 needle='                down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));'
 assert s.count(needle)==1;s=s.replace(needle,needle+'''
                if(compensate){std::array<float,64> delta{};compensation[c].process(in.data(),delta.data(),std::size_t(count));for(int n=0;n<count;++n)output[c][n]+=delta[n];}
''')
 assert s!=old;p.write_text(s);(HERE/'corrected-residual.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/uniform/LimiterIsland.h',tofile='b/corrected-residual/LimiterIsland.h')))
 parent=json.loads((ROOT/'experiments/oversampling-near1x-round2/coordinator/results/uniform-clip-quality.json').read_text());commands=[];tests=[]
 for original in parent['commands']:
  if not isinstance(original,list)or not(any(str(v).endswith('/src/Fatstack.cpp')for v in original)or any(str(v).endswith('/sdk-test.cpp')for v in original)):continue
  cmd=[]
  for value in original:
   if value.startswith('-I/private/tmp/fatstack-r2-')and '/dsp-lab/'in value:continue
   if value.endswith('.cpp'):
    source=Path(value)
    if source.name=='Fatstack.cpp':value=str(OUT/'src/Fatstack.cpp')
    else:
     target=OUT/source.name;text=source.read_text().replace(str(BASE)+'/',str(OUT)+'/')
     if source.name=='sdk-test.cpp':text=text.replace('assert(adaptive.monoSharedFrames()>0);','assert(adaptive.monoSharedFrames()==0); // Intentional sharing-off experiment contract.')
     target.write_text(text);value=str(target)
   else:value=value.replace(str(BASE)+'/',str(OUT)+'/')
   cmd.append(value)
  cmd.insert(1,'-I'+str(OUT/'dsp-lab/src/dsp_lab/include'));commands.append(cmd);subprocess.run(cmd,capture_output=True,check=True)
  if '-dynamiclib'not in cmd:
   test=subprocess.run([cmd[cmd.index('-o')+1]],capture_output=True,text=True);tests.append({'exit':test.returncode,'stdout':test.stdout,'stderr':test.stderr});test.check_returncode()
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fatstack_r2_fixture',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 rows=[]
 for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,controls=recipe.workload(workload,48000)
  for factor in ['1x','2x','4x','8x']:
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib');ref,_=study.render(args,x,48000,128,controls,factor)
   args.plugin=OUT/'auto.dylib';y,trace=study.render(args,x,48000,128,controls,factor);rows.append({'workload':workload,'factor':factor,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'metrics':study.score(ref,y,48000),'trace':trace})
 write_json(REPORT,{'status':'complete','kind':'changed_topology_experiment','candidate':str(OUT/'auto.dylib'),'source':str(p),'factor_map':{'nonlinear4x':2,'nonlinear8x':2,'linear_paths':'selected ceiling fusedLTI'},'commands':commands,'sdk_tests':tests,'cases':rows,'hashes':{'recipe':sha256(Path(__file__)),'source':sha256(p),'binary':sha256(OUT/'auto.dylib')},'conclusion':'Measured candidate only; failed screens retained. Restored selected LTI response does not prove nonlinear correction quality or independent fidelity over1x.','limits':['No CPU/MPC/listening evidence.','Old filters and captured-core alias limitations remain.','Mono sharing intentionally disabled to avoid incomplete compensation-state copying.','Private default compilation still pending worker002 guard fixes.','Static samefactor cases only here; no AG/Mix/automation qualification.']})
 print([(r['workload'],r['factor'],r['metrics']['screen_pass'],round(r['metrics']['residual_peak_dbfs'],2))for r in rows])
except Exception as exc:
 stderr=getattr(exc,'stderr',None)
 if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
 write_json(REPORT,{'status':'failed','exception':str(exc),'stderr':stderr,'commands':locals().get('commands',[])})
 raise
