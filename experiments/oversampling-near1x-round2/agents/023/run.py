from pathlib import Path
import sys,shutil,json,subprocess,importlib.util,difflib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-023');OUT.mkdir(exist_ok=True)
SH=OUT/'dsp-lab';INC=SH/'src/dsp_lab/include/dsp_lab';INC.mkdir(parents=True,exist_ok=True)
base=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');shutil.copy2(base,INC/base.name)
h=(get_include()/'dsp_lab/runtime_cmsis_fir.hpp').read_text().replace('runtime_fir.hpp','runtime_fir_f32.hpp').replace('f64','f32').replace('F64','F32').replace('double','float').replace('fir_detail','fir32_detail')
h=h.replace('state_.assign(extent,0.);','reversed_.resize(coeffs.size()+4,0.f);state_.assign(extent+8,0.f);').replace('state_.resize(extent,0.);','state_.resize(extent+8,0.f);')
(INC/'runtime_cmsis_fir_f32.hpp').write_text(h)
# Private additive precision dispatcher. Public compile_f64 remains available.
cm=Path(__import__('dsp_lab.cmsis',fromlist=['x']).__file__).read_text()
cm_original=cm
cm=cm.replace("revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()", "head=(source/'.git/HEAD').read_text().strip()\n    revision=(source/'.git'/head[5:]).read_text().strip() if head.startswith('ref: ') else head")
extra=cm[cm.index('def compile_f64'):].replace('compile_f64','compile_f32').replace('F64_SOURCES','F32_SOURCES').replace('f64','f32').replace('f32 decimator at this revision uses scalar/unrolled C.','f32 decimator at this revision uses NEON when explicitly enabled.')
cm=cm_original+'\nF32_SOURCES=tuple(p.replace("f64","f32") for p in F64_SOURCES)\n\n'+extra+'\n\ndef compile_fir(source,output,*,sample_type="f64",**kwargs):\n    if sample_type not in ("f32","f64"):raise ValueError("sample_type must be f32/f64")\n    return (compile_f32 if sample_type=="f32" else compile_f64)(source,output,**kwargs)\n'
mod=SH/'src/dsp_lab/cmsis.py';mod.write_text(cm)
spec=importlib.util.spec_from_file_location('dsp_lab.private_cmsis023',mod);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
objdir=OUT/'objects'
if objdir.exists():shutil.rmtree(objdir)
build=m.compile_fir('/private/tmp/fatstack-r2-cmsis',objdir,sample_type='f32',compiler=('clang',),neon=True,expected_revision='6c27d38bd524ad829e20b2f95d6e792bea6b9b52')
old=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(INC.parent),'-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',*build['defines'],*build['include_flags']]
commands=[]
test=SH/'tests/cpp/cmsis_f32.cpp';test.parent.mkdir(parents=True,exist_ok=True)
test.write_text('''#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <cassert>
#include <cmath>
int main(){using namespace dsp_lab::runtime;for(unsigned stride:{1,2,4,8})for(int taps:{1,2,3,4,5,33,65,257}){std::vector<float> c(taps);for(int k=0;k<taps;++k)c[k]=float((k%7)-3)*.01f;CmsisFirF32 a;FirF32 b;a.configure(c,512,stride);b.configure(c,512,stride);float x[512],y[512],z[512];for(int block:{int(stride),8,24,64,512,8}){for(int i=0;i<block;++i)x[i]=float((i%13)-6)*.1f;assert(a.process(x,y,block));assert(b.process(x,z,block));for(int i=0;i<block/int(stride);++i)assert(std::abs(y[i]-z[i])<1e-5f);}a.reserve(1024);a.reset();b.reset();for(int i=0;i<512;++i)x[i]=0;assert(a.process(x,y,512));for(int i=0;i<512/int(stride);++i)assert(y[i]==0);assert(!a.process(x,y,1025));} }''')
if (OUT/'objects-sanitized').exists():shutil.rmtree(OUT/'objects-sanitized')
san=m.compile_fir('/private/tmp/fatstack-r2-cmsis',OUT/'objects-sanitized',sample_type='f32',compiler=('clang',),flags=('-O1','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined'),neon=True,expected_revision='6c27d38bd524ad829e20b2f95d6e792bea6b9b52')
cmd=common+['-fsanitize=address,undefined',str(test),*[o['path'] for o in san['objects']],'-o',str(OUT/'contracts')];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(OUT/'contracts')],check=True)
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True);p=stage/'LimiterIsland.h';orig=p.read_text();p.write_text(orig.replace('#include <dsp_lab/runtime_fir_f32.hpp>','#include <dsp_lab/runtime_cmsis_fir_f32.hpp>').replace('using Kernel=dsp_lab::runtime::FirF32','using Kernel=dsp_lab::runtime::CmsisFirF32'))
for name,flags in [('manual',[]),('auto',['-DFATSTACK_ISLAND_AUTO=1'])]:
 cmd=common+['-DFATSTACK_FIR_BACKEND=2','-DFATSTACK_LIMITER_ISLAND=1',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in [*old['objects'],*build['objects']]],'-o',str(OUT/(name+'.dylib'))];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('rec',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');rec=importlib.util.module_from_spec(spec);spec.loader.exec_module(rec)
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,c=rec.workload(name,48000)
 for factor in ['1x','2x','4x','8x']:
  a,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,c,factor)
  y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,c,factor)
  rows.append(dict(workload=name,factor=factor,metrics=study.score(a,y,48000),trace=t,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest()))
doc=SH/'docs/api/cmsis_f32.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('''# Private CMSIS Float32 FIR\nCmsisFirF32 matches001 FirF32 dimensions, phase0 decimation, coefficient order,reset/reserve, storageBytes and process bool API. Allocations only configure/reserve. Coefficients reversed; extra4Float zero padding and8stateFloat guards allocated; logical taps unchanged. Native NEON CMSIS arithmetic differs from scalar. Move-only; no concurrent calls. compile_fir sample_type f32/f64 dispatcher preserves compile_f64 API, records sources/compiler/pin; read-only HEAD/ref files avoid Git commands. This additive prototype does not qualify linked-worktree HEAD formats. Source cache must be verified independently. Example: configure({1.f},64,2) then process64 inputs into32outputs. No latency beyond FIR phase0. External CMSIS Apache2 license retained; private API/fullsuite/package not promoted.\n''')
patch=''
for q in [INC/'runtime_cmsis_fir_f32.hpp',INC/'runtime_fir_f32.hpp',mod,test,doc]:patch+=''.join(difflib.unified_diff([],q.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+q.relative_to(SH).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(orig.splitlines(True),p.read_text().splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
r=dict(worker_id='023',question='Real CMSISF32 full nonlinear resampler and retainedphase decimator',kind='experiment',status='implemented_and_tested',method='Real pinned vendor CMSISF32 NEON FIR+decimator, private shared API+precision compile dispatcher;001F32 wrapper. NativeAppleARM64, originalcomplete stereo records, nofit/no clocks.',commands=commands,scalar_results=dict(cases=len(rows),screen_passes=sum(z['metrics']['screen_pass'] for z in rows),worst_peak_dbfs=max(z['metrics']['residual_peak_dbfs'] for z in rows),unequal_float_words=sum(z['metrics']['unequal_float_words'] for z in rows),contract_combinations=32,asan_ubsan='PASS shared adapter AND allfourvendorCobjects'),cases=rows,candidate_paths=dict(manual=str(OUT/'manual.dylib'),auto=str(OUT/'auto.dylib'),src=str(stage),shared_include=str(INC.parent)),hashes={str(q):sha256(q) for q in [p,INC/'runtime_cmsis_fir_f32.hpp',mod,OUT/'manual.dylib',OUT/'auto.dylib',Path(__file__)]},conclusion='Actual vendor NEONF32 runnable; engineering screens distinguish arithmetic from exactness.',limits=['NoCPU/hardware/listening/independentfidelity ornear1xclaim.','Nointegratedversionedceilings graph.','ASAN+UBSAN coversgeneric contracts andfourvendorCobjects; fullwrappernotinstrumented.','Samplednormalfinite wrappercases; nonfinite/extremes unqualified.','Private shared API package/fullsuite pending; sourcecacheindependentlyverifiedbyroot.'])
write_json(HERE/'result.json',r);print(json.dumps(r['scalar_results']))
