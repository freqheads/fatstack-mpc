from pathlib import Path
import json,subprocess,difflib
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r2-041');I=O/'dsp-lab/src/dsp_lab/include';R=json.loads((H/'result.json').read_text());basecmd=R['commands'][0];common=basecmd[:basecmd.index('/private/tmp/fatstack-r2-041/src/Fatstack.cpp')];objects=[v for v in basecmd if v.endswith('.o')]
t=O/'dsp-lab/tests/cpp/state_copy.cpp';t.parent.mkdir(parents=True,exist_ok=True);t.write_text(r'''#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <cassert>
#include <cstring>
#include <cstdlib>
#include <new>
#include <cstdio>
static unsigned allocations=0;void* operator new(std::size_t n){++allocations;if(auto p=std::malloc(n))return p;throw std::bad_alloc();}void operator delete(void*p) noexcept{std::free(p);}void operator delete(void*p,std::size_t) noexcept{std::free(p);}
int main(){unsigned tests=0;for(unsigned stride:{1u,2u,4u,8u})for(int nt:{1,3,33,65,257}){
std::vector<float>c(nt);for(int i=0;i<nt;++i)c[i]=float(i+1)/float(nt*nt);dsp_lab::runtime::CmsisFirF32 a,b,d;a.configure(c,512,stride);b.configure(c,512,stride);d.configure(c,512,stride);float x[512],y[512],z[512],w[512];for(int i=0;i<512;++i)x[i]=float(i%31-15)/16;a.process(x,y,512);d.process(x,w,512);unsigned before=allocations;assert(b.copySignalStateFrom(a));assert(allocations==before);for(int i=0;i<512;++i)x[i]=float(i%7-3)/4;b.process(x,z,512);d.process(x,w,512);assert(std::memcmp(z,w,(512/stride)*4)==0);a.reset();b.process(x,z,512);d.process(x,w,512);assert(std::memcmp(z,w,(512/stride)*4)==0);dsp_lab::runtime::CmsisFirF32 wrong;wrong.configure({1.f},16);assert(!b.copySignalStateFrom(wrong));++tests;}
for(unsigned f:{2u,4u,8u}){std::vector<float>c(32*f+1,.001f);dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::CmsisFirF32>a,b;a.configure(c,f,64);b.configure(c,f,64);float x[64],y[512],z[512];for(int i=0;i<64;++i)x[i]=float(i%5)*.1f;a.process(x,y,64);unsigned before=allocations;assert(b.copySignalStateFrom(a));assert(allocations==before);a.process(x,y,64);b.process(x,z,64);assert(std::memcmp(y,z,64*f*4)==0);++tests;}printf("%u contracts; state copies allocation-free, ownership independent\n",tests);}
''')
commands=[];contracts=[]
for name,extra in [('normal',[]),('sanitized',['-fsanitize=address,undefined'])]:
 cmd=common+extra+[str(t),*objects,'-o',str(O/name)];subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd);contracts.append(subprocess.check_output([str(O/name)],text=True).strip())
s=O/'sdk-test.cpp';text=Path('/private/tmp/fatstack-r2-043/sdk-test.cpp').read_text().replace('/private/tmp/fatstack-r2-043/src',str(O/'src'));text=text.replace(' uint64_t guard[9];',' assert(adaptive.monoSharedFrames()>0);std::cerr<<"mono_shared_frames="<<adaptive.monoSharedFrames()<<"\\n";\n uint64_t guard[9];');s.write_text(text);cmd=common+[str(s),*objects,'-o',str(O/'test')];subprocess.run(cmd,check=True,capture_output=True);out=subprocess.run([str(O/'test')],check=True,capture_output=True,text=True);commands.append(cmd)
R['contracts']=contracts;R['sdk_stdout']=out.stdout;R['sdk_stderr']=out.stderr;R['commands']+=commands;R['hashes'].update(qualify=sha256(Path(__file__)),contracts_source=sha256(t),contracts_binary=sha256(O/'sanitized'));R['limits'][-1]='Signal state-copy contracts pass normally and ASAN/UBSAN; vendor C objects reused uninstrumented here. Full DSP Lab suite/package acceptance pending.'
patch=H/'dsp-lab.patch';patch.write_text(patch.read_text()+''.join(difflib.unified_diff([],t.read_text().splitlines(True),fromfile='/dev/null',tofile='b/tests/cpp/state_copy.cpp')));write_json(H/'result.json',R);print(contracts,out.stderr)
