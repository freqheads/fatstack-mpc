from pathlib import Path
import json,shutil,subprocess,difflib
from dsp_lab.provenance import sha256,write_json
r=Path.cwd();h=r/'experiments/oversampling-fidelity-round3/agents/022';o=Path('/private/tmp/fatstack-r3-022');shared=o/'dsp-lab'
header=shared/'src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp';shutil.copy2(header,h/header.name)
doc=shared/'docs/monotonic_window.md';shutil.copy2(doc,h/'WINDOW_CONTRACT.md')
contract=r'''#include <dsp_lab/runtime_monotonic_window.hpp>
#include <array>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
int main(){
 dsp_lab::runtime::MonotonicWindow<double,81> hi;
 dsp_lab::runtime::MonotonicWindow<float,81,std::less_equal<float>> lo;
 std::array<double,81> p{};std::array<float,81> k{};unsigned seed=7;unsigned safe=0,oracleSafe=0;unsigned checks=0;
 for(unsigned i=0;i<100000;++i){
  if(i%1733==0){hi.reset();lo.reset();safe=oracleSafe=0;}
  unsigned age=i%1733;seed=1664525*seed+1013904223;
  double value=age%19?double(seed%1024)/1024.:0.;float knee=.8f+float(seed%17)*.01f;
  p[age%81]=value;k[age%81]=knee;
  double max=0;float min=1;
  for(unsigned n=0;n<std::min(age+1,81u);++n){max=std::max(max,p[(age-n)%81]);min=std::min(min,k[(age-n)%81]);}
  auto a=hi.push(value);auto b=lo.push(knee);assert(a==max);assert(b==min);
  safe=a*1.01<b*.98?safe+1:0;oracleSafe=max*1.01<min*.98?oracleSafe+1:0;assert(safe==oracleSafe);checks+=3;
 }
 std::printf("{\"frames\":100000,\"exact_window_and_decision_checks\":%u,\"resets\":58,\"passed\":true}\n",checks);
}
'''
(h/'contracts.cpp').write_text(contract)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(shared/'src/dsp_lab/include'),str(h/'contracts.cpp'),'-o',str(o/'contracts')];subprocess.run(cmd,check=True);oracle=subprocess.check_output([str(o/'contracts')],text=True)
p=json.loads((h/'result.json').read_text());p['commands']+=[cmd,[str(o/'contracts')]];p['window_oracle']=json.loads(oracle)
# Reuse exact original SDK state dispatch tests against newly compiled plugin.
parent=json.loads((r/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json').read_text())
cmd=next(c for c in parent['commands'] if any('sdk-test.cpp' in a for a in c));(o/'sdk-test.cpp').write_text(Path('/private/tmp/fatstack-r3-guardband/sdk-test.cpp').read_text().replace('/private/tmp/fatstack-r3-guardband',str(o)));cmd=[a.replace('/private/tmp/fatstack-r3-guardband',str(o)).replace('/private/tmp/fatstack-r3-vector-hermite/dsp-lab',str(shared)) for a in cmd];subprocess.run(cmd,check=True);p['commands'].append(cmd)
testcmd=[str(o/'test'),str(o/'adaptive.dylib')];p['commands'].append(testcmd);test=subprocess.run(testcmd,capture_output=True,text=True);p['sdk_test']={'returncode':test.returncode,'stdout':test.stdout,'stderr':test.stderr}
p['status']='tested_prefix_repair_with_retained_fidelity_failures';p['execution_notes']=['Initial short shell timeout stopped first compile; complete rerun succeeded.','Existing CMSIS deployment-target linker warnings retained.'];p['limitations']=[x for x in p['limitations']if 'no new legacy' not in x]+['CommonCore wake/chunk policy unchanged; tested causal decisions do not prove callback invariance or universal full-plugin causality.','Single-frame render spans have no speed claim; total CPU unmeasured.','Six fixed8 screens remain failures; captured reference is clipper-only.']
p['hashes'].update({str(f):sha256(f)for f in [h/'run.py',h/'contracts.cpp',header,doc,o/'sdk-test.cpp',o/'test',o/'contracts']});p['scalar_metrics']['fixed8_screen_failures']=len(p['failures']['fixed8_engineering_screen']);p['prior027']={'result_sha256':sha256(r/'experiments/oversampling-fidelity-round3/agents/027/result.json'),'prefix_failures':2,'raw_witnesses_sha256':sha256(Path('/private/tmp/fatstack-r3-027/prefix-witnesses.npz'))};write_json(h/'result.json',p)
patch=''
for path,dest in [(header,'src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp'),(doc,'docs/monotonic_window.md'),(h/'contracts.cpp','tests/cpp/monotonic_window.cpp')]:patch+=''.join(difflib.unified_diff([],path.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+dest))
(h/'dsp-lab.patch').write_text(patch)
print(p['sdk_test']);print(p['window_oracle'])
