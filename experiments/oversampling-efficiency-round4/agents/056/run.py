from pathlib import Path
import shutil, subprocess, hashlib, json, difflib
agent=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-056')
if stage.exists(): raise RuntimeError('Fresh stage required; preserve existing result')
parent=Path('/private/tmp/fatstack-r3-post-balanced/dsp-lab')
shutil.copytree(parent,stage/'dsp-lab')
inc=stage/'dsp-lab/src/dsp_lab/include/dsp_lab'
shutil.copy2(agent/'header.hpp',inc/'runtime_causal_prefix_mask.hpp')
shutil.copy2(agent.parent/'006/header.snapshot.hpp',inc/'runtime_lived_unsafe_extrema.hpp')
docs=stage/'dsp-lab/docs';docs.mkdir(exist_ok=True)
shutil.copy2(agent/'CONTRACT.md',docs/'CAUSAL_PREFIX_MASK.md')
patch=''
for rel in ['src/dsp_lab/include/dsp_lab/runtime_causal_prefix_mask.hpp','src/dsp_lab/include/dsp_lab/runtime_lived_unsafe_extrema.hpp','docs/CAUSAL_PREFIX_MASK.md']:
 patch+=''.join(difflib.unified_diff([], (stage/'dsp-lab'/rel).read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+rel))
(agent/'dsp-lab.patch').write_text(patch)
commands=[];results={}
for policy,flags in [('contraction_off',['-ffp-contract=off','-fno-fast-math']),('compiler_default',[])]:
 cmd=['clang++','-std=c++17','-O2',*flags,'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I',str(inc.parent),str(agent/'probe.cpp'),'-o',str(stage/policy)]
 commands.append(cmd);subprocess.run(cmd,check=True);results[policy]=json.loads(subprocess.check_output([str(stage/policy)]))
hashes={str(p.relative_to(agent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in agent.iterdir() if p.is_file() and p.name!='result.json'}
out={'worker':'056','status':'private_DSP_Lab_probe_complete','distinct_from_006':'006 retains lived observation history; this adds chronological per-sample masks, earliest event and prefix/future perturbation invariants. 038 caches events, not mask decisions.','commands':commands,'policies':results,'hashes':hashes,'source_tree':str(stage/'dsp-lab'),'jobs_remaining':False,'limits':['Standalone mechanism, not complete plugin integration or audio preservation','Callback causality is a documented precondition; generic API cannot prevent caller future reads','No CPU timing, hardware, ARM, listening, package closure or fidelity-over-1x evidence','Known 8 kHz Color, 44.1 kHz startup and high-frequency response failures unchanged','No production, pins, FIR gain, IDs, Output trim or latency edits']}
(agent/'result.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out['policies']))
