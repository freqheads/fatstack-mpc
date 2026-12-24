#include <dsp_lab/runtime_callback_envelope.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <array>
#include <iostream>
#include <cstdint>
#include <limits>
using dsp_lab::runtime::CallbackEnvelope;
int main(){
 int checks=0,falseSafe=0,rejected=0;double witness[2]{};
 for(int event=0;event<2;++event){CallbackEnvelope b;b.begin(.4f,.9f);
  std::array<double,64> l,r;std::array<float,64> k;l.fill(.4);r=l;k.fill(.9f);b.observe(l.data(),r.data(),k.data(),64);bool stale=b.eligible(1.8);
  l.fill(event?2.:.4);r=l;k.fill(event?.9f:.1f);b.observe(l.data(),r.data(),k.data(),64);
  if(stale&&!b.eligible(1.8))++rejected;
  witness[event]=l[0]-dsp_lab::runtime::softClip(float(l[0]),k[0]);
 }
 uint64_t state=981723;auto rand=[&](){state=state*6364136223846793005ULL+1;return double(state>>11)*0x1p-53;};
 for(int block:{37,128,511}){
  std::array<double,80> h{};std::array<float,80> hk;hk.fill(.9f);uint64_t pos=0;
  for(int callback=0;callback<200;++callback){double hp=0;float km=1;for(int i=0;i<80;++i){hp=std::max(hp,std::abs(h[i]));km=std::min(km,hk[i]);}CallbackEnvelope b;b.begin(hp,km);
   for(int offset=0;offset<block;offset+=64){int n=std::min(64,block-offset);std::array<double,64> l{},r{};std::array<float,64> k{};double p=0;float m=1;
    for(int j=0;j<80;++j){p=std::max(p,std::abs(h[j]));m=std::min(m,hk[j]);}
    for(int j=0;j<n;++j){l[j]=(rand()-.5)*(callback%3==0?2:.01);r[j]=-l[j];k[j]=.1f+float(rand()*.8);p=std::max(p,std::abs(l[j]));m=std::min(m,k[j]);}
    b.observe(l.data(),r.data(),k.data(),n);bool exact=p*1.8<double(m)*.98;if(b.eligible(1.8)&&!exact)++falseSafe;++checks;
    for(int j=0;j<n;++j){h[pos%80]=l[j];hk[pos%80]=k[j];++pos;}
   }
  }
 }
 CallbackEnvelope bad;bad.begin(0,.9f);double v=std::numeric_limits<double>::quiet_NaN();float k=.9f;bad.observe(&v,&v,&k,1);
 std::cout<<"{\"logical_checks\":"<<checks<<",\"false_safe\":"<<falseSafe<<",\"stale_counterexamples_rejected\":"<<rejected<<",\"stale_knee_unclipped_error\":"<<witness[0]<<",\"unseen_attack_unclipped_error\":"<<witness[1]<<",\"nonfinite_rejected\":"<<(!bad.eligible(1.8)?"true":"false")<<"}\n";
 return falseSafe||rejected!=2||bad.eligible(1.8);
}
