"""Untimed bounded native transport negative controls; all transient artifacts private."""
from pathlib import Path
import difflib, hashlib, importlib.util, json, shutil, subprocess, sys
import numpy as np
from dsp_lab.provenance import sha256, write_json, toolchain
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
TMP=Path('/private/tmp/fatstack-r3-089')
PY=Path('/private/tmp/fatstack-1.3-release-venv/bin/python')
HARNESS=ROOT/'experiments/oversampling-fidelity-round3/coordinator/cpu.py'
BASE=Path('/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py')
STAGE=TMP/'dsp-lab/src/dsp_lab/hosts.py'
# A rerun uses the retained full staged source, avoiding mutable upstream reconstruction.
if not STAGE.exists():
    STAGE.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(OUT/'proposal/hosts.py', STAGE)
spec=importlib.util.spec_from_file_location('private_hosts089',STAGE)
hosts=importlib.util.module_from_spec(spec);spec.loader.exec_module(hosts)
TMP.mkdir(parents=True,exist_ok=True)
invalid=TMP/'invalid.dylib'; invalid.write_text('deliberately invalid native plugin\n')
missing=TMP/'missing-symbol.dylib'
build=['clang','-dynamiclib',str(OUT/'missing.c'),'-o',str(missing)]
p=subprocess.run(build,capture_output=True,text=True,check=True)
write_json(OUT/'build.json',dict(command=build,stdout=p.stdout,stderr=p.stderr,returncode=p.returncode))
records=[]
common=[str(PY),str(HARNESS),'--quality-only','--workloads','quiet_bass','--blocks','128','--ceilings','1x']
fixed=Path('/private/tmp/fatstack-stable-island-final/island.dylib')
for repeat in range(2):
    runroot=TMP/f'run-{repeat}'
    # Fresh directories each invocation; preserve prior invocations.
    serial=0
    while runroot.exists():
        serial+=1;runroot=TMP/f'run-{repeat}-{serial}'
    runroot.mkdir()
    stale=runroot/'stale';stale.mkdir()
    sentinel=stale/'quality.json';sentinel.write_text('{"status":"complete","sentinel":"preserve"}\n')
    before=sha256(sentinel)
    for mode,lib in [('stale',invalid),('invalid_library',invalid),('missing_symbol',missing),('missing_library_preflight',TMP/'absent.dylib')]:
        output=stale if mode=='stale' else runroot/mode
        cmd=common+['--candidate','bad='+str(lib),'--fixed','bad='+str(fixed),'--output',str(output)]
        p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=35)
        files={f.name:dict(sha256=sha256(f),record=json.loads(f.read_text())) for f in output.glob('*.json')}
        records.append(dict(mode=mode,repeat=repeat,command=cmd,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr,files=files,stale_preserved=sha256(sentinel)==before))
# 1024 frames meets native host preflight; ramp is numeric transport data, not music.
x=np.linspace(-.01,.01,2048,dtype='<f4').reshape(1024,2)
partial=[str(PY),'-c',"import sys; b=sys.stdin.buffer.read(); sys.stdout.buffer.write(b[:8]); sys.stderr.write('intentional partial output\\n')"]
echo=[str(PY),'-c','import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())']
transport=[]
for repeat in range(2):
    try: hosts.render_float32(partial,x,structured_errors=True)
    except hosts.RenderTransportError as exc: transport.append(dict(mode='partial_output',repeat=repeat,receipt=exc.receipt))
    else: raise AssertionError('Partial output accepted')
# Legacy types and successful bytes stay compatible with both old signatures.
checks={}
checks['legacy_success_exact']=np.array_equal(hosts.render_float32(echo,x),x)
checks['captured_success_exact']=np.array_equal(hosts.render_float32(echo,x,capture_stderr=True),x)
checks['structured_success_exact']=np.array_equal(hosts.render_float32(echo,x,structured_errors=True),x)
try: hosts.render_float32(partial,x,capture_stderr=True)
except ValueError as exc: checks['legacy_partial_ValueError']=str(exc)=='Invalid candidate output length'
for r in records:
    assert r['returncode']!=0 and r['stale_preserved']
    if r['mode']=='stale': assert list(r['files'])==['quality.json']
    else:
        f=r['files']['FAILURE.json']['record']
        assert f['status']=='failed' and f['cpu_comparisons_complete']==0
        assert r['files'].get('quality.json',{}).get('record',{}).get('status')!='complete'
        if r['mode'] in ('invalid_library','missing_symbol'): assert f['stderr']
for t in transport:
    assert t['receipt']['stage']=='length' and t['receipt']['actual_bytes']==8 and t['receipt']['expected_bytes']==8192
    assert 'intentional partial output' in t['receipt']['stderr']
assert all(checks.values())
write_json(OUT/'raw-receipts.json',dict(timing_requested=False,coordinator=records,transport=transport,compatibility=checks))
# Preserve older failure records and immutable test input identities.
prior=ROOT/'experiments/oversampling-near1x-round2/agents/099/negative-controls.json'
shutil.copyfile(prior,OUT/'prior099-negative-controls.json')
proposal=OUT/'proposal';proposal.mkdir(exist_ok=True)
shutil.copyfile(STAGE,proposal/'hosts.py')
doc=TMP/'dsp-lab/docs/api/structured_renderer_errors.md'
if doc.exists(): shutil.copyfile(doc,proposal/'structured_renderer_errors.md')
patch=''.join(difflib.unified_diff(BASE.read_text().splitlines(True),STAGE.read_text().splitlines(True),fromfile='a/src/dsp_lab/hosts.py',tofile='b/src/dsp_lab/hosts.py'))
patch+=''.join(difflib.unified_diff([], (proposal/'structured_renderer_errors.md').read_text().splitlines(True),fromfile='/dev/null',tofile='b/docs/api/structured_renderer_errors.md'))
(OUT/'structured-errors-dsp-lab.patch').write_text(patch)
paths=[Path(__file__),OUT/'missing.c',HARNESS,BASE,STAGE,prior,OUT/'raw-receipts.json',OUT/'structured-errors-dsp-lab.patch']
write_json(OUT/'result.json',dict(worker_id='089',question='Test current native host stale output, invalid library, partial output and missing symbols with structured errors',kind='negative_control_and_private_api_proposal',status='completed_four_modes_rejected',method='Two real process repetitions per mode; actual native host for library/symbol errors and actual short stdout process for partial-output transport. Actual coordinator stale/preflight controls. No timing.',commands=[build,[str(PY),str(Path(__file__))]],source_hashes={str(p):sha256(p) for p in paths},binary_hashes={str(p):sha256(p) for p in [missing,invalid,fixed,Path('/private/tmp/fatstack-stable-island-final/host')]},input_hashes={'numeric_float32_stereo':hashlib.sha256(x.tobytes()).hexdigest()},shared_dependency={'installed':toolchain(),'base_private_hosts':str(BASE),'base_sha256':sha256(BASE),'stage':str(STAGE),'stage_sha256':sha256(STAGE)},scalar_metrics={'primary_failure_modes':4,'repetitions_per_mode':2,'supplemental_missing_library_preflight_runs':2,'actual_coordinator_failures':len(records),'structured_partial_failures':len(transport),'compatibility_checks_passed':sum(checks.values()),'cpu_comparisons':0},failures=[{'mode':r['mode'],'repeat':r['repeat'],'returncode':r['returncode'],'failure':r['files'].get('FAILURE.json',{}).get('record'),'stderr':r['stderr']} for r in records]+transport,conclusion='All four bounded modes rejected; stale sentinel preserved. Current coordinator fixes prior missing-library receipt and captured stderr gaps. Partial output still raises unstructured ValueError in existing API; private opt-in structured_errors preserves diagnostics and legacy calls. No production integration.',limitations=['Stale output is rejected by CLI before a receipt directory is created; external raw-receipts.json retains its stderr and exit2 without touching stale evidence.','Private extension is not wired into current coordinator or installed package.','Partial-output case is a synthetic external renderer, not a fabricated plugin; native library controls execute actual host.','Current coordinator private baseline is mutable; frozen hashes/sources retained.','No DSP fidelity, CPU timing, listening, hardware, timeout/cancellation or production readiness claim.'],runnable_artifact_path=str(Path(__file__))))
print(json.dumps({'status':'complete','coordinator_rejections':len(records),'partial_rejections':len(transport),'compatibility':checks}))
