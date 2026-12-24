from pathlib import Path
import shutil,subprocess,json
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent; P=Path('/private/tmp/fatstack-swarm-083');P.mkdir(exist_ok=True)
rows={};hashes={}
for name,origin in [('sdk050','050'),('fused014','014'),('shadow_negative_control','050')]:
 shutil.copytree('/private/tmp/fatstack-swarm-'+origin+'/src',P/'src',dirs_exist_ok=True)
 h=P/'src/LimiterIsland.h';s=h.read_text();hashes[name]={'input_header':sha256(h)}
 needle='void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {'
 assert s.count(needle)==1
 # Fused branch intentionally counted separately despite factor8 coefficient identity.
 expression='useFused?0:(factor==2?1:factor==4?2:3)' if origin=='014' else 'factor==2?1:factor==4?2:3'
 h.write_text(s.replace(needle,needle+'\nif(audit)work['+expression+']+=count;'))
 cpp=P/'src/Fatstack.cpp';s=cpp.read_text();assert s.count('core.process(context);')==1
 s=s.replace('core.process(context);','if(audit)legacyFrames+=context.numFrames;core.process(context);')
 s=s.replace('commonCore.process(baseContext);','if(audit)commonFrames+=count;commonCore.process(baseContext);');cpp.write_text(s)
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']
 if name=='shadow_negative_control':cmd+=['-DFATSTACK_ISLAND_SHADOW=1']
 cmd += [str(A/'test.cpp'),'-o',str(P/name)]
 b=subprocess.run(cmd,capture_output=True,text=True);(P/(name+'.build.log')).write_text(b.stdout+b.stderr)
 if b.returncode:print(b.stderr);raise SystemExit(1)
 t=subprocess.run([str(P/name)],capture_output=True,text=True);rows[name]=json.loads(t.stdout);hashes[name].update(header=sha256(h),cpp=sha256(cpp),binary=sha256(P/name));print(name,rows[name],flush=True)
result={'worker_id':'083','question':'Inactive-path execution audit: hidden8x work on cheap branch','kind':'audit','status':'implemented_and_tested','method':'Reuse026/041 Path::render instrumentation on private050 SDK dual graph and014 fused copies; instrument legacy/common core calls too. Four rates/four callbacks, quiet alternating nonmusical input; settle >333ms plus1024 callbacks then audit32 callbacks. Negative control enables SHADOW. No timings. Fused is separate from2x label.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':dict(hashes,run_py=sha256(A/'run.py'),test_cpp=sha256(A/'test.cpp')),'scalar_results':rows,'conclusions':[],'limits':['Counts exclude setup, controller, history bookkeeping and per-sample arithmetic inside cores; this is not total CPU timing.','Fused014 scalar backend audit, not original CMSIS binary; no fused/050 integration claimed.','Steady cheap branch only; transition/replay costs covered by026/041 separately.','No hardware, fidelity, listening or CPU percentage claim.']}
result['conclusions']=['050 actual SDK cheap branch executes only2x limiter path and one host-rate common core, zero legacy full core.' if rows['sdk050']['passed'] else '050 failed steady cheap branch invariant.','014 steady cheap branch executes one fused base-rate FIR per channel, no resampling8x/4x/2x path or legacy full core.' if rows['fused014']['passed'] else '014 failed cheap branch invariant.','SHADOW negative control must expose8x renders: '+str(rows['shadow_negative_control']['render_base_frames_fused_2x_4x_8x'][3]>0)]
(A/'result.json').write_text(json.dumps(result,indent=2))
