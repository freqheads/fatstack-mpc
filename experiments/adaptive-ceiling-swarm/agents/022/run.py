from pathlib import Path
import subprocess,json,hashlib,difflib,shutil
root=Path(__file__).resolve().parents[4]; here=Path(__file__).resolve().parent; tmp=Path('/private/tmp/fatstack-swarm-022'); tmp.mkdir(exist_ok=True)
source=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h'); old=source.read_text()
needle='        double peak=0;float knee=1;'
fields='    unsigned certificateCalls=0; double certificatePeak=0; float certificateKnee=1;\n'
fixed=old.replace('    void warm(int target) {',fields+'    void warm(int target) {')
fixed=fixed.replace(needle,'        const bool rescan=(certificateCalls++ % 8)==0;\n        double peak=rescan?0:certificatePeak;float knee=rescan?1:certificateKnee;')
fixed=fixed.replace('        for(std::uint64_t back=1;', '        if(rescan) for(std::uint64_t back=1;')
fixed=fixed.replace('        const bool linear=', '        certificatePeak=peak;certificateKnee=knee;\n        const bool linear=')
fixed=fixed.replace('        remaining=writeOffset=0;', '        certificateCalls=0;certificatePeak=0;certificateKnee=1;\n        remaining=writeOffset=0;')
unsafe=fixed.replace('        for(int n=0;n<count;++n){peak=', '        if(rescan) for(int n=0;n<count;++n){peak=')
(here/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),fixed.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
for name,body in [('Baseline',old),('Candidate',fixed),('Unsafe',unsafe)]: (tmp/(name+'.h')).write_text(body.replace('FatstackLimiterIsland',name))
for name in ('DynamicsMath.h','FastApproxMath.h'): shutil.copy(source.parent/name,tmp/name)
shutil.copy(here/'test.cpp',tmp/'test.cpp')
inc=subprocess.check_output(['/private/tmp/fatstack-1.3-release-venv/bin/python','-c','from dsp_lab.cpp import get_include;print(get_include())'],text=True).strip()
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+inc,'-I'+str(tmp),str(tmp/'test.cpp'),'-o',str(tmp/'test')]
subprocess.run(cmd,check=True); evidence=json.loads(subprocess.check_output([str(tmp/'test')],text=True)); (here/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
result=dict(worker_id='022',question='Reduce history detector scan cadence without skipping current-sample safety coverage',kind='experiment',status='implemented_and_tested',method='Use actual worker003 ceiling class. Rescan previous80 frames every8 captures; on every capture fold ALL current samples into cached peak/min-knee. Cache therefore covers a superset of the active certificate window. Deliberately unsafe control also skips current samples.',commands=['python3 experiments/adaptive-ceiling-swarm/agents/022/run.py'],hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,here/'candidate.patch',here/'test.cpp',tmp/'test']},scalar_results=evidence,conclusions=['Sparse current-input scans fail adversarial impulses. Conservative extrema retention preserves every-sample input coverage while reducing history scans by7/8.','Cache may hold stale extrema until rescan and delay downshift; no claimed output identity or total CPU improvement.','003 supplies actual ceiling certificate.014/015 retain that certificate and change linear FIR only; their48-case passes do not cover sparse detector scans.'],limits=['Native scalar standalone class only; no wrapper/CMSIS/device or listening execution.','No CPU timings. Root1.57–3.40x Auto/fixed1x objective remains unmet.','No reusable generic block added; patch is Fatstack certificate policy only.','Finite synthetic impulse cohort; no nonfinite, random controls or full-output fidelity gate.','Depends on worker003 staged source; hashes recorded.'])
(here/'result.json').write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(evidence))
