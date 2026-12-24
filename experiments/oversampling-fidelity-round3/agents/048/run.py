import json,shutil,subprocess,difflib,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];T=Path('/private/tmp/fatstack-r3-048');B=Path('/private/tmp/fatstack-r3-planned/mono')
T.mkdir(exist_ok=True);shutil.copytree(B/'src',T/'src',dirs_exist_ok=True);shutil.copytree(B/'dsp-lab',T/'dsp-lab',dirs_exist_ok=True)
p=T/'src/LimiterIsland.h';old=p.read_text();s=old.replace('double sampleRate=48000,interpolationBound=1;','bool initialLinearPermit=true;\n    double sampleRate=48000,interpolationBound=1;')
s=s.replace('const bool linear=peak*interpolationBound<double(knee)*.98;','const bool linear=std::isfinite(left)&&std::isfinite(right)&&std::isfinite(kneeValue)&&peak*interpolationBound<double(knee)*.98;\n        if(!linear)initialLinearPermit=false;')
s=s.replace('linear&&safeFrames>=std::uint64_t(sampleRate*.25)?','linear&&(initialLinearPermit||safeFrames>=std::uint64_t(sampleRate*.25))?')
s=s.replace('if(initial)mode=previous=initial;','initialLinearPermit=true;if(initial)mode=previous=requested=initial+3;')
s=s.replace('void rateChanged(double rate){sampleRate=rate;safeFrames=0;}','void rateChanged(double rate){sampleRate=rate;safeFrames=0;initialLinearPermit=false;\n#ifdef FATSTACK_ISLAND_AUTO\n        if(mode>=4){warm(ceiling);mode=previous=requested=ceiling;remaining=0;}\n#endif\n    }')
s=s.replace('ceiling=requested=next;safeFrames=0;warm(next);mode=previous=next;remaining=0;++switches;','const bool cold=initialLinearPermit&&cursor==0&&ceiling==0;ceiling=requested=next;safeFrames=0;warm(next);mode=previous=next;remaining=0;++switches;\n#ifdef FATSTACK_ISLAND_AUTO\n        initialLinearPermit=cold;if(cold&&next)mode=previous=requested=next+3;\n#endif\n        ')
p.write_text(s);(H/'coldstart.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
commands=[];runs=[]
template=json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/planned-composition.json'))['commands']
for c in template[8:12]:
 cmd=[v.replace(str(B),str(T)) for v in c];commands.append(cmd)
 if any(v.endswith('/sdk-test.cpp')for v in cmd):
  test=(B/'sdk-test.cpp').read_text().replace(str(B),str(T));(T/'sdk-test.cpp').write_text(test)
 subprocess.run(cmd,check=True,capture_output=True)
 if '-dynamiclib' not in cmd:
  q=subprocess.run([str(T/'test')],capture_output=True,text=True);runs.append({'name':'old_sdk_test','returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr})
  # Retain original expectation; run separate revised forced-hot sharing check.
  (T/'sdk-test.cpp').write_text(test.replace('float(.001*std::sin','float(4.*std::sin'))
  subprocess.run(cmd,check=True,capture_output=True);q=subprocess.run([str(T/'test')],capture_output=True,text=True);runs.append({'name':'forced_hot_sdk_test','returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr})
(T/'policy.cpp').write_text((H/'policy.cpp').read_text())
cmd=[v.replace(str(T/'sdk-test.cpp'),str(T/'policy.cpp')).replace(str(T/'test'),str(T/'policy')) for v in commands[-1]]
commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
q=subprocess.run([str(T/'policy')],capture_output=True,text=True);runs.append({'name':'direct_policy','returncode':q.returncode,'stdout':q.stdout,'stderr':q.stderr})
json.dump({'commands':commands,'runs':runs},open(T/'build.json','w'),indent=2)
print(runs)
