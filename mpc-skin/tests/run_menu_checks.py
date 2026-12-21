#!/usr/bin/env python3
"""Verify actual native/sanitized menu-state lifecycle and unchanged approved audio."""
from dsp_lab.cpp import get_include
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

SKIN=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--sdk',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--baseline-source',type=Path,required=True);p.add_argument('--prior-baseline',type=Path,required=True);p.add_argument('--failed-baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
plugin=SKIN/'plugins/Fatstack/build/native/fatstack.dylib'
sources=[SKIN/'plugins/Fatstack/src/Fatstack.cpp',SKIN/'plugins/Fatstack/src/FatstackCore.h',SKIN/'plugins/Fatstack/src/FastApproxMath.h',SKIN/'plugins/Fatstack/src/FloatGainMapping.h',SKIN/'tests/oversampling_menu_host.cpp',Path(__file__),*sorted(a.baseline_source.glob('*.h')),*sorted(a.baseline_source.glob('*.cpp'))]
before={str(f):sha(f) for f in sources};native_sha=sha(plugin);baseline_sha=sha(a.baseline);prior_sha=sha(a.prior_baseline);failed_sha=sha(a.failed_baseline)
records=[]
def run(name,command,expected=0,error=None):
    r=subprocess.run([str(s) for s in command],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (a.output/(name+'.log')).write_text(r.stdout)
    good=r.returncode==expected and (error is None or error in r.stdout)
    records.append({'check':name,'command':[str(s) for s in command],'exit_code':r.returncode,'expected_exit_code':expected,'required_error':error,'status':'PASS' if good else 'FAIL'})
    print(name,records[-1]['status'],flush=True)
    if not good:raise RuntimeError(name+' failed')
common=['clang++','-std=c++17', '-I'+str(get_include()),'-O2','-ffp-contract=off','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(a.sdk.resolve()/'framework')]
failure=None
try:
    with tempfile.TemporaryDirectory(prefix='fatstack-menu-checks-') as temp:
        t=Path(temp);host=t/'host'
        run('compile-native-host',[*common,SKIN/'tests/oversampling_menu_host.cpp','-o',host])
        run('negative-control-v0213',[host,a.baseline],expected=1,error='Missing appended popup state parameter')
        run('negative-control-v0215-mix',[host,a.prior_baseline],expected=1,error='Missing Mix popup state parameter')
        run('negative-control-v0216-no-idle',[host,a.failed_baseline],expected=1,error='Popup did not visibly close without host idle callbacks')
        run('native-menu-and-audio',[host,plugin,a.baseline,a.prior_baseline,a.failed_baseline])
        flags=['-fsanitize=address,undefined']
        new=t/'current.dylib';old=t/'baseline.dylib';sanhost=t/'host-sanitized'
        run('compile-sanitized-current',[*common,*flags,'-shared','-dynamiclib',SKIN/'plugins/Fatstack/src/Fatstack.cpp','-o',new])
        run('compile-sanitized-baseline',[*common,*flags,'-shared','-dynamiclib',a.baseline_source/'Fatstack.cpp','-o',old])
        run('compile-sanitized-host',[*common,*flags,SKIN/'tests/oversampling_menu_host.cpp','-o',sanhost])
        run('sanitized-menu-and-audio',[sanhost,new,old,a.prior_baseline,a.failed_baseline])
except RuntimeError as error:failure=str(error)
unchanged=all(sha(Path(f))==digest for f,digest in before.items()) and sha(plugin)==native_sha and sha(a.baseline)==baseline_sha and sha(a.prior_baseline)==prior_sha and sha(a.failed_baseline)==failed_sha
report={'status':'PASS' if failure is None and unchanged else 'FAIL','error':failure,'source_changed_during_checks':not unchanged,'source_files_sha256':before,'native_sha256':native_sha,'approved_v0213_sha256':baseline_sha,'prior_v0215_sha256':prior_sha,'failing_v0216_sha256':failed_sha,'checks':records}
(a.output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if report['status']=='PASS' else 1)
