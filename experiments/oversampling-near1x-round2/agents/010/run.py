from pathlib import Path
import subprocess,json,shutil,difflib
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r2-010');D=O/'dsp-lab';shutil.rmtree(D,ignore_errors=True);D.mkdir(parents=True);inc=D/'src/dsp_lab/include'
# Generic proposed helper retained verbatim by patch; copy from retained source.
subprocess.run(['patch','-p1','--forward'],cwd=D,input=(H/'dsp-lab.patch').read_text(),text=True,check=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(inc),str(H/'probe.cpp'),'-o',str(O/'probe')]
subprocess.run(cmd,check=True);p=subprocess.run([str(O/'probe')],check=True,capture_output=True,text=True);m=json.loads(p.stdout);write_json(H/'measurements.json',m)
r={'worker_id':'010','question':'Platform-specific actualFloat tanh and scaledFMA softClip endpoint','kind':'experiment','status':'bounded_endpoint_validation','method':'Bit-order boundary search with exact predecessor witness; exhaustive positive/negative endpoint checks first boundary through32 for7knees plus200000positive finite exponent/mantissa samples per knee. Explicit production std::tanh+FloatFMA; no timing.','commands':[cmd,[str(O/'probe')]],'hashes':{'probe':sha256(H/'probe.cpp'),'binary':sha256(O/'probe'),'helper':sha256(inc/'dsp_lab/float_boundary_probe.hpp'),'production_softclip':sha256(get_include()/'dsp_lab/runtime_dynamics.hpp')},'scalar_results':m,'conclusion':'Observed endpoint is platform/knee dependent; tanhf primitive threshold suffices if above is evaluated with unchanged Float operations. Endpoint search alone is not a formal all-finite monotonicity proof.','limits':['Isolated nativeAppleARM64 primitive; nofullwrapper/ARM32/MPC/CPU/listening proof.','Bit search assumes monotonic predicate; exhaustivity only claimed for explicitly enumerated intervals.','Knee1 is separate hardclamp path; nonfinite containment remains production implementation.','No runtime replacement proposed;010 evidence informs016 shortcut.'],'candidate_path':None}
r['method']+=' Additionally exhaustive both signs EVERY finite Float input at/above primitive threshold throughFLTMAX.'
r['conclusion']='Native libm exhaustive finite-domain certificate: std::tanh(z)==1 for every Float z>=9.010913848876953 (bits1091579060), and -1 at negatives. PreviousFloat yields0.999999940395. Complete scaledFMA knee can reach1 earlier (knee-dependent); no universal hardclip threshold is inferred.'
r['limits'][1]='Fullprimitive saturationdomain exhaustively tested nativebinary only; earlier scaledFMA knee boundaries tested exhaustively only throughinput32 plus exponent/mantissa samples.'
r['hashes']['patch']=sha256(H/'dsp-lab.patch')
cc=['clang++','-std=c++17','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc),str(D/'tests/cpp/float_boundary_probe.cpp'),'-o',str(O/'contracts')]
subprocess.run(cc,check=True);subprocess.run([str(O/'contracts')],check=True);r['commands'] += [cc,[str(O/'contracts')]]
write_json(H/'result.json',r);print(json.dumps({'tanh':m['tanh_first_one'],'failures':m['failures'],'checked':sum(c['checked_endpoint_words'] for c in m['cases'])}))
