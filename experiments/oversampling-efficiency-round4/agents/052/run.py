#!/usr/bin/env python3
"""Worker 052 exactness-only recipe; no clocks, network, Git or audio corpus."""
import difflib, hashlib, json, pathlib, re, shutil, subprocess
OWN=pathlib.Path(__file__).resolve().parent
REPO=OWN.parents[3]
STAGE=pathlib.Path('/private/tmp/fatstack-r4-052')
LAB=REPO.parent/'dsp-lab'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
if not (STAGE/'dsp-lab').exists():
 shutil.copytree(LAB,STAGE/'dsp-lab',ignore=shutil.ignore_patterns('.git','__pycache__','*.egg-info','.venv','build','dist'))
private=STAGE/'dsp-lab'
header=private/'src/dsp_lab/include/dsp_lab/runtime_smoothing_dispatch.hpp'
shutil.copy2(OWN/header.name,header)
doc=private/'docs/RUNTIME_DSP.md'
before=(LAB/'docs/RUNTIME_DSP.md').read_text()
doc.write_text(before+'\n'+(OWN/'CONTRACT.md').read_text())
shutil.copy2(OWN/'probe.cpp',private/'tests/cpp/settled_smoothing_dispatch_probe.cpp')
source=pathlib.Path('/private/tmp/fatstack-r3-post-balanced/src/FatstackCore.h')
shutil.copy2(source,STAGE/'FatstackCore.baseline.h')
match=re.search(r'float smoothFloat\(float state, float target, float decay\) \{.*?\n\}',source.read_text(),re.S)
assert match
(STAGE/'production_smooth.inc').write_text(match.group(0)+'\n')
shutil.copy2(OWN/'probe.cpp',STAGE/'probe.cpp')
patch=''
for rel in ['src/dsp_lab/include/dsp_lab/runtime_smoothing_dispatch.hpp','tests/cpp/settled_smoothing_dispatch_probe.cpp']:
 p=private/rel
 patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+rel))
patch+=''.join(difflib.unified_diff(before.splitlines(True),doc.read_text().splitlines(True),fromfile='a/docs/RUNTIME_DSP.md',tofile='b/docs/RUNTIME_DSP.md'))
(OWN/'dsp-lab.patch').write_text(patch)
flags=['clang++','-std=c++17','-O2','-fno-fast-math','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk/usr/include/c++/v1','-I'+str(private/'src/dsp_lab/include'),'-I'+str(STAGE)]
commands=[]
for policy,extra in [('contraction_off',['-ffp-contract=off']),('sdk_default_native',[])]:
 commands.append(flags+extra+[str(STAGE/'probe.cpp'),'-o',str(STAGE/policy)])
lock={'objective':'Bitwise preservation of actual source smoothing arithmetic and caller-owned cadence; no audio fidelity or CPU claim','baseline_source':str(source),'baseline_sha256':sha(source),'shared_smoothing_sha256':sha(private/'src/dsp_lab/include/dsp_lab/runtime_smoothing.hpp'),'candidate_header_sha256':sha(header),'probe_sha256':sha(OWN/'probe.cpp'),'patch_sha256':sha(OWN/'dsp-lab.patch'),'commands':commands,'conditions':{'rates':[8000,44100,48000,96000,192000],'callbacks':[1,37,128,511],'internal_chunks':64,'frames_per_case':32768,'no_gain_delay_fitting':True,'comparisons':'every emitted control state, startup through tail; bitwise including signed zero'}}
save(OWN/'LOCK-build-sdk.json',lock)
results={}
for command,policy in zip(commands,['contraction_off','sdk_default_native']):
 subprocess.run(command,check=True,capture_output=True,text=True)
 out=subprocess.run([str(STAGE/policy)],capture_output=True,text=True)
 results[policy]={'returncode':out.returncode,'scalars':json.loads(out.stdout),'binary_sha256':sha(STAGE/policy),'stderr':out.stderr}
# Existing shared runtime regression suite, same private tree; no consumer build claim.
runtime_command=flags+['-ffp-contract=off',str(private/'tests/cpp/runtime_test.cpp'),'-o',str(STAGE/'runtime_test')]
subprocess.run(runtime_command,check=True,capture_output=True,text=True)
runtime=subprocess.run([str(STAGE/'runtime_test')],capture_output=True,text=True)
results['existing_runtime_suite']={'command':runtime_command,'returncode':runtime.returncode,'stdout':runtime.stdout,'stderr':runtime.stderr}
result={'worker':'052','task':'Control smoothing settled-state dispatch preserving cadence','status':'bounded kernel and control-cadence prototype passed' if all(v['returncode']==0 for v in results.values()) else 'failed','private_dsp_lab_tree':str(private),'reproducible_patch':'dsp-lab.patch','lock':'LOCK-build-sdk.json','recipe':'run.py','results':results,'failures':[],'negative_witnesses':['A state==target shortcut loses signed-zero behavior: smoothFloat(-0,+0,.5) returns +0.','An apparent exact fixed point under coefficient 1 changes under coefficient .5; cache invalidates by coefficient bits.'],'limits':['No complete corrected CMSIS consumer was rebuilt or rendered: this is a control-arithmetic/scheduling probe extracted from that actual baseline source.','Six independent awake/sleep schedules are synthetic caller inputs, not actual plugin gate recordings.','No CPU clocks, ARM execution, hardware, listening, audio fidelity, reset-state serialization or production adoption.','Floating environment changes require explicit invalidation; floating exception flags/traps/errno side effects are outside the contract.','No numerical speedup inferred from skipped arithmetic: bitwise key checks and branches may cost more than FMA.','Generic delta/decay variants are provided by the existing shared API but this new dispatch probe exercises production fusedDecay/stagnation plus fusedDecay/none only.','Per-call control prefixes compare exactly online; this is not a full audio prefix-causality proof.'],'hashes':{'run.py':sha(OWN/'run.py'),'probe.cpp':sha(OWN/'probe.cpp'),'runtime_smoothing_dispatch.hpp':sha(OWN/'runtime_smoothing_dispatch.hpp'),'dsp-lab.patch':sha(OWN/'dsp-lab.patch')},'no_jobs_remaining':True}
save(OWN/'result.json',result)
print(json.dumps(result,indent=2))
