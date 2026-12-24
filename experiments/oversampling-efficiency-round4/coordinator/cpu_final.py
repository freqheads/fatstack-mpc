"""Fatstack fourth-round kernel-matched CPU matrix using shared timing and retained ABI recipes."""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import subprocess
from types import SimpleNamespace
from functools import partial

from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('fatstack002', ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)
study = recipe.study

def fatstack_workload(name, rate):
    x, controls = recipe.workload('busy_transients' if name == 'mono_hot' else name, rate)
    if name == 'mono_hot':
        x[:, 1] = x[:, 0]
    return x, controls


# Optional failure capture is a private DSP Lab proposal, not local transport.
DIAGNOSTIC_HOSTS=Path('/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py')
spec_hosts=importlib.util.spec_from_file_location('r3_diagnostic_hosts',DIAGNOSTIC_HOSTS)
hosts=importlib.util.module_from_spec(spec_hosts);spec_hosts.loader.exec_module(hosts)
study.render_float32=partial(hosts.render_float32,capture_stderr=True)

def main(workload_names=None, profile_description=None, entry_recipe=None):
    workload_names = workload_names or ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot']
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--host',type=Path,default=Path('/private/tmp/fatstack-stable-island-final/host'))
    parser.add_argument('--parent',type=Path,default=Path('/private/tmp/fatstack-r4-001/off/adaptive.dylib'))
    parser.add_argument('--candidate',action='append',required=True)
    parser.add_argument('--fixed',action='append',required=True,help='name=/path matching each adaptive candidate')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--workloads',nargs='+',choices=workload_names,default=workload_names)
    parser.add_argument('--blocks',nargs='+',type=int,default=[128,511])
    parser.add_argument('--ceilings',nargs='+',choices=['1x','2x','4x','8x'],default=['8x'])
    parser.add_argument('--baselines',nargs='+',choices=['released1x','1x','2x','4x','8x','parent'],default=['released1x','1x','2x','4x','8x'])
    parser.add_argument('--pairs',type=int,default=4)
    parser.add_argument('--phase',choices=['interim','final'],default='final')
    parser.add_argument('--quality-only',action='store_true')
    parser.add_argument('--quiet-window-confirmed',action='store_true')
    args=parser.parse_args()
    if min(args.pairs,*args.blocks)<1:parser.error('positive pair/block counts required')
    if not args.quality_only and not args.quiet_window_confirmed:parser.error('timing requires coordinator-confirmed quiet window')
    if args.output.exists():parser.error('fresh output required; existing records preserved')
    args.output.mkdir(parents=True)
    stage='preflight';quality=[];times=[];metadata={}
    try:
        candidates={};fixed={}
        for items,mapping in [(args.candidate,candidates),(args.fixed,fixed)]:
            for item in items:
                name,path=item.split('=',1)
                if not name or name in mapping:raise ValueError('Unique nonempty candidate/fixed labels required')
                mapping[name]=Path(path).resolve(strict=True)
        if set(candidates)!=set(fixed):raise ValueError('Each adaptive candidate requires exactly one explicit kernel-matched fixed baseline')
        current=args.host.resolve(strict=True).parent
        released=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
        binaries={**candidates,**{n+':fixed':p for n,p in fixed.items()},'host':args.host,'released':released,'parent':args.parent.resolve(strict=True)}
        metadata={'phase':args.phase,'source_commit':'180d1cca7fcc454ef07cc7e8c1f64539f8f36bc9','platform':platform.platform(),'rate':48000,
            'candidate_arithmetic_policy':'Retained study recipes explicitly use -ffp-contract=off and -fno-fast-math. SDK build.py default contraction is distinct; these results do not qualify another arithmetic policy.',
            'released_anchor_policy':'Actual released1x artifact is measured directly. Its binary identity is retained; identical compiler policy is not assumed from SDK defaults.',
            'timing_requested':not args.quality_only,'candidate_fixed_mapping':{n:str(p)for n,p in fixed.items()},
            'baseline_scope':'Explicit per-candidate optimized fixed1/2/4/8; same kernels/filter/topology with controller disabled. Shared core, histories and copy costs retained. Released1x is actual product. Fixed baselines are NOT released full-core oversampling factors.',
            'preservation_scope':'Adaptive versus its own same-factor optimized fixed path; full original cold stereo output, no fitting/trimming/normalization. Independent fidelity-over1x remains a separate gate.',
            'cost_scope':('Historical Run.process: input deinterleave, peak scan, plugin call, mode accounting; setup/output interleave excluded; no subtraction.' if current==Path('/private/tmp/fatstack-stable-island-final') else 'Supplemental prepacked planar plugin process call plus cursor; input packing/peak scan/mode accounting excluded.16byte input start alignment qualified; no subtraction.'), 'campaign':'oversampling-efficiency-round4', 'host_source_sha256':(sha256(ROOT/'experiments/oversampling-efficiency-round4/coordinator/process_call_host_final.cpp') if current.name=='fatstack-r4-process-host-final' else sha256(ROOT/'experiments/oversampling-efficiency-round4/coordinator/process_call_host.cpp') if current.name=='fatstack-r4-process-host-trace' else sha256(ROOT/'experiments/stable-oversampling/auto_host.cpp')), 'host_included_base_sha256':sha256(ROOT/'experiments/adaptive-oversampling/host.cpp'),
            'checksum_scope':'End output buffer sum may include a stale suffix after a partial callback; finite/optimizer guard only, not a complete-record hash. Full output and wrapped processing are qualified separately.',
            'source_commit_scope':'Base main commit; experimental source/header identities are bound by final-source-lock.json and binary hashes.',
            'final_source_lock_sha256':sha256(ROOT/'experiments/oversampling-efficiency-round4/coordinator/final-source-lock.json'),
            'runtime_headers_origin':'Candidate-specific unpublished private DSP Lab package; artifact/source hashes live in final source lock. Python infrastructure pin below is not a claim those candidate headers are published.',
            'parent_baseline_scope':'If requested, direct paired prior adaptive prototype at the same selected ceiling; fixed comparisons retain separate labels.',
            'controls':'Workload recipe,AutoGainoff,Mix100percent,Output0dB','warmup':'3complete clips+64callbacks, then one complete callback-cycle continuous state',
            'additional_profile':profile_description or 'mono_hot duplicates original busy_transients left into right; original four asymmetric inputs retained',
            'entry_recipe_sha256':sha256(Path(entry_recipe)) if entry_recipe else None,
            'recipe_sha256':sha256(Path(__file__)),'fixture_recipe_sha256':sha256(Path(recipe.__file__)),
            'private_diagnostic_hosts':{'path':str(DIAGNOSTIC_HOSTS),'sha256':sha256(DIAGNOSTIC_HOSTS)},
            'dsp_lab_pin':(ROOT/'requirements-dsp-lab.txt').read_text().strip(),
            'binaries':{n:{'path':str(p),'sha256':sha256(p)}for n,p in binaries.items()},
            'limits':['Native Mac only; no MPC CPU/deadline/listening qualification.','No numeric CPU or hearing cutoff approved.','Selected counters are not complete physical-path telemetry.','Machine-wide exclusivity not established; own campaign held for timing.','Cold preservation and warm timing schedules are distinct; reference fidelity separately validated.']}
        write_json(args.output/'PLAN.json',metadata)
        stage='quality';write_json(args.output/'quality.json',{**metadata,'status':'running','cases':quality})
        for workload in args.workloads:
            x,controls=fatstack_workload(workload,48000)
            for block in args.blocks:
                for ceiling in args.ceilings:
                    for name,binary in candidates.items():
                        ref,_=study.render(SimpleNamespace(output=current,plugin=fixed[name]),x,48000,block,controls,ceiling)
                        y,trace=study.render(SimpleNamespace(output=current,plugin=binary),x,48000,block,controls,ceiling)
                        quality.append({'candidate':name,'workload':workload,'block':block,'ceiling':ceiling,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'metrics':study.score(ref,y,48000),'trace':trace})
                        write_json(args.output/'quality.json',{**metadata,'status':'running','cases':quality})
        write_json(args.output/'quality.json',{**metadata,'status':'complete','cases':quality})
        if args.quality_only:return
        stage='cpu';write_json(args.output/'cpu.json',{**metadata,'status':'running','cases':times})
        for workload in args.workloads:
            x,controls=fatstack_workload(workload,48000)
            for block in args.blocks:
                for ceiling in args.ceilings:
                    for name,binary in candidates.items():
                        for baseline in args.baselines:
                            pairs=[]
                            for order in paired_order(args.pairs):
                                pair={'order':list(order),'load_average_before':list(os.getloadavg())}
                                for label in order:
                                    plugin=(released if baseline=='released1x'else args.parent if baseline=='parent'else fixed[name])if label=='reference'else binary
                                    policy=('1x'if baseline=='released1x'else ceiling if baseline=='parent'else baseline)if label=='reference'else ceiling
                                    cmd=study.command(SimpleNamespace(output=current,plugin=plugin),'benchmark',48000,block,controls,policy,False,len(x),math.ceil(len(x)/block))
                                    run=subprocess.run(cmd,input=x.tobytes(),capture_output=True,check=True)
                                    pair[label]=json.loads(run.stdout);pair[label+'_command']=cmd;pair[label+'_stderr']=run.stderr.decode(errors='replace')
                                pair['load_average_after']=list(os.getloadavg());pairs.append(pair)
                            times.append({'candidate':name,'workload':workload,'block':block,'ceiling':ceiling,'baseline':baseline,'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'timing':summarize_pairs(pairs),'cpu_ratios':[p['candidate']['cpu_seconds']/p['reference']['cpu_seconds']for p in pairs]})
                            write_json(args.output/'cpu.json',{**metadata,'status':'running','cases':times});print(workload,name,ceiling,baseline,flush=True)
        write_json(args.output/'cpu.json',{**metadata,'status':'complete','cases':times})
    except Exception as exc:
        stderr=getattr(exc,'stderr',None)
        if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
        write_json(args.output/'FAILURE.json',{'status':'failed','stage':stage,'exception_type':type(exc).__name__,'message':str(exc),'stderr':stderr,'stderr_unavailable_reason':None if stderr is not None else'No captured subprocess stderr on this exception; preflight/OS/output validation can fail before a child diagnostic exists.','quality_cases_complete':len(quality),'cpu_comparisons_complete':len(times)})
        raise

if __name__=='__main__':main()
