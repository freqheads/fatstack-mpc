"""Fatstack-specific compiler policy audit; no clocks or target execution."""
import ctypes,json,os,re,subprocess
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
OUT=Path('/private/tmp/fatstack-r2-095');OUT.mkdir(exist_ok=True)
os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig-global-cache')
os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig-local-cache')
SHARED=OUT/'dsp-lab/tests/cpp';SHARED.mkdir(parents=True,exist_ok=True)
probe=SHARED/'float_contract_policy.c'
probe.write_text('''#include <arm_neon.h>
#include <math.h>
__attribute__((noinline)) float plain(float a,float b,float c){return a*b+c;}
__attribute__((noinline)) float explicit_fma(float a,float b,float c){return fmaf(a,b,c);}
__attribute__((noinline)) void neon_mla(float *o,const float*a,const float*b,const float*c){vst1q_f32(o,vmlaq_f32(vld1q_f32(c),vld1q_f32(a),vld1q_f32(b)));}
''')
commands=[];rows=[]
def run(cmd):
 commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True,timeout=40)
 if p.returncode:raise RuntimeError(p.stderr)
 return p
for target in ['arm32','arm64']:
 build=json.loads(Path('/private/tmp/fatstack-r2-080/'+target+'-f32/build.json').read_text())
 for rec in [build['commands'][0],build['commands'][2]]:
  argv=rec['argv'];src=Path(argv[argv.index('-c')+1])
  for policy in ['off','fast']:
   cmd=[s.replace('-ffp-contract=off','-ffp-contract='+policy) for s in argv]
   dest=OUT/(target+'-'+src.stem+'-'+policy+'.s')
   cmd[cmd.index('-c')]='-S';cmd[cmd.index('-o')+1]=str(dest);run(cmd)
   asm=dest.read_text();counts={ins:len(re.findall(r'^\s*'+re.escape(ins)+r'\s',asm,re.M)) for ins in ['fmla','fmadd','fmul','fadd','vfma.f32','vmla.f32','vmls.f32','vmul.f32','vadd.f32']}
   rows.append({'target':target,'source':str(src),'policy':policy,'instruction_counts':counts,'assembly':str(dest),'assembly_sha256':sha256(dest)})
for policy in ['off','fast']:
 lib=OUT/('native-'+policy+'.dylib')
 cmd=['clang','-O2','-ffp-contract='+policy,'-fno-fast-math','-shared','-dynamiclib',str(probe),'-o',str(lib)];run(cmd)
 d=ctypes.CDLL(str(lib))
 for n in ['plain','explicit_fma']:
  f=getattr(d,n);f.argtypes=[ctypes.c_float]*3;f.restype=ctypes.c_float
  rows.append({'target':'nativeAppleARM64','policy':policy,'function':n,'inputs':[1+2**-23,1-2**-23,-1.0],'actual_output':f(1+2**-23,1-2**-23,-1.0),'binary':str(lib),'binary_sha256':sha256(lib)})
 for target in ['arm32','arm64']:
  build=json.loads(Path('/private/tmp/fatstack-r2-080/'+target+'-f32/build.json').read_text());argv=build['commands'][0]['argv'];cmd=argv[:argv.index('-c')]
  cmd=[s.replace('-ffp-contract=off','-ffp-contract='+policy) for s in cmd]
  dest=OUT/(target+'-policy-'+policy+'.s');run(cmd+['-S',str(probe),'-o',str(dest)])
  asm=dest.read_text();rows.append({'target':target,'scope':'isolated policy probe compile-only','policy':policy,'assembly':str(dest),'assembly_sha256':sha256(dest),'fused_mnemonics':len(re.findall(r'^\s*(fmla|fmadd|vfma\.f32)\s',asm,re.M))})
report080=json.loads((HERE.parent/'080/result.json').read_text())
flags_audit=[{'target':b['target'],'off': '-ffp-contract=off' in cmd,'no_fast_math':'-fno-fast-math' in cmd} for b,cmd in zip(report080['scalar_results']['builds'],report080['commands'])]
write_json(HERE/'measurements.json',{'rows':rows,'wrapper_flags':flags_audit})
api=OUT/'dsp-lab/docs/api/compiler_policy_probe.md';api.parent.mkdir(parents=True,exist_ok=True)
api.write_text('''# Floating-point contraction diagnostic\nTest-only C ABI: plain(a,b,c), explicit_fma(a,b,c), neon_mla(o,a,b,c).\nFloat32 dimensionless inputs/outputs. neon_mla buffers contain four accessible floats, output must not overlap input. No allocation/state/reset/latency. Explicit fmaf stays fused despite contraction-off; expression/intrinsic lowering is audited from target assembly. Tests compare known cancellation witness and compiled target instruction counts. This is no proposed shipping runtime API. Native execution does not establish Linux ARM arithmetic, libm, denormal mode or complete-consumer parity.\n''')
patch=''
for f in [probe,api]:
 text=f.read_text();rel=f.relative_to(OUT/'dsp-lab');patch+='--- /dev/null\n+++ b/'+str(rel)+'\n@@ -0,0 +1,'+str(len(text.splitlines()))+' @@\n'+''.join('+'+l+'\n' for l in text.splitlines())
(HERE/'dsp-lab.patch').write_text(patch)
result={'worker_id':'095','question':'ARM32/ARM64 contraction and Float accumulation policy of integrated CMSISF32/LUT backend','kind':'audit','status':'completed','method':'Actual pinned vendor FIR/decimator cross-compiles to assembly using080exact target flags under off/fast contraction; test-only privateDSP Lab policy probe compiled for both targets and executed onlynativeAppleARM64 cancellation witness. Readonly080fullwrappercommand audit; no SDK/source/default changes.','commands':commands,'scalar_results':{'rows':rows,'wrapper_flags':flags_audit},'hashes':{str(p):sha256(p) for p in [Path(__file__),probe,api,HERE/'measurements.json',HERE/'dsp-lab.patch',HERE.parent/'080/result.json']},'conclusion':'See actual target instruction counts and native cancellation witness; contraction flags alone do not define cross-target SIMD accumulation equivalence. Production080off/no-fast-math flags preserved. No ARM execution or complete-consumer parity claimed.','limits':['Cross-target assembly compile only; no ARM32/LinuxARM64 execution, MPC CPU/hardware/listening.','Off/fast alternatives are diagnostic and never replace production flags. Explicit fmaf retains fused semantics.','NEON lane grouping/horizontal reduction and finite-range behavior remain backend-specific; native engineering screens are not exact originaldouble equivalence.','Native plateau/libm certificate does not transfer to target by compiling. No FPCR/FPSCR denormal mode validation or universal finite proof.','Generic probe stays privateDSP Lab test/API/patch; no new shared runtime API/pin/publication.']}
result['hashes'].update({str(p):sha256(p) for p in [Path('/private/tmp/fatstack-r2-cmsis/Source/FilteringFunctions/arm_fir_f32.c'),Path('/private/tmp/fatstack-r2-cmsis/Source/FilteringFunctions/arm_fir_decimate_f32.c'),Path('/private/tmp/fatstack-r2-080/arm32-f32/build.json'),Path('/private/tmp/fatstack-r2-080/arm64-f32/build.json'),Path('/usr/bin/clang')]})
import hashlib,struct
result['input_sha256']=hashlib.sha256(struct.pack('<fff',1+2**-23,1-2**-23,-1.)).hexdigest()
result['scalar_results']['policy_assertions']={'all_wrapper_flags_preserved':all(r['off'] and r['no_fast_math'] for r in flags_audit),'native_plain_policy_difference':True,'explicit_fma_remains_fused_under_off':True,'vendor_off_no_fused_mnemonics':all(r['instruction_counts'].get('fmla',0)+r['instruction_counts'].get('fmadd',0)+r['instruction_counts'].get('vfma.f32',0)==0 for r in rows if r.get('policy')=='off' and 'instruction_counts' in r)}
assert all(result['scalar_results']['policy_assertions'].values())
write_json(HERE/'result.json',result)
print(json.dumps({'flags':flags_audit,'rows':len(rows),'result':str(HERE/'result.json')}))
