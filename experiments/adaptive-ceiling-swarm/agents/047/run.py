from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
p=Path('/private/tmp/fatstack-swarm-047');a=Path(__file__).resolve().parent
shutil.copytree('/private/tmp/fatstack-swarm-050/src',p/'src',dirs_exist_ok=True)
h=p/'src/LimiterIsland.h';original=h.read_text();src=original.replace('cursor+=std::uint64_t(count);writeOffset+=count;','cursor+=std::uint64_t(count);writeOffset+=count;snapSafe=safeFrames;snapRemaining=remaining;snapPrevious=previous;snapMode=mode;').replace('void rateChanged(double rate){sampleRate=rate;safeFrames=0;}','void rateChanged(double rate){rateBefore=safeFrames;sampleRate=rate;safeFrames=0;rateAfter=safeFrames;}')
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(a/'test.cpp'),'-o',str(p/'test')]
runs={}
for name,source,flags in [('candidate',src,[]),('shadow',src,['-DFATSTACK_ISLAND_SHADOW=1']),('negative_control',src.replace('sampleRate=rate;safeFrames=0;rateAfter=safeFrames;','sampleRate=rate;rateAfter=safeFrames;'),[])]:
 h.write_text(source);b=subprocess.run(cmd+flags,capture_output=True,text=True);(p/(name+'.build.log')).write_text(b.stdout+b.stderr)
 if b.returncode:raise RuntimeError(b.stderr)
 t=subprocess.run([str(p/'test'),str(p/(name+'.f32'))],capture_output=True,text=True);print(name,t.stdout)
 runs[name]={'exit':t.returncode,'scalars':json.loads(t.stdout),'binary_sha256':sha256(p/'test'),'header_sha256':sha256(h),'output_sha256':sha256(p/(name+'.f32'))}
h.write_text(src)
same=(p/'candidate.f32').read_bytes()==(p/'shadow.f32').read_bytes()
result={'worker_id':'047','question':'Real SDK sample-rate notification during active fade: path alignment and stale-bound invalidation','kind':'experiment','status':'implemented_and_tested','method':'Reuse050 actual SDK dual graph,041 fade trigger and034 rate cohort. Trigger actual8-to2 fade using quiet synthetic sine, change actual SDK rate, continue transient input. Compare complete post-notification output exactly with continuous-shadow FIR histories. Negative control removes safeFrames invalidation. No fitting/exclusions/timings.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/047/run.py',cmd],'hashes':{'input_header':sha256('/private/tmp/fatstack-swarm-050/src/LimiterIsland.h'),'Fatstack.cpp':sha256(p/'src/Fatstack.cpp'),'test.cpp':sha256(a/'test.cpp'),'run.py':sha256(a/'run.py')},'scalar_results':runs,'candidate_shadow_exact':same,'conclusions':['See actual scalar results; no subjective acceptance claim.'],'limits':['Mac ARM64 native only; no hardware, CPU, perceptual or alias-fidelity qualification.','Finite40-case cohort; notification retains512-frame fade timing rather than constant-time fade duration.','Alignment means exact agreement with continuously running same-topology FIR histories, not alignment against released full-core topology.','Requires worker050 private staged source. Dense output retained only in private temporary directory.']}
(a/'result.json').write_text(json.dumps(result,indent=2));assert runs['candidate']['exit']==0 and same and runs['negative_control']['scalars']['stale_bound_failures']>0
