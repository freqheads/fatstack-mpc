from pathlib import Path
import json,subprocess
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r2-047')
test=r'''#include <vector>
#include <cmath>
#include <cassert>
extern "C" void render(const float*,float*,float*,float*,float*,float*,int,int,float,double,unsigned long long*);
int main(){int n=8192;std::vector<float>x(n),a(n),b(n),c(n),d(n),e(n);for(int i=512;i<n-1024;++i)x[i]=float(1.5*sin(.13*i));for(int f:{2,4,8}){unsigned long long q[3]={};render(x.data(),a.data(),b.data(),c.data(),d.data(),e.data(),n,f,.9f,4.,q);assert(q[1]==0);assert(q[2]>0);for(auto*p:{&a,&b,&c,&d,&e})for(float v:*p)assert(std::isfinite(v));}}
'''
(A/'contracts.cpp').write_text(test)
cmd=['clang++','-fsanitize=address,undefined','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(P/'dsp-lab/src/dsp_lab/include'),'-I'+str(get_include()),str(A/'probe.cpp'),str(A/'contracts.cpp'),'-o',str(P/'contracts-san')]
subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(P/'contracts-san')],check=True,capture_output=True)
r=json.loads((A/'result.json').read_text());r['sanitizers']='ASAN+UBSAN threefactor actual route/64vs32history/finite-output contracts pass';r['commands'] += [cmd,[str(P/'contracts-san')]];r['hashes'].update({'contracts':sha256(A/'contracts.cpp'),'sanitized_contract_binary':sha256(P/'contracts-san'),'qualify_recipe':sha256(A/'qualify.py')});write_json(A/'result.json',r);print(r['sanitizers'])
