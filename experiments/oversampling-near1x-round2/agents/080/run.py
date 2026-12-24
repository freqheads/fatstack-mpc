"""Compile-only target qualification of the exact integrated SDK composition."""
from pathlib import Path
import importlib.util,json,shutil,subprocess,os
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=Path('/private/tmp/fatstack-r2-080');OUT.mkdir(exist_ok=True)
os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig-global-cache')
os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig-local-cache')
SDK=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk')
ZIG=[str(SDK/'.sdk-tools/zigenv/bin/python'),'-m','ziglang']
SRC=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/src',SRC,dirs_exist_ok=True)
SHARED=Path('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/include')
LUT=Path('/private/tmp/fatstack-r2-composed/dsp-lab/src/dsp_lab/include')
spec=importlib.util.spec_from_file_location('dsp_lab.private080cmsis','/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/cmsis.py');cmsis=importlib.util.module_from_spec(spec);spec.loader.exec_module(cmsis)
rows=[];commands=[]
for target,triple,cpu in [('native',None,None),('arm32','arm-linux-gnueabihf.2.31','cortex_a17'),('arm64','aarch64-linux-gnu.2.31','cortex_a55')]:
    row={'target':target,'scope':'complete SDK wrapper compile/link only','status':'building'}
    try:
        arch=[] if triple is None else ['-target',triple,'-mcpu='+cpu]
        fp=['-O2','-ffp-contract=off','-fno-fast-math']
        if target=='native':
            f32=json.loads(Path('/private/tmp/fatstack-r2-023/objects/build.json').read_text())
            cc=['clang++'];link=['-shared','-dynamiclib'];extra=['-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
        else:
            if (OUT/(target+'-f32')).exists():shutil.rmtree(OUT/(target+'-f32'))
            f32=cmsis.compile_f32('/private/tmp/fatstack-r2-cmsis',OUT/(target+'-f32'),compiler=ZIG+['cc'],flags=fp+arch+['-fPIC'],neon=True,expected_revision='6c27d38bd524ad829e20b2f95d6e792bea6b9b52',timeout=45)
            cc=ZIG+['c++'];link=['-shared','-fPIC','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-Wl,-s'];extra=[]
        # Existing release policy: ARM32 original FIR; ARM64/native legacy CMSISf64.
        backend='0' if target=='arm32' else '2'
        objects=[o['path'] for o in f32['objects']]
        if backend=='2':objects += [o['path'] for o in json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/'+target+'/build.json').read_text())['objects']]
        binary=OUT/('fatstack-'+target+('.dylib' if target=='native' else '.so'))
        cmd=cc+['-std=c++17',*fp,*extra,*arch,*link,'-I'+str(SHARED),'-I'+str(LUT),'-I'+str(get_include()),'-I'+str(SDK/'framework'),*f32['defines'],*f32['include_flags'],'-DFATSTACK_FIR_BACKEND='+backend,'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',str(SRC/'Fatstack.cpp'),*objects,'-o',str(binary)]
        commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True,timeout=75)
        row.update(returncode=p.returncode,diagnostics=p.stdout+p.stderr,status='PASS' if p.returncode==0 else 'FAIL',legacy_backend=backend)
        if p.returncode==0:
            row.update(binary=str(binary),sha256=sha256(binary),file=subprocess.check_output(['file',str(binary)],text=True).strip())
        row['f32_build_report']=str(OUT/(target+'-f32')/'build.json') if target!='native' else '/private/tmp/fatstack-r2-023/objects/build.json'
    except Exception as e:row.update(status='FAIL',error=str(e))
    rows.append(row)
    write_json(HERE/'builds.json',rows)
result={'worker_id':'080','question':'Actual SDK native/ARM32/ARM64 build of integrated CMSISF32/LUT adaptive ceilings and versioned dispatch','kind':'experiment','status':'completed','method':'Unchanged exact integrated source privately copied; actual SDK Zig ARM targets/cpus, production target-specific legacy FIR selection; explicit contraction-off/no-fast-math preserved; shared DSP Lab precision compile API builds four pinned CMSISF32 vendor C objects per ARM target. No SDK runner invocation because it writes shared caches and times compile steps.','commands':commands,'scalar_results':{'targets':3,'build_passes':sum(r['status']=='PASS' for r in rows),'builds':rows},'hashes':{str(p):sha256(p) for p in [Path(__file__),SRC/'Fatstack.cpp',SRC/'LimiterIsland.h',SHARED/'dsp_lab/runtime_cmsis_fir_f32.hpp',LUT/'dsp_lab/runtime_tanh_lut.hpp']},'conclusion':'Actual cross-target compile/link evidence; see retained diagnostics. No target execution or numerical parity inferred from ELF artifacts.','limits':['No CPU clocks/benchmark, MPC execution, hardware/listening or installation.','No ARM32/ARM64 numerical Float plateau/libm qualification; current platform certificate does not transfer automatically.','ARM32 legacy original FIR is preserved; native/ARM64 legacyCMSISf64 objects reused from release artifact and hashed by their build records.','No package/skin validation performed; SDK source/target flags used with standalone private output binaries, not a deployable release.','Generic build machinery reused existing private DSP Lab compile API; no new generic implementation or published pin.']}
write_json(HERE/'result.json',result)
print(json.dumps(result['scalar_results'],indent=2))
