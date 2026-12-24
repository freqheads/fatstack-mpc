"""Bounded, Fatstack round-four private package evidence audit; no CPU clocks."""
import base64
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import zipfile
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COORD = HERE.parents[1] / 'coordinator'
STAGE = Path('/private/tmp/fatstack-r4-073')
PACKAGE = Path('/private/tmp/fatstack-r4-planned-package')
report = json.loads((COORD / 'results/planned-package.json').read_text())
plan = json.loads((COORD / 'planned-package-plan.json').read_text())
tree = PACKAGE / 'dsp-lab'
installed = Path(report['installed_include'])
write_json(HERE / 'PLAN.json', {'objective': 'Independent archive byte/include closure and bounded installed-header positive/negative probes', 'inputs': {str(p): sha256(p) for p in [COORD/'planned-package-plan.json', COORD/'results/planned-package.json', Path(__file__)]}, 'no_clocks': True, 'no_full_suite': True})
out = {'worker': '073', 'status': 'running', 'commands': [], 'failures': [], 'limits': ['No new full-suite or full-wrapper render duplication; retained 160-case evidence is audited, not recaptured.', 'No CPU timing, ARM/MPC execution, listening or fidelity qualification.', 'Private proposal is unpinned/unpublished; installed-wheel evidence does not upgrade production.', 'External CMSIS headers/objects remain explicit build inputs.']}

def check(label, ok):
    if not ok: out['failures'].append(label)

wheel, = (PACKAGE/'dist').glob('*.whl')
sdist, = (PACKAGE/'dist').glob('*.tar.gz')
out['archive_hashes'] = {'wheel': sha256(wheel), 'sdist': sha256(sdist)}
check('wheel hash', sha256(wheel) == report['package_closure']['wheel_sha256'])
check('sdist hash', sha256(sdist) == report['package_closure']['sdist_sha256'])
check('plan hash', sha256(COORD/'planned-package-plan.json') == report['plan_sha256'])
source_drift = [p for p, h in plan['source_hashes'].items() if not (tree/p).is_file() or sha256(tree/p) != h]
out['frozen_source_drift'] = source_drift
check('frozen source bytes', not source_drift)
with zipfile.ZipFile(wheel) as w, tarfile.open(sdist) as t:
    entries = {n: w.read(n) for n in w.namelist() if not n.endswith('/')}
    members = {m.name.split('/',1)[1]: t.extractfile(m).read() for m in t.getmembers() if m.isfile() and '/' in m.name}
    headers = sorted((tree/'src/dsp_lab/include').rglob('*.hpp'))
    rows = []
    unresolved = []
    for p in headers:
        rel = str(p.relative_to(tree/'src'))
        same = entries.get(rel) == members.get('src/'+rel) == p.read_bytes() == (installed/p.relative_to(tree/'src/dsp_lab/include')).read_bytes()
        rows.append({'path': rel, 'sha256': sha256(p), 'source_sdist_wheel_installed_equal': same})
        check(rel, same)
        for inc in re.findall(r'#\s*include\s*[<"](dsp_lab/[^>"]+)', p.read_text()):
            if 'dsp_lab/include/'+inc not in entries: unresolved.append([rel, inc])
    out['headers'] = rows
    out['unresolved_internal_includes'] = unresolved
    check('include closure', not unresolved)
    proposals = ['docs/proposals/'+n+'.md' for n in ['planned-history','configure-token','lived-unsafe-extrema','planar-output-view']] + ['examples/runtime_planned_history.cpp']
    out['contracts_and_example'] = {p: members.get(p) == (tree/p).read_bytes() for p in proposals}
    check('contracts and example bytes', all(out['contracts_and_example'].values()))
    record, = [v for k,v in entries.items() if k.endswith('.dist-info/RECORD')]
    invalid = []
    for path, digest, size in csv.reader(io.StringIO(record.decode())):
        if digest:
            import hashlib
            actual = base64.urlsafe_b64encode(hashlib.sha256(entries[path]).digest()).rstrip(b'=').decode()
            if digest != 'sha256='+actual or int(size) != len(entries[path]): invalid.append(path)
    out['invalid_wheel_RECORD_entries'] = invalid
    check('wheel RECORD', not invalid)
    (STAGE/'probe.cpp').write_bytes(members['examples/runtime_planned_history.cpp'])

out['library_hashes_match'] = {name: all(Path(v[k]).is_file() and sha256(Path(v[k])) == v[k+'_sha256'] for k in ['source','wheel']) for name,v in report['libraries'].items()}
check('four library hashes', len(out['library_hashes_match']) == 4 and all(out['library_hashes_match'].values()))
out['retained_case_audit'] = {'count': len(report['cases']), 'exact_words': sum(c['metrics']['unequal_float_words']==0 for c in report['cases']), 'equal_hashes': sum(c['hashes']['source']==c['hashes']['wheel'] for c in report['cases'])}
out['retained_suite_receipt'] = {'exit': report['shared_suite']['exit'], 'tail': report['shared_suite']['stderr'][-250:]}

vendor = Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
base = ['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL'] + ['-I'+str(vendor/p) for p in ['Include','PrivateInclude','ComputeLibrary/Include']]
objects = [str(Path('/private/tmp/fatstack-r2-023/objects')/n) for n in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']]
env = {k:v for k,v in os.environ.items() if k not in ['CPATH','CPLUS_INCLUDE_PATH','C_INCLUDE_PATH','PYTHONPATH']}
def run(argv, expected=0):
    p = subprocess.run(argv, cwd=STAGE, env=env, capture_output=True, text=True)
    out['commands'].append({'argv':argv,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    check('command expected '+str(expected)+': '+argv[0], p.returncode==0 if expected==0 else p.returncode!=0)
    return p
run(base+['-I'+str(installed),str(STAGE/'probe.cpp')]+objects+['-o',str(STAGE/'probe')])
if (STAGE/'probe').exists(): run([str(STAGE/'probe')])
dep = run(base+['-I'+str(installed),'-MM',str(STAGE/'probe.cpp')])
out['dependency_uses_private_source_fallback'] = '/dsp-lab/src/' in dep.stdout
check('no source fallback in dependencies', not out['dependency_uses_private_source_fallback'])
run(base+['-fsyntax-only',str(STAGE/'probe.cpp')], expected=1)
# Even while this process runs beside source trees, no implicit sibling fallback exists.
missing = STAGE/'empty-include'; missing.mkdir(exist_ok=True)
run(base+['-I'+str(missing),'-fsyntax-only',str(STAGE/'probe.cpp')], expected=1)
out['standalone_002_distinction'] = 'Worker002 deferred_extrema_pair header is not the root packaged lived_unsafe_extrema mechanism. Its queue-push regression and missing full-consumer qualification cannot be promoted using root package receipts.'
out['status'] = 'pass_bounded_package_audit' if not out['failures'] else 'failed'
out['hashes'] = {p.name: sha256(p) for p in [HERE/'PLAN.json',Path(__file__),STAGE/'probe.cpp']}
write_json(HERE/'result.json',out)
print(json.dumps({'status':out['status'],'headers':len(out['headers']),'failures':out['failures'],'cases':out['retained_case_audit'],'commands':len(out['commands'])}))
