#include <cmath>
#include <cassert>
#include <cstring>
#include <iostream>
#include <dsp_lab/runtime_stereo_symmetric_fir.hpp>
#include <dsp_lab/runtime_symmetric_fir.hpp>
int main(){unsigned cases=0;unsigned long mismatches=0,words=0;double peak=0;
for(int factor:{2,4,8})for(unsigned block:{1u,37u,64u}){
 std::vector<double> taps(32*factor+1);double total=0;constexpr double pi=3.14159265358979323846;
 for(unsigned k=0;k<taps.size();++k){double t=double(k)-double(taps.size()-1)/2,cutoff=.46/factor;taps[k]=(t==0?2*cutoff:std::sin(2*pi*cutoff*t)/(pi*t))*(.42-.5*std::cos(2*pi*k/(taps.size()-1))+.08*std::cos(4*pi*k/(taps.size()-1)));total+=taps[k];}for(auto& x:taps)x/=total;
 std::vector<double> g(65);for(int n=0;n<65;++n)for(int k=0;k<int(taps.size());++k){int j=n*factor-k;if(j>=0&&j<int(taps.size()))g[n]+=factor*taps[k]*taps[j];}for(int k=0;k<32;++k)g[k]=g[64-k]=(g[k]+g[64-k])*.5;
 dsp_lab::runtime::SymmetricFirF64 a,b;dsp_lab::runtime::StereoSymmetricFirF64 batch;a.configure(g,64);b.configure(g,64);batch.configure(g,64);
 const unsigned count=4097;std::vector<double> l(count),r(count),x(count),y(count),u(count),v(count);for(unsigned n=0;n<count;++n){l[n]=n<100?0:std::sin(n*1.317)*.13;r[n]=n<100?0:std::cos(n*.917)*.83;}l[101]=12;r[119]=-7;
 for(unsigned at=0;at<count;at+=block){auto n=std::min(block,count-at);assert(a.process(l.data()+at,x.data()+at,n));assert(b.process(r.data()+at,y.data()+at,n));assert(batch.process(l.data()+at,r.data()+at,u.data()+at,v.data()+at,n));}
 for(unsigned n=0;n<count;++n){mismatches+=std::memcmp(&x[n],&u[n],8)!=0;mismatches+=std::memcmp(&y[n],&v[n],8)!=0;peak=std::max({peak,std::abs(x[n]-u[n]),std::abs(y[n]-v[n])});words+=2;}
 batch.reset();assert(batch.process(nullptr,nullptr,nullptr,nullptr,0));assert(!batch.process(nullptr,nullptr,nullptr,nullptr,1));assert(!batch.process(l.data(),r.data(),u.data(),v.data(),65));
 assert(batch.process(l.data(),r.data(),l.data(),r.data(),64));for(unsigned n=0;n<64;++n){assert(l[n]==0&&r[n]==0);}++cases;
}std::cout<<"{\"cases\":"<<cases<<",\"double_words\":"<<words<<",\"unequal_words\":"<<mismatches<<",\"peak_absolute\":"<<peak<<"}"<<std::endl;return mismatches?1:0;}
