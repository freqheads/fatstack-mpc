from pathlib import Path
import json,subprocess
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r2-044')
s=r'''#include <vector>
#include <cassert>
#include <cmath>
extern "C" void render(const float*,double*,double*,double*,double*,double*,int,float,double,double,unsigned long long*);
int main(){for(int caseNo=0;caseNo<8;++caseNo){int n=1024;std::vector<float>x(n);for(int i=0;i<n;++i)x[i]=i<127?0:float(sin(i*.177)*(caseNo*.3));if(caseNo==7)x[313]=8;std::vector<double>a(n),b(n),c(n),d(n),e(n);unsigned long long counts[4]={};render(x.data(),a.data(),b.data(),c.data(),d.data(),e.data(),n,.7f,4.,.001,counts);assert(counts[1]==0);for(int i=0;i<n;++i)assert(abs(a[i]-c[i])<=.001);for(int k:{1,37,511}){std::vector<double>aa(k),bb(k),cc(k),dd(k),ee(k);unsigned long long co[4]={};render(x.data(),aa.data(),bb.data(),cc.data(),dd.data(),ee.data(),k,.7f,4.,.001,co);for(int i=0;i<k;++i){assert(a[i]==aa[i]);assert(b[i]==bb[i]);assert(c[i]==cc[i]);assert(d[i]==dd[i]);}}}}'''
(A/'contracts.cpp').write_text(s)
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(P/'dsp-lab/src/dsp_lab/include'),'-I'+str(get_include())]
cmds=[]
for flags,name in [([], 'contracts'),(['-fsanitize=address,undefined','-fno-omit-frame-pointer'],'contracts-san')]:
 cmd=base+flags+[str(A/'probe.cpp'),str(A/'contracts.cpp'),'-o',str(P/name)];subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(P/name)],check=True,capture_output=True);cmds.append(cmd)
p=A/'result.json';x=json.loads(p.read_text());x['contracts']={'bounded_records':8,'prefix_lengths':[1,37,511],'prefix_causality_checks':24,'normal':'pass','ASAN_UBSAN':'pass','whole_dylib_sanitized':False};x['commands']+=cmds+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'qualify.py')];x['hashes'].update({'contracts':sha256(A/'contracts.cpp'),'qualify_recipe':sha256(A/'qualify.py')});write_json(p,x)
print('8 records and24 prefix causality contracts pass normal and ASAN/UBSAN')
