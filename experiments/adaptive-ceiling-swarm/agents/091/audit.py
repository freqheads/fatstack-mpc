"""Run with /private/tmp/fatstack-1.3-release-venv/bin/python; no compilation/timings."""
import json, re, subprocess
from pathlib import Path
from importlib import metadata
from dsp_lab.provenance import sha256, toolchain, write_json
ROOT=Path(__file__).resolve().parents[4]
CAP=Path('/private/tmp/fatstack-stable-island-final')
CMSIS=ROOT.parent/'CMSIS-DSP'
CB=Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json')
b=json.loads((CAP/'build.json').read_text());c=json.loads(CB.read_text())
def check(path, expected):
 p=Path(path); actual=sha256(p) if p.is_file() else None
 return {'path':str(p),'expected_sha256':expected,'actual_sha256':actual,'matches':actual==expected}
source=[check(ROOT/k,v) for k,v in b['source_files'].items()]
binaries=[check(CAP/(k+'.dylib'),v['sha256']) for k,v in b['variants'].items()]
objects=[check(x['path'],x['sha256']) for x in c['objects']]
cmsis_sources=[check(CMSIS/k,v) for k,v in c['source_files_sha256'].items()]
links=[{'path':k,'record_matches_cmsis_build':v==next((x['sha256'] for x in c['objects'] if x['path']==k),None),'actual_matches':Path(k).is_file() and sha256(Path(k))==v} for k,v in b['cmsis_objects'].items()]
host=check(CAP/'host',b['host']['sha256']);host_source=check(ROOT/'experiments/stable-oversampling/auto_host.cpp',b['host']['source_sha256'])
pin=re.search(r'@([0-9a-f]{40})', (ROOT/'requirements-dsp-lab.txt').read_text())[1]
direct=json.loads(metadata.distribution('freqheads-dsp-lab').read_text('direct_url.json'))
installed=toolchain()
flags=[]
for name,row in b['variants'].items():
 cmd=row['command']; flags.append({'variant':name,'ffp_contract_off':'-ffp-contract=off' in cmd,'no_fast_math':'-fno-fast-math' in cmd,'backend_2':'-DFATSTACK_FIR_BACKEND=2' in cmd,'cmsis_objects_all_linked':all(x['path'] in cmd for x in c['objects']),'experimental_defines':[x for x in cmd if x.startswith('-DFATSTACK_')]})
csflags=[{'ffp_contract_off':'-ffp-contract=off' in x['argv'],'no_fast_math':'-fno-fast-math' in x['argv']} for x in c['commands']]
summary={key:{'count':len(rows),'matched':sum(x['matches'] for x in rows)} for key,rows in [('plugin_sources',source),('binaries',binaries),('cmsis_objects',objects),('cmsis_sources',cmsis_sources)]}
report={'worker_id':'091','question':'Independent actual source-to-binary provenance audit including CMSIS objects and DSP Lab pin','kind':'audit','status':'measured','method':'Read-only rehash using dsp_lab.provenance.sha256; compare recorded artifacts, current source, object-link argv and dependency metadata. No rebuild or timing.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/091/audit.py'],'records_sha256':{str(CAP/'build.json'):sha256(CAP/'build.json'),str(CB):sha256(CB)},'scalar_results':summary,'source_binary_checks':{'plugin_sources':source,'binaries':binaries,'cmsis_objects':objects,'cmsis_sources':cmsis_sources,'object_record_links':links,'host':host,'host_source':host_source},'dsp_lab':{'requirements_pin':pin,'recorded':b['dsp_lab'],'installed':installed,'direct_url':direct,'pin_agrees':pin==b['dsp_lab']['source_commit']==installed['source_commit']==direct['vcs_info']['commit_id']},'recorded_flags':flags,'cmsis_command_flags':csflags,'conclusions':[],'limits':['Matching hashes prove artifact/record consistency, not actual execution of recorded compiler argv. No rebuild performed.','Build record lacks immutable SDK-header, DSP Lab-header, compiler executable/version and complete transitive-include hash manifest; full source-to-binary provenance remains incomplete.','Installed Git metadata identifies the pin but does not prove installed header bytes equal original build-time bytes.','No device execution, CPU timings, quality or listening claims.']}
report['conclusions']=['Rehashed all available artifacts and compared source/object hashes without trusting recorded PASS.','Partial provenance audit only; absent transitive include/toolchain hashes prevent complete source-to-binary certification.']
write_json(Path(__file__).with_name('result.json'),report)
print(json.dumps({'scalar_results':summary,'host':host['matches'],'host_source':host_source['matches'],'dsp_lab_pin_agrees':report['dsp_lab']['pin_agrees'],'cmsis_flags_all_strict':all(all(x.values()) for x in csflags),'mismatched_sources':[x['path'] for x in source if not x['matches']]}))
