#include <dsp_lab/runtime_epoch_history.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <sstream>
using dsp_lab::runtime::EpochHistory;
static double bits(std::uint64_t b){double x;std::memcpy(&x,&b,8);return x;}
static bool eq(double a,double b){return std::memcmp(&a,&b,8)==0;}
int main(){
 constexpr std::size_t N=128;
 const double reset=bits(0x3feccccccccccccdULL);
 EpochHistory<double,N,std::uint8_t> h(reset);
 std::array<double,N> oracle;oracle.fill(reset);
 std::array<double,N> unsafe;unsafe.fill(reset);
 std::uint64_t checks=0,fail=0,neg=0,writes=0,resets=0;
 const std::array<std::uint64_t,9> patterns{{0,0x8000000000000000ULL,1,0x8000000000000001ULL,0x7ff0000000000000ULL,0xfff0000000000000ULL,0x7ff8000000001234ULL,0xfff8000000005678ULL,0x3ff23456789abcdeULL}};
 // Each reset after varying write count leaves stale slots;1000 resets force3 uint8 rollovers.
 std::uint64_t cursor=0;
 for(int epoch=0;epoch<1000;++epoch){
  h.reset();oracle.fill(reset);++resets;
  for(std::size_t k=0;k<N;++k){++checks;if(!eq(h.read(k),oracle[k]))++fail;if(!eq(unsafe[k],oracle[k]))++neg;}
  const int count=1+(epoch*37)%257;
  for(int i=0;i<count;++i,++cursor){
   double v=bits(patterns[(epoch+i)%patterns.size()]);h.write(cursor,v);oracle[cursor%N]=v;unsafe[cursor%N]=v;++writes;
   for(std::uint64_t back: {0ULL,16ULL,32ULL,64ULL,80ULL,127ULL}){
    auto p=cursor-back;++checks;if(!eq(h.read(p),oracle[p%N]))++fail;
   }
   if(i%37==0)for(std::size_t j=0;j<N;++j){++checks;if(!eq(h.read(cursor-j),oracle[(cursor-j)%N]))++fail;}
  }
 }
 EpochHistory<double,N> native(reset);native.write(0,-0.);native.reset();++checks;if(!eq(native.read(0),reset))++fail;
 const std::uint64_t eagerValueClears=resets*N;
 std::ostringstream stream;stream<<"{\"checks\":"<<checks<<",\"failures\":"<<fail<<",\"negative_stale_reads\":"<<neg<<",\"writes\":"<<writes<<",\"resets\":"<<resets<<",\"epoch_wrap_tag_clears\":"<<h.tagClears()<<",\"eager_value_clear_assignments\":"<<eagerValueClears<<",\"capacity\":"<<N<<",\"tag_bytes_uint8\":"<<N*sizeof(std::uint8_t)<<",\"tag_bytes_uint64\":"<<N*sizeof(std::uint64_t)<<"}\n";
 std::cout<<stream.str();std::cerr<<stream.str();
 return fail||neg==0||h.tagClears()!=384;
}
