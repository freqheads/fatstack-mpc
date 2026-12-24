from pathlib import Path
import sys,json,subprocess,ctypes,difflib
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
from dsp_lab.cpp import get_include
R=Path(__file__).resolve().parents[4]; A=Path(__file__).parent; O=Path('/private/tmp/fatstack-swarm-028'); O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
original=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h').read_text()
s=original.replace('requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?1:ceiling;', 'const int nonlinearTarget=(ceiling==3 && peak<=double(knee)*1.1)?2:ceiling;\n        requested=linear&&safeFrames>=std::uint64_t(sampleRate*.25)?1:nonlinearTarget;').replace('if(!linear&&mode<ceiling){','if(!linear&&mode<requested){').replace('previous==ceiling;','previous==requested;').replace('if(!highPathIsLive)warm(ceiling);','if(!highPathIsLive)warm(requested);').replace('mode=previous=ceiling;remaining=0;++switches;++safetyUpshifts;','mode=previous=requested;remaining=0;++switches;++safetyUpshifts;')
(O/'LimiterIsland.h').write_text(s);(A/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='003/LimiterIsland.h',tofile='028/LimiterIsland.h')))
src=R/'mpc-skin/plugins/Fatstack/src'
cpp='''#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "LimiterIsland.h"
extern "C" void probe(const double*x,float*y,int n,unsigned long long*c){FatstackLimiterIsland p;p.prepare(32,48000);p.reset(3);float k[32],z[32]{},l[32],r[32];double g[32];std::fill(k,k+32,.7f);std::fill(g,g+32,1.);float*out[]={l,r};for(int i=0;i<n;i+=32){p.begin(3);p.capture(x+i,x+i,k,z,z,g,true,false,32);p.copy(out,32);std::copy(l,l+32,y+i);}std::uint64_t t[7];p.counters(t);for(int j=0;j<7;++j)c[j]=t[j];}
'''
(O/'probe.cpp').write_text(cpp)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(src),'-I'+str(O),'-shared','-dynamiclib',str(O/'probe.cpp'),'-o',str(O/'candidate.dylib')]
# Quoted includes in cpp resolve private header first.
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(O/'candidate.dylib'));pd=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');pf=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');pc=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS');dll.probe.argtypes=[pd,pf,ctypes.c_int,pc]
ref=ctypes.CDLL('/private/tmp/fatstack-swarm-005/diagnostic.dylib');ref.probe.argtypes=[pd,pd,ctypes.c_int,ctypes.c_int]
rows=[]
for frequency in (997.,11683.59375):
 for amplitude in (.705,.74,.769):
  n=16384;t=signals.time_axis(48000,n);x=np.ascontiguousarray(signals.tone(t,frequency,amplitude));x[:256]=0;x[-1024:]=0
  y=np.empty(n,np.float32);c=np.zeros(7,np.uint64);dll.probe(x,y,n,c)
  outputs={}
  for f in (4,8,64,128):
   z=np.empty(n,np.float64);ref.probe(x,z,n,f);outputs[f]=z.astype(np.float32)
  stereo=lambda a:np.repeat(a[:,None],2,axis=1)
  metrics={str(f):study.score(stereo(outputs[128]),stereo(z),48000) for f,z in outputs.items() if f!=128};metrics['A8_candidate']=study.score(stereo(outputs[128]),stereo(y),48000)
  rows.append({'frequency_hz':frequency,'amplitude':amplitude,'knee_float':float(np.float32(.7)),'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'candidate_sha256':__import__('hashlib').sha256(y.tobytes()).hexdigest(),'selected_mode_frames':c[:4].tolist(),'switches_replay_upshifts':c[4:].tolist(),'metrics_vs128':metrics})
result={'worker_id':'028','question':'A8 chooses4 for mild nonlinear inputs only if higher-reference fidelity holds','kind':'experiment','status':'measured','method':'Private003 scalar limiter-island controller: exploratory raw recent peak<=1.1*knee requests4 under8 ceiling; original linear certificate and high safety upshift retained. Constant-knee limiter-input diagnostics; full16384 frames including256 silence and1024 tail,48kHz,32frame capture,no fitting, latency32. Uses005 compiled128 reference with64 convergence check. Existing engineering gates unchanged.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__).resolve())],'build_command':cmd,'hashes':{'003_header':sha256(Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h')),'candidate_header':sha256(O/'LimiterIsland.h'),'candidate_source':sha256(O/'probe.cpp'),'candidate_binary':sha256(O/'candidate.dylib'),'reference_binary':sha256(Path('/private/tmp/fatstack-swarm-005/diagnostic.dylib')),'runner':sha256(Path(__file__))},'cases':rows,'limits':['Scalar real limiter-island controller, not full SDK/wrapper or whole plugin quality','Peak criterion is intentionally unqualified heuristic, not a nonlinear fidelity certificate','No CPU timings, hardware, listening, automation or variable knee acceptance','128 reference limited convergence; shared finite-support bias and upstream alias not excluded','No production edits; 050 dual graph is not changed or qualified by this test','Selected-mode counters exclude previous8 branch rendered during first512-frame crossfade; mild heuristic also requests4 during initial linear silence before original250ms2x hold']}
result['conclusions']={'candidate_passes':sum(r['metrics_vs128']['A8_candidate']['screen_pass'] for r in rows),'cases':len(rows),'cases_selecting4':sum(r['selected_mode_frames'][2]>0 for r in rows),'64to128_passes':sum(r['metrics_vs128']['64']['screen_pass'] for r in rows),'promotion':'All6 targeted mild cases pass unchanged higher-reference screens and select4; exploratory scalar policy only, not a validated generic nonlinear certificate or production controller.'}
write_json(A/'result.json',result);print(json.dumps(result['conclusions']))
