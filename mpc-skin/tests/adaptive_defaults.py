#!/usr/bin/env python3
"""Build the default MPC profile and compare its complete renders to a qualified candidate.

All compiled/cache/media scratch is owned by DSP Lab's temporary workspace.
Only source, scalar checks, identities and failure diagnostics are retained.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sdk',type=Path,required=True)
    p.add_argument('--sdk-python',type=Path,required=True)
    p.add_argument('--cmsis',type=Path,required=True)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    report={'status':'running','baseline_sha256':sha256(a.baseline),'checks':[],
            'source_sha256':{str(f.relative_to(ROOT)):sha256(f) for f in
                (ROOT/'mpc-skin/plugins/Fatstack/src').glob('*') if f.is_file()}}
    def run(command,env=None):
        q=subprocess.run(list(map(str,command)),capture_output=True,text=True,env=env)
        report['checks'].append({'command':list(map(str,command)),
            'returncode':q.returncode,'diagnostics':(q.stdout+q.stderr)[-5000:]})
        write_json(a.output,report)
        if q.returncode: raise RuntimeError(q.stdout+q.stderr)
    try:
        with audio_workspace() as work:
            report['scratch']=str(work)
            env=dict(os.environ,ZIG_LOCAL_CACHE_DIR=str(work/'zig-local'),
                     ZIG_GLOBAL_CACHE_DIR=str(work/'zig-global'),PYTHONDONTWRITEBYTECODE='1')
            stage=work/'Fatstack'
            run([sys.executable,ROOT/'scripts/build_mpc.py','--sdk',a.sdk,'--sdk-python',a.sdk_python,
                 '--cmsis',a.cmsis,'--stage',stage],env)
            manifest=json.loads((stage/'build/fir-backends.json').read_text())
            assert manifest['processing_profile'].startswith('adaptive limiter island'),manifest
            report['processing_profile']=manifest['processing_profile']
            report['backends']=manifest['backends']
            extension='.dylib' if sys.platform=='darwin' else '.dll' if sys.platform=='win32' else '.so'
            candidate=stage/('build/native/fatstack'+extension)
            report['artifacts']={str(f.relative_to(stage)):sha256(f) for f in
                (stage/'build').rglob('*') if f.suffix in ('.so','.dylib','.dll')}
            common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math',
                    '-I'+str(get_include()),'-I'+str(a.sdk/'framework')]
            if sys.platform=='darwin':
                common+=['-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
            host=work/'counter-host'
            run([*common,ROOT/'mpc-skin/tests/adaptive_defaults_host.cpp','-o',host],env)
            for name in ['preset_host','oversampling_menu_host','mix_popup_host']:
                source=ROOT/'mpc-skin/tests'/(name+'.cpp')
                if not source.exists(): continue
                binary=work/name
                run([*common,source,'-o',binary],env)
                run([binary,candidate],env)
            # Exercise the adaptive source graph too: the ordinary source-only
            # core checks compile the legacy comparison profile without macros.
            native=manifest['kernels']['native']
            fir_flags=['-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1',
                       '-DFATSTACK_FIR_BACKEND=2',*native['f64']['defines'],
                       *native['f64']['include_flags']]
            objects=[obj['path'] for precision in ('f64','f32')
                     for obj in native[precision]['objects']]
            for name in ['lifecycle','features','autogain','meter_clipping']:
                binary=work/name
                run([*common,*fir_flags,ROOT/'mpc-skin/tests'/(name+'.cpp'),
                     *objects,'-o',binary],env)
                run([binary],env)
            report['comparisons']=[]
            for profile,worker in [('sparse','059'),('biased','060'),('automation','061')]:
                source=ROOT/'experiments/oversampling-efficiency-round4/agents'/worker/'recipe.py'
                spec=importlib.util.spec_from_file_location('defaults_'+profile,source)
                module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
                for rate in [8000,44100,48000,96000]:
                    x=module.workload(rate)[0]
                    for block in [1,37,128,511]:
                        for ceiling in [1,2,4,8]:
                            outputs=[];traces=[]
                            for lib in [a.baseline,candidate]:
                                trace=work/'trace.json'
                                outputs.append(render_float32([str(host),str(lib),str(rate),str(block),
                                    str(ceiling),str(int(profile=='automation')),str(len(x)),str(trace)],x))
                                traces.append(json.loads(trace.read_text()))
                            words=int(np.count_nonzero(outputs[0].view(np.uint32)!=outputs[1].view(np.uint32)))
                            row={'profile':profile,'rate':rate,'block':block,'ceiling':ceiling,
                                 'unequal_words':words,'finite':bool(np.isfinite(outputs[1]).all()),
                                 'trace_exact':traces[0]==traces[1],
                                 'output_sha256':__import__('hashlib').sha256(outputs[1].tobytes()).hexdigest()}
                            report['comparisons'].append(row)
                            assert words==0 and row['finite'] and row['trace_exact'],row
                    write_json(a.output,report)
                    print(profile,rate,len(report['comparisons']),'exact',flush=True)
            report['status']='PASS'
    except BaseException as exc:
        report.update(status='FAIL',error=repr(exc))
        raise
    finally:
        report['scratch_removed']=not Path(report.get('scratch','/nonexistent')).exists()
        write_json(a.output,report)

if __name__=='__main__': main()
