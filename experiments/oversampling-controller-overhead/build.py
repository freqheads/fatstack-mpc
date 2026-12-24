"""Fatstack eligibility-first controller experiment; shared runtime stays unchanged."""
from pathlib import Path
import datetime,difflib,json,os,shutil,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[1];T=Path('/private/tmp/fatstack-controller-eligibility-first');assert not T.exists()and not(A/'PLAN.json').exists();T.mkdir();shutil.copytree('/private/tmp/fatstack-r4-transparency-holds/support/src',T/'src')
p=T/'src/LimiterIsland.h';before=p.read_text();old='''        const bool transparent=paths[std::size_t(ceiling-1)].linearResponse.allows(variation,relativeTransparencyBudget,absoluteTransparencyBudget,numericalReferenceFloor);
        const bool linear=transparent&&finite&&!extrema.forcedNegative&&extrema.high*interpolationBound<double(std::min(1.f,extrema.low))*.98;''';new='''        const bool eligible=finite&&!extrema.forcedNegative&&extrema.high*interpolationBound<double(std::min(1.f,extrema.low))*.98;
        const bool linear=eligible&&paths[std::size_t(ceiling-1)].linearResponse.allows(variation,relativeTransparencyBudget,absoluteTransparencyBudget,numericalReferenceFloor);''';assert before.count(old)==1;after=before.replace(old,new);p.write_text(after);(A/'eligibility-first.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/src/LimiterIsland.h',tofile='b/src/LimiterIsland.h')))
package=json.loads((R/'experiments/oversampling-efficiency-round4/coordinator/results/noise-package.json').read_text());commands=[];baseline={}
for policy in ['off','sdkdefault']:
 original=next(r['command']for r in package['commands']if isinstance(r.get('command'),list)and r['command'][-1].endswith('wheel-support-adaptive-'+policy+'.dylib'))
 cmd=[x.replace('/private/tmp/fatstack-r4-transparency-holds/support/src/Fatstack.cpp',str(T/'src/Fatstack.cpp'))for x in original];baseline[policy]=original[-1];cmd[-1]=str(T/('adaptive-'+policy+'.dylib'));commands.append(dict(policy=policy,command=cmd))
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='758a8532a9e72d6bd3f94e09c012d2375d40773c',goal='Reduce adaptive-controller overhead without changing any decision/audio word, budgets, hold/replay/fade, saved state or32-frame latency.',novelty='No earlier retained recipe found for eligibility-first LTI allows evaluation. Avoid failed naive deferred queue rebuilding: all extrema and variation histories still update each frame.',change='Only reorder pure LTI predicate behind existing finite/activity eligibility. No shared mechanism or DSP kernel change; consumer policy stays in Fatstack.',acceptance='Require exact complete outputs/counter behavior to prior candidate on retained3profile x4rate x4callback x4ceiling x2wrapper-policy matrix before timing. Not a listening or new independent fidelity claim.',limits='No production source/default/pin change. Any CPU result must include total plugin cost and guard/history work. Native results not target proof.',sources={str(p.relative_to(T)):sha256(p)for p in(T/'src').iterdir()if p.is_file()},shared_headers={str(p):sha256(p)for p in Path('/private/tmp/fatstack-r4-noise-package/wheel-venv/lib/python3.13/site-packages/dsp_lab/include/dsp_lab').glob('*.hpp')},baseline={policy:dict(path=path,sha256=sha256(path))for policy,path in baseline.items()},patch_sha256=sha256(A/'eligibility-first.patch'),runner_sha256=sha256(A/'build.py'),commands=commands)
write_json(A/'PLAN.json',plan);result=dict(status='running',commands=[])
try:
 for item in commands:
  q=subprocess.run(item['command'],capture_output=True,text=True,timeout=90);result['commands'].append(dict(**item,returncode=q.returncode,stdout=q.stdout,stderr=q.stderr));assert q.returncode==0,q.stderr
 result.update(status='built_native',libraries={policy:dict(path=str(T/('adaptive-'+policy+'.dylib')),sha256=sha256(T/('adaptive-'+policy+'.dylib')))for policy in baseline})
except Exception as e:result['status']='failed';result['error']=repr(e);raise
finally:write_json(A/'build.json',result)
print(result['status'])
