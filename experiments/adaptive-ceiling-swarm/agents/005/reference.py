"""Measurement-only same-topology high-rate reference; never modifies product sources."""
import difflib, json, shutil, subprocess, sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.metrics import rms, db
from dsp_lab.provenance import sha256, write_json, toolchain

ROOT=Path(__file__).resolve().parents[4]
OUT=Path('/private/tmp/fatstack-swarm-005')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study

def main():
    OUT.mkdir(exist_ok=True)
    base=json.loads(Path('/private/tmp/fatstack-stable-island-final/build.json').read_text())
    cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
    builds={}
    for factor in (64,128):
        stage=OUT/str(factor)
        shutil.copytree(ROOT/'mpc-skin/plugins/Fatstack/src',stage,dirs_exist_ok=True)
        p=stage/'LimiterIsland.h'; original=p.read_text()
        changed=original.replace('std::array<double,512> hi{}','std::array<double,8192> hi{}').replace('configure(2<<i)','configure(i==2?'+str(factor)+':(2<<i))')
        assert changed!=original and 'std::array<double,8192>' in changed
        p.write_text(changed)
        Path(__file__).with_name(str(factor)+'x.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
        cmd=['clang++',*base['flags'],'-DFATSTACK_LIMITER_ISLAND=1','-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[x['path'] for x in cmsis['objects']],'-o',str(OUT/(str(factor)+'.dylib'))]
        subprocess.run(cmd,check=True,capture_output=True)
        builds[str(factor)]={'command':cmd,'binary_sha256':sha256(OUT/(str(factor)+'.dylib')),'limiter_source_sha256':sha256(p),'production_limiter_sha256':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h')}
        print('built',factor,flush=True)
    report={'question':'Exploratory convergence of same-topology 64x/128x limiter-island reference, complete output; no fidelity acceptance threshold declared','mapping':'nominal8x index3 replaced by64x or128x; only private hi scratch enlarged512 to8192; 2x/4x unchanged','builds':builds,'toolchain':toolchain(),'host_sha256':sha256(Path('/private/tmp/fatstack-stable-island-final/host')),'baseline_build_record_sha256':sha256(Path('/private/tmp/fatstack-stable-island-final/build.json')),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_hashes':{str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'mpc-skin/plugins/Fatstack/src').glob('*')) if p.is_file()},'cmsis_objects':{x['path']:sha256(Path(x['path'])) for x in cmsis['objects']},'cases':[]}
    # Existing proven ABI/probe adapters, DSP Lab signals and waveform metrics.
    for rate in (48000,96000):
        for name in ('high_sine','wide_noise','transient_train'):
            x=study.fixture(name,rate,.32)
            outputs={}
            for factor in (64,128):
                args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/(str(factor)+'.dylib'))
                outputs[factor],_=study.render(args,x,rate,128,[90,95,12],'8x')
            row={'probe':name,'rate':rate,'frames':len(x),'block':128,'controls':[90,95,12],'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'64_vs128':study.score(outputs[128],outputs[64],rate)}
            # 1x must remain bit exact even though prepare configures the new paths.
            args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'128.dylib')
            a,_=study.render(args,x,rate,128,[90,95,12],'1x')
            args.plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib')
            b,_=study.render(args,x,rate,128,[90,95,12],'1x')
            row['output_sha256']={str(k):__import__('hashlib').sha256(v.tobytes()).hexdigest() for k,v in outputs.items()}
            row['1x_exact']=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32)))
            row['fixed_vs128']={}
            for policy in ('1x','2x','4x','8x'):
                y,_=study.render(args,x,rate,128,[90,95,12],policy)
                row['fixed_vs128'][policy]=study.score(outputs[128],y,rate)
            report['cases'].append(row)
            write_json(OUT/'results.json',report)
            print(name,rate,row['64_vs128']['residual_rms_dbfs'],row['1x_exact'],flush=True)
    # Separate steady coherent diagnostic: not a replacement for complete-output checks.
    # Expose only private measurement types; production source remains untouched.
    p=OUT/'128/LimiterIsland.h';p.write_text(p.read_text().replace('class FatstackLimiterIsland {','struct FatstackLimiterIsland {'))
    cpp=OUT/'diagnostic.cpp'
    cpp.write_text('#include "DynamicsMath.h"\n#include "LimiterIsland.h"\nextern "C" void probe(const double* x,double* y,int n,int f){FatstackLimiterIsland::Path p;p.configure(f);std::array<FatstackLimiterIsland::Frame,128> h{};for(int k=0;k<n;k+=32){for(int j=0;j<32;++j){auto& a=h[(k+j)&127];a.input[0]=a.input[1]=x[k+j];a.knee=.7f;}p.render(h,k,32);for(int j=0;j<32;++j)y[k+j]=p.output[0][j];}}\n')
    cmd=['clang++',*base['flags'],'-I'+str(OUT/'128'),'-shared','-dynamiclib',str(cpp),*[x['path'] for x in cmsis['objects']],'-o',str(OUT/'diagnostic.dylib')]
    subprocess.run(cmd,check=True,capture_output=True)
    report['diagnostic_build']={'command':cmd,'source_sha256':sha256(cpp),'binary_sha256':sha256(OUT/'diagnostic.dylib')}
    import ctypes
    from scipy.integrate import quad
    dll=ctypes.CDLL(str(OUT/'diagnostic.dylib'));ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');dll.probe.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_int]
    N=4096; bin_=997;t=signals.time_axis(48000,2*N)
    x=np.ascontiguousarray(signals.tone(t,48000*bin_/N,1.5),dtype=np.float64)
    knee=float(np.float32(.7))
    def law(v):return v if abs(v)<knee else np.copysign(knee+(1-knee)*np.tanh((abs(v)-knee)/(1-knee)),v)
    a1=quad(lambda phase:law(1.5*np.sin(phase))*np.sin(phase),0,2*np.pi,epsabs=1e-12,points=[np.arcsin(knee/1.5),np.pi-np.arcsin(knee/1.5),np.pi+np.arcsin(knee/1.5),2*np.pi-np.arcsin(knee/1.5)])[0]/np.pi
    diagnostic={'N':N,'warmup_frames':N,'frequency_bin':bin_,'amplitude':1.5,'knee':knee,'analytic_fundamental_amplitude':a1,'policy':'separate coherent steady window after4096 warmup; no fitted gain/delay; theoretical delay32; only fundamental below Nyquist; full-record checks above include startup/tails','factors':{}}
    ideal=a1*np.sin(2*np.pi*bin_*(np.arange(N,2*N)-32)/N)
    diagnostic_outputs={}
    for factor in (1,2,4,8,32,64,128):
        y=np.empty_like(x)
        if factor==1:y[:]=[law(v) for v in x]
        else:dll.probe(x,y,len(x),factor)
        diagnostic_outputs[factor]=y.copy()
        z=y[N:];spectrum=np.fft.rfft(z)/N;spectrum[bin_]=0
        alias_rms=np.sqrt(abs(spectrum[0])**2+2*np.sum(abs(spectrum[1:-1])**2)+abs(spectrum[-1])**2)
        diagnostic['factors'][str(factor)]={'nonfundamental_rms_dbfs':db(float(alias_rms)),'analytic_error_rms_dbfs':db(rms(z-ideal)) if factor!=1 else None}
    diagnostic['64_vs128_whole_record']=study.score(np.repeat(diagnostic_outputs[128][:,None],2,axis=1).astype(np.float32),np.repeat(diagnostic_outputs[64][:,None],2,axis=1).astype(np.float32),48000)
    diagnostic['64_vs128_steady_window']=study.score(np.repeat(diagnostic_outputs[128][N:,None],2,axis=1).astype(np.float32),np.repeat(diagnostic_outputs[64][N:,None],2,axis=1).astype(np.float32),48000)
    diagnostic['whole_record_policy']='Every8192 input/output sample retained, including startup; double diagnostic outputs cast Float for unchanged plugin score contract. Steady4096 window is secondary only.'
    diagnostic['input_sha256']=__import__('hashlib').sha256(x.tobytes()).hexdigest()
    diagnostic['output_sha256']={str(k):__import__('hashlib').sha256(v.tobytes()).hexdigest() for k,v in diagnostic_outputs.items()}
    report['independent_coherent_diagnostic']=diagnostic
    report['conclusion']='64x versus128x is not converged under the existing complete-record peak gate for both high-sine cases. Useful exploratory reference, not a qualified alias/fidelity oracle. Independent steady diagnostic does not override those failures.'
    report['limits']=['6 short synthetic cases; no real material, listening, ARM, actual MPC or CPU measurements','same fixed32-base-frame FIR support and cutoff;64/128 agreement alone cannot exclude common filter bias','independent diagnostic isolates memoryless clip with constant knee, not complete plugin dynamics/control history']
    report.update(worker_id='005',kind='experiment',status='measured',method='Reuse worker001 adapter with128x maximum,8192 scratch for64-frame chunks; whole-record unfitted scoring plus separate analytic constant-knee coherent diagnostic',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/005/reference.py'])
    failed=[(r['probe'],r['rate']) for r in report['cases'] if not r['64_vs128']['screen_pass']]
    report['conclusion']='64x-to128x passes all6 unchanged complete-record screens' if not failed else '64x-to128x failed unchanged screens on '+str(failed)
    report['conclusion']+='; limited cohort convergence only. Shared finite-support filter bias persists, so this does not establish a universal fidelity oracle.'
    report['reference_script_sha256']=sha256(Path(__file__))
    write_json(Path(__file__).with_name('result.json'),report)

if __name__=='__main__':main()
