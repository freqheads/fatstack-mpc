#include <dsp_lab/runtime_ring_spans.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <sstream>
#include <limits>
using dsp_lab::runtime::RingSpan;
struct Frame {double input[2]{};float legacy[2]{};float knee=.9f;double gain=1;bool active=false,post=false;};
std::uint64_t checks=0,failures=0,visited=0,queries=0,masks=0,negative=0,invalid=0;
template<class T> void exact(const T&a,const T&b){++checks;if(std::memcmp(&a,&b,sizeof(T)))++failures;}
template<class T,class U>T bits(U u){T t;std::memcpy(&t,&u,sizeof(t));return t;}
void frameEqual(const Frame&a,const Frame&b){for(int c=0;c<2;++c){exact(a.input[c],b.input[c]);exact(a.legacy[c],b.legacy[c]);}exact(a.knee,b.knee);exact(a.gain,b.gain);exact(a.active,b.active);exact(a.post,b.post);}
int main(){std::array<Frame,128> ring{};std::array<RingSpan,2>s{};
 const std::uint64_t db[]={0,0x8000000000000000ULL,0x3ff0000000000000ULL,0xbff0000000000000ULL,0x7ff0000000000000ULL,0xfff0000000000000ULL,0x7ff8000000000011ULL,1};
 const std::uint32_t fb[]={0,0x80000000U,0x3f666666U,0xbf800000U,0x7f800000U,0xff800000U,0x7fc00011U,1};
 for(std::uint64_t t=0;t<6000;++t){if(t%1200==0)ring={};
  Frame f;for(int c=0;c<2;++c){f.input[c]=bits<double>(db[(t+c)%8]);f.legacy[c]=bits<float>(fb[(t+2*c)%8]);}f.knee=bits<float>(fb[(t+3)%8]);f.gain=bits<double>(db[(t+5)%8]);f.active=t%3;f.post=t%5;ring[t&127]=f;
  for(unsigned lookback:{0U,16U,32U,80U})for(unsigned count:{0U,1U,37U,64U,128U}){
   auto start=t-lookback;bool ok=dsp_lab::runtime::ringSpans<128>(start,count,s);exact(ok,true);++queries;if(count)++masks;
   std::size_t n=0;for(auto part:s)for(std::size_t j=0;j<part.count;++j,++n){auto expected=std::size_t((start+n)&127);auto actual=part.offset+j;exact(actual,expected);frameEqual(ring[actual],ring[expected]);++visited;}
   exact(n,std::size_t(count));
   if(count>1 && s[1].count){for(std::size_t j=0;j<s[1].count;++j)if(((start+s[0].count+j)&127)!=((s[0].offset+j)&127))++negative;}
  }
 }
 for(auto start:{std::uint64_t(0),std::numeric_limits<std::uint64_t>::max()-2,std::numeric_limits<std::uint64_t>::max()})for(unsigned count:{1U,37U,128U}){
  exact(dsp_lab::runtime::ringSpans<128>(start,count,s),true);std::size_t n=0;for(auto part:s)for(std::size_t j=0;j<part.count;++j,++n)exact(part.offset+j,std::size_t((start+n)&127));}
 for(unsigned count:{129U,511U,std::numeric_limits<unsigned>::max()}){std::array<RingSpan,2>a{{{17,19},{23,29}}};auto before=a;exact(dsp_lab::runtime::ringSpans<128>(33,count,a),false);for(int i=0;i<2;++i){exact(a[i].offset,before[i].offset);exact(a[i].count,before[i].count);}++invalid;}
 if(!negative)++failures;
 std::ostringstream report; report<<"{\"checks\":"<<checks<<",\"failures\":"<<failures<<",\"queries\":"<<queries<<",\"visited_frames\":"<<visited<<",\"candidate_masks\":"<<masks<<",\"reference_masks\":"<<visited<<",\"wrong_second_span_negative_differences\":"<<negative<<",\"invalid_rejections\":"<<invalid<<"}\n";
 std::cout<<report.str();std::cerr<<report.str();
 return failures?1:0;}
