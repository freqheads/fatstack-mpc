import pathlib,shutil,subprocess,json,hashlib,difflib
out=pathlib.Path(__file__).resolve().parent
w=pathlib.Path('/private/tmp/fatstack-r3-051'); base=pathlib.Path('/private/tmp/fatstack-r3-balanced')
shutil.copytree(base/'dsp-lab',w/'dsp-lab',dirs_exist_ok=True)
inc=w/'dsp-lab/src/dsp_lab/include/dsp_lab'
p=inc/'runtime_cmsis_fir_f32.hpp';s=p.read_text();old=s
s=s.replace('    void reset() noexcept', '''    static inline unsigned long long physicalInputs=0,physicalOutputs=0,imports=0;
    std::size_t signalHistorySize() const noexcept {return reversed_.empty()?0:reversed_.size()-5;}
    bool projectSignalHistory(const float* chronological,std::size_t count) noexcept {
        const auto needed=signalHistorySize();
        if(reversed_.empty() || count!=needed || (!chronological && count))return false;
        std::fill(state_.begin(),state_.end(),0.f);
        std::copy_n(chronological,count,state_.data());imports+=count;return true;
    }
    void reset() noexcept''')
s=s.replace('        if(stride_==1)arm_fir_f32', '        physicalInputs+=count;physicalOutputs+=count/stride_;\n        if(stride_==1)arm_fir_f32')
p.write_text(s);patch=''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/runtime_cmsis_fir_f32.hpp',tofile='b/runtime_cmsis_fir_f32.hpp'))
p=inc/'runtime_fir_f32.hpp';s=p.read_text();old=s
pos=s.index('template<class Kernel> class PolyphaseFirF32')
s=s[:pos]+s[pos:].replace('    void reset() noexcept', '''    bool projectSignalHistory(const float* chronological,std::size_t count) noexcept {
        if(phases_.empty() || (!chronological && count))return false;
        for(const auto& phase:phases_)if(phase.signalHistorySize()>count)return false;
        for(auto& phase:phases_) {
            auto needed=phase.signalHistorySize();
            if(!phase.projectSignalHistory(chronological+count-needed,needed))return false;
        }
        return true;
    }
    void reset() noexcept''',1)
p.write_text(s);patch+=''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/runtime_fir_f32.hpp',tofile='b/runtime_fir_f32.hpp'));(out/'shared.patch').write_text(patch)
s=(base/'src/LimiterIsland.h').read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
a=s.index('        void render(');b=s.index('\n    };',a)
method=s[a:b].replace('void render(', 'void seedDown(').replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','down[c].projectSignalHistory(hi.data(),std::size_t(count*factor));')
s=s[:b]+ '\n'+method+s[b:];s=s[:s.index('    dsp_lab::runtime::MonotonicWindow')]+ '};\n';(w/'Island.h').write_text(s)
shutil.copy(base/'src/GuardbandCoefficients.h',w)
cpp=r'''
#include "Island.h"
#include <iostream>
using I=FatstackLimiterIsland;using K=dsp_lab::runtime::CmsisFirF32;
int main(){int failures=0,replayFailures=0,checks=0,negatives=0;unsigned long long replayIn=0,projectIn=0,replayOut=0,projectOut=0;
for(int factor:{2,4,8})for(int epoch:{0,1,31,32,63,64,65,97})for(int profile=0;profile<3;++profile){
 I::Path continuous,replay,project,bad;for(auto*p:{&continuous,&replay,&project,&bad})p->configure(factor);
 std::array<I::Frame,128> h{};for(int n=0;n<128;++n){h[n].input[0]=n<epoch?((n*37%103)-51)*.041:0;h[n].input[1]=n<epoch?((n*23%89)-44)*.037:0;h[n].knee=profile==0?.9f:(.9f+.001f*(n%97));if(profile==2)h[n].input[1]=h[n].input[0];}
 for(int n=0;n<epoch;){int c=std::min(17,epoch-n);continuous.render(h,n,c);n+=c;}
 K::physicalInputs=K::physicalOutputs=0;
 int start=std::max(0,epoch-64);if(epoch>start)replay.render(h,start,epoch-start);replayIn+=K::physicalInputs;replayOut+=K::physicalOutputs;
 K::physicalInputs=K::physicalOutputs=0;
 float seed[32];for(int c=0;c<2;++c){for(int j=0;j<32;++j){int t=epoch-64+j;seed[j]=t<0?0:float(h[t&127].input[c]);}project.up[c].projectSignalHistory(seed,32);}
 // Ring negative indices are zero: explicitly preserve reset knee defaults.
 project.seedDown(h,std::uint64_t(epoch)-32,32);projectIn+=K::physicalInputs;projectOut+=K::physicalOutputs;
 for(int n=epoch;n<epoch+31;++n){h[n&127].input[0]=((n*11%79)-39)*.062;h[n&127].input[1]=((n*7%83)-41)*.051;h[n&127].knee=.93f;}
 continuous.render(h,epoch,31);replay.render(h,epoch,31);project.render(h,epoch,31);bad.render(h,epoch,31);
 for(int c=0;c<2;++c)for(int n=0;n<31;++n){++checks;if(std::memcmp(&continuous.output[c][n],&replay.output[c][n],4))++replayFailures;if(std::memcmp(&continuous.output[c][n],&project.output[c][n],4))++failures;if(std::memcmp(&continuous.output[c][n],&bad.output[c][n],4))++negatives;}
 }
 std::cout<<"{\"checks\":"<<checks<<",\"projection_mismatched_samples\":"<<failures<<",\"replay_mismatched_samples\":"<<replayFailures<<",\"cold_negative_mismatches\":"<<negatives<<",\"replay_physical_fir_inputs\":"<<replayIn<<",\"projection_physical_fir_inputs\":"<<projectIn<<",\"replay_physical_fir_outputs\":"<<replayOut<<",\"projection_physical_fir_outputs\":"<<projectOut<<"}\n";
}
'''
(w/'probe.cpp').write_text(cpp)
cms=pathlib.Path('/private/tmp/fatstack-r2-cmsis');commands=[]
for name in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']:
 cmd=['clang','-O3','-ffp-contract=off','-DARM_MATH_NEON','-I'+str(cms/'Include'),'-I'+str(cms/'PrivateInclude'),'-c',str(cms/'Source/FilteringFunctions'/f'{name}.c'),'-o',str(w/f'{name}.o')];commands.append(cmd);subprocess.run(cmd,check=True)
cmd=['clang++','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-std=c++17','-O3','-ffp-contract=off','-DARM_MATH_NEON','-I'+str(inc.parent),'-I'+str(cms/'Include'),str(w/'probe.cpp'),*[str(w/f'{n}.o') for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']],'-o',str(w/'probe')];commands.append(cmd);subprocess.run(cmd,check=True)
r=subprocess.check_output([str(w/'probe')],text=True);print(r);(out/'metrics.json').write_text(r)
(out/'commands.json').write_text(json.dumps(commands,indent=2))
