#include "GuardbandCoefficients.h"
#include <dsp_lab/runtime_sparse_event_decimator.hpp>
#include <dsp_lab/runtime_hermite_tanh_block.hpp>
#include <iostream>
#include <fstream>
#include <limits>
#include <string>
#include <cstring>
float dot(const std::vector<float>& a,const std::vector<float>& b){float y=0;for(size_t k=0;k<a.size();++k)y+=a[k]*b[k];return y;}
void push(std::vector<float>& v,float x){for(size_t k=v.size()-1;k;--k)v[k]=v[k-1];v[0]=x;}
int main(){dsp_lab::runtime::HermiteTanhBlock<512> clip;
 for(int f:{2,4,8})for(std::string name:{"quiet","hot","hostile_hf","max","max_to_quiet","old002_22500"}){
 std::ofstream inputs("/private/tmp/fatstack-r3-036/input-"+std::to_string(f)+"-"+name+".f32",std::ios::binary);
 auto td=fatstackGuardband::taps(f);std::vector<float>d(td.begin(),td.end()),u=d,g(65),base(65),raw(d.size()),clipped(d.size());for(auto& a:u)a*=f;
 for(int n=0;n<65;++n){double v=0;for(int k=0;k<int(u.size());++k){int j=n*f-k;if(j>=0&&j<int(d.size()))v+=double(u[k])*d[j];}g[n]=float(v);}
 dsp_lab::runtime::SparseEventDecimator event;event.configure(d,f);double worst=0,ss=0;unsigned unequal=0,nonfinite=0,fallback=0;uint64_t baseMAC=0,directMAC=0;
 for(int n=0;n<4096;++n){float x=n<3072?float(.1*sin(n*.07)):0;
 if(name=="hot")x=n<3072?float(2.3*sin(n*.7)):0;
 if(name=="hostile_hf")x=n<3072?float(7.5*sin(n*3.02)):0;
 if(name=="max"||name=="max_to_quiet")x=n==63?std::numeric_limits<float>::max():(name=="max"?-x:x);
 if(name=="old002_22500")x=n<3072?float(1.5*sin(n*2*3.141592653589793*22500/48000)):0;
 inputs.write(reinterpret_cast<const char*>(&x),4);push(base,x);float peak=0;for(float a:base)peak=std::max(peak,std::abs(a));bool safe=std::isfinite(peak)&&peak<=8;
 float candidate=0,reference=0;float linear=0;if(safe){linear=dot(base,g);baseMAC+=65;}else ++fallback;
 for(int phase=0;phase<f;++phase){push(raw,phase==0?x:0);float hi=dot(raw,u),sat=hi;clip.softClip(&sat,1,name=="old002_22500"?.7f:.95f);push(clipped,sat);
 float residual=0;if(safe&&std::isfinite(hi))residual=sat-hi;
 float correction=0;bool emits=event.push(residual,correction);
 if(emits){reference=dot(clipped,d);if(safe)candidate=linear+correction;else{candidate=dot(clipped,d);directMAC+=d.size();}}
 }
 double e=double(candidate)-reference;if(!std::isfinite(candidate)||!std::isfinite(reference))++nonfinite;else{worst=std::max(worst,std::abs(e));ss+=e*e;}if(std::memcmp(&candidate,&reference,4))++unequal;
 }
 std::cout<<"{\"factor\":"<<f<<",\"case\":\""<<name<<"\",\"max_abs\":"<<worst<<",\"rms\":"<<sqrt(ss/4096)<<",\"unequal\":"<<unequal<<",\"nonfinite\":"<<nonfinite<<",\"fallback_frames\":"<<fallback<<",\"extra_base_macs\":"<<baseMAC<<",\"event_macs\":"<<event.macs()<<",\"events\":"<<event.events()<<",\"high_samples\":"<<4096*f<<",\"fallback_macs\":"<<directMAC<<"}\n";
 }
}
