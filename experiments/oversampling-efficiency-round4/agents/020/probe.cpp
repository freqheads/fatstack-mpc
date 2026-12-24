#include <dsp_lab/runtime_cascade_replay.hpp>
#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_tanh_lut.hpp>
#include <dsp_lab/runtime_softclip_block.hpp>
#include "GuardbandCoefficients.h"
#include "DynamicsMath.h"
#include "FastApproxMath.h"
#include <array>
#include <iostream>
#include <cstring>
#include <cmath>
#include <vector>
using K=dsp_lab::runtime::CmsisFirF32;
const dsp_lab::runtime::CubicTanhLut<512,true> lut;
struct Path {int f;dsp_lab::runtime::PolyphaseFirF32<K> up[2];K down[2];
 Path(int factor):f(factor){auto ts=fatstackGuardband::taps(f);std::vector<float>a,b(ts.begin(),ts.end());for(auto t:ts)a.push_back(float(t*f));for(int c=0;c<2;++c){up[c].configure(a,f,64);down[c].configure(b,64*f,f);}}
 std::array<float,2> step(const std::array<float,2>& in,int t){std::array<float,2> out{};float ka=.35f+.05f*float((std::max(0,t-16)/7)%9),kb=.35f+.05f*float((std::max(0,t-15)/7)%9);
 for(int c=0;c<2;++c){std::array<float,8>hi{};up[c].process(&in[c],hi.data(),1);for(int p=0;p<f;++p){float k=float(double(ka)+(double(kb)-ka)*double(p)/f);hi[p]=dsp_lab::runtime::softClipWithTanh(hi[p],k,lut);}float raw;down[c].process(hi.data(),&raw,f);double gain=.3+double((t-32+512)%29)*.021;out[c]=float(double(fatstackDynamics::multiply(raw,fatstackMath::decibels(-.1f)))*gain);}return out;}
};
int main(){std::uint64_t words64=0,fail64=0,shortDiff=0;int cases=0,rejects=0;std::array<std::uint64_t,5>diff{};
for(int f:{2,4,8}){auto taps=fatstackGuardband::taps(f);auto needed=dsp_lab::runtime::cascadeReplayFrames(taps.size()-1,taps.size()-1,f);if(needed!=64)return 2;
for(int kind=0;kind<4;++kind){std::array<std::array<float,2>,384>input{},reference{};
 for(int t=0;t<384;++t)for(int c=0;c<2;++c){float x=0;
 if(kind==0&&t==192)x=c?-.75f:.875f;
 if(kind==1&&t>=31&&t<260)x=float(.3*(c?-1:1)+.7*std::sin(double(t)*(c?2.61:2.83)));
 if(kind==2&&t>=17&&t<279)x=float(((t*7919+c*104729)%32749)-16374)/4096.f;
 if(kind==3&&t>=64&&t<225)x=float(((t+c)%2)?1.7:-1.6);
 input[t][c]=x;}
 Path full(f);for(int t=0;t<384;++t)reference[t]=full.step(input[t],t);
 int rindex=0;for(int replay:{0,16,32,63,64}){Path warm(f);for(int t=256-replay;t<256;++t)warm.step(input[t],t);
 std::uint64_t mismatches=0;for(int t=256;t<384;++t){auto got=warm.step(input[t],t);for(int c=0;c<2;++c){bool bad=std::memcmp(&got[c],&reference[t][c],4)!=0;mismatches+=bad;if(replay==64){++words64;fail64+=bad;}}}
 diff[rindex++]+=mismatches;if(replay==63&&kind==0)shortDiff+=mismatches;++cases;
 }
}}
try{dsp_lab::runtime::cascadeReplayFrames(1,1,0);}catch(const std::invalid_argument&){++rejects;}
try{dsp_lab::runtime::cascadeReplayFrames(std::size_t(-1),1,2);}catch(const std::invalid_argument&){++rejects;}
std::string s="{\"cases\":"+std::to_string(cases)+",\"replay64_words\":"+std::to_string(words64)+",\"replay64_mismatches\":"+std::to_string(fail64)+",\"earliest_support_replay63_differences\":"+std::to_string(shortDiff)+",\"invalid_rejections\":"+std::to_string(rejects)+",\"replay_mismatches_0_16_32_63_64\":[";
for(int i=0;i<5;++i)s+=(i?",":"")+std::to_string(diff[i]);s+="]}";std::cout<<s<<"\n";std::cerr<<s<<"\n";return fail64||!shortDiff||rejects!=2;}
