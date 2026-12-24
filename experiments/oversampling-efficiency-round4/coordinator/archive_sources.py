"""Preserve this Fatstack experiment's source deltas before temporary stages expire."""
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
import subprocess,shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=HERE/'reconstruction';assert not OUT.exists();OUT.mkdir()
PIN='a88aeb1fca6d05d12e6ce8818a9e3cb279d9127a';BASE='180d1cca7fcc454ef07cc7e8c1f64539f8f36bc9';STAGE=Path('/private/tmp/fatstack-r4-transparency-holds');PUBLIC=get_include()/'dsp_lab';TARGET=STAGE/'dsp-lab/src/dsp_lab/include/dsp_lab'
manifest={'base_main':BASE,'public_dsp_lab_pin':PIN,'basis':'Installed pinned public header bytes; verify recorded base hashes before applying deltas. Wrapper base is main MPC source tree copied into an isolated src directory.','headers':{},'wrapper_long':{},'wrapper_support':{},'limits':['Reconstruction source only, not promotion approval.','No vendor binary, generated audio or dense output array is bundled.','SDK/CMSIS source pins, compiler commands and object hashes are retained in study records; rebuild those prerequisites.','Scripts retain historical absolute stage paths and need explicit new paths in a fresh environment.','Documentation/examples snapshots are copied into the actual private DSP Lab tree when recreating the proposal.']}
def delta(base,target,label):
 args=['diff','-u','--label','a/'+label,'--label','b/'+label,str(base)if base is not None else'/dev/null',str(target)];p=subprocess.run(args,capture_output=True,text=True);assert p.returncode in [0,1];return p.stdout
patch=''
for p in sorted(TARGET.glob('*.hpp')):
 old=PUBLIC/p.name;manifest['headers'][p.name]={'base_sha256':sha256(old)if old.exists()else None,'target_sha256':sha256(p)}
 patch+=delta(old if old.exists()else None,p,'src/dsp_lab/include/dsp_lab/'+p.name)
(OUT/'dsp-lab-from-public-pin.patch').write_text(patch)
patch='';production=ROOT/'mpc-skin/plugins/Fatstack/src'
for p in sorted((STAGE/'long/src').iterdir()):
 if not p.is_file()or p.suffix not in ['.h','.hpp','.cpp']:continue
 old=production/p.name;manifest['wrapper_long'][p.name]={'base_sha256':sha256(old)if old.exists()else None,'target_sha256':sha256(p)};patch+=delta(old if old.exists()else None,p,'src/'+p.name)
(OUT/'fatstack-long-from-main.patch').write_text(patch);patch=''
for p in sorted((STAGE/'support/src').iterdir()):
 if not p.is_file()or p.suffix not in ['.h','.hpp','.cpp']:continue
 manifest['wrapper_support'][p.name]=sha256(p);patch+=delta(STAGE/'long/src'/p.name,p,'src/'+p.name)
(OUT/'fatstack-support-from-long.patch').write_text(patch)
for path in (STAGE/'dsp-lab/docs/proposals').glob('*.md'):
 (OUT/'dsp-lab-docs').mkdir(exist_ok=True);shutil.copyfile(path,OUT/'dsp-lab-docs'/path.name)
for name in ['runtime_planned_history.cpp','runtime_lti_variation_guard.cpp']:
 (OUT/'dsp-lab-examples').mkdir(exist_ok=True);shutil.copyfile(STAGE/'dsp-lab/examples'/name,OUT/'dsp-lab-examples'/name)
import dsp_lab.hosts
transport=Path('/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py');(OUT/'diagnostic-transport.patch').write_text(delta(Path(dsp_lab.hosts.__file__),transport,'src/dsp_lab/hosts.py'))
manifest['transport']={'base_sha256':sha256(dsp_lab.hosts.__file__),'target_sha256':sha256(transport)};manifest['retained_files']={str(p.relative_to(OUT)):sha256(p)for p in OUT.rglob('*')if p.is_file()};write_json(OUT/'manifest.json',manifest)
(OUT/'README.md').write_text('''# Reconstructing the experimental source

These plaintext deltas preserve the measured code after temporary build stages are removed. They are research snapshots, not a proposed production upgrade. Check `manifest.json` base hashes before applying anything.

Use an isolated copy of DSP Lab at the recorded public pin. Apply `dsp-lab-from-public-pin.patch` from its root, then copy the retained proposal docs and runnable examples into that tree. Build a private wheel and verify the resulting header hashes. The optional captured-stderr Python transport has its own separate patch; it is not part of runtime-header wheel qualification.

For the Fatstack wrapper, copy the main commit's `mpc-skin/plugins/Fatstack/src` into an isolated `src` directory. Apply `fatstack-long-from-main.patch` from that stage root. A second isolated copy plus `fatstack-support-from-long.patch` reconstructs the support-derived eligibility version. Verify every target hash.

The recorded compiler commands specify the macros, SDK, CMSIS include paths and eight vendor objects. Those binaries are not bundled. Rebuild prerequisite objects from the recorded source pins/recipes and use explicit new paths; do not silently fall back to another SDK, wheel or object set. The main source tree, SDK and shared DSP Lab checkout were not modified by this study.

All output metrics, source/binary identities and failure limits remain in the study reports. Rebuilding source is separate from reproducing numerical evidence, CPU timings, target execution or listening acceptance.
''')
print(len(manifest['headers']),len(manifest['wrapper_long']),len(manifest['wrapper_support']))
