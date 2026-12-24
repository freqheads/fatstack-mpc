#include <dsp_lab/runtime_ring_countdown.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#include <sstream>
#include <algorithm>
using dsp_lab::runtime::RingCountdown;
struct Frame {std::uint64_t left,right;std::uint32_t knee,legacy;};
std::uint64_t checks=0,failures=0,frames=0,masks=0,resetMasks=0,wraps=0,negative=0,invalid=0;
template<class T>void same(T a,T b){++checks;if(a!=b)++failures;}
int main(){
 const std::uint64_t bits[]={0,0x8000000000000000ULL,1,0x3ff0000000000000ULL,0xbff0000000000000ULL,0x7ff0000000000000ULL,0xfff0000000000000ULL,0x7ff8000000000042ULL};
 const std::uint32_t fb[]={0,0x80000000U,1,0x3f800000U,0xbf800000U,0x7f800000U,0xff800000U,0x7fc00042U};
 for(unsigned callback:{1U,37U,128U,511U})for(std::uint64_t seed:{std::uint64_t(0),std::numeric_limits<std::uint64_t>::max()-2048}){
  std::array<RingCountdown<128>,4> cursors;std::array<unsigned,4> delays{{0,16,32,80}};
  std::array<Frame,128> a{},b{};std::uint64_t absolute=seed;std::size_t done=0,bad=0;
  while(done<32789){
   if(done%4093==0){a={};b={};for(unsigned k=0;k<4;++k){cursors[k].reset(absolute-delays[k]);++resetMasks;}}
   auto count=std::min<std::size_t>({callback,32789-done,4093-done%4093});
   for(std::size_t n=0;n<count;++n){
    Frame f{bits[(done+n)%8],bits[(done+n+3)%8],fb[(done+n+2)%8],fb[(done+n+5)%8]};
    const auto wi=std::size_t(absolute&127);++masks;a[wi]=f;b[cursors[0].index()]=f;
    for(unsigned k=0;k<4;++k){auto ref=std::size_t((absolute-delays[k])&127);++masks;
     same(cursors[k].index(),ref);same(cursors[k].untilWrap(),std::size_t(128-ref));
     same(a[ref].left,b[cursors[k].index()].left);same(a[ref].right,b[cursors[k].index()].right);same(a[ref].knee,b[cursors[k].index()].knee);same(a[ref].legacy,b[cursors[k].index()].legacy);
     bool wrapped=false;same(cursors[k].advance(1,wrapped),true);same(wrapped,ref==127);wraps+=wrapped;
    }
    // A deliberately early wrap at127 slots must be detected against128.
    if(bad!=wi)++negative;if(++bad==127)bad=0;
    ++absolute;++frames;
   }
   done+=count;
  }
 }
 // Block advances verify countdown boundary events and rejected transactions.
 for(std::uint64_t start:{std::uint64_t(0),std::uint64_t(37),std::numeric_limits<std::uint64_t>::max()-1}){
  RingCountdown<128> c;c.reset(start);
  for(unsigned n=0;n<1000;++n){auto before=c.index(),left=c.untilWrap();bool wrapped=true;
   same(c.advance(left+1,wrapped),false);same(wrapped,false);same(c.index(),before);same(c.untilWrap(),left);++invalid;
   wrapped=true;same(c.advance(0,wrapped),true);same(wrapped,false);same(c.index(),before);
   auto take=std::min<std::size_t>((n%65)+1,left);same(c.advance(take,wrapped),true);same(wrapped,take==left);start+=take;same(c.index(),std::size_t(start&127));
  }
 }
 if(!negative)++failures;
 std::ostringstream s;s<<"{\"checks\":"<<checks<<",\"failures\":"<<failures<<",\"frames\":"<<frames<<",\"reference_source_masks\":"<<masks<<",\"candidate_reset_masks\":"<<resetMasks<<",\"wrap_events\":"<<wraps<<",\"wrong_wrap_negative_differences\":"<<negative<<",\"invalid_rejections\":"<<invalid<<"}\n";
 std::cout<<s.str();std::cerr<<s.str();return failures?1:0;
}
