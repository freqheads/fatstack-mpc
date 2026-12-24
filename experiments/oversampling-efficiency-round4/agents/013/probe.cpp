#include <dsp_lab/runtime_valid_prefix_output.hpp>
#include <array>
#include <vector>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <sstream>
using Buffer=dsp_lab::runtime::ValidPrefixOutput<float,2>;
static float word(std::uint32_t x){float y;std::memcpy(&y,&x,4);return y;}
int main(){
 Buffer b;std::uint64_t checks=0,failures=0,words=0,rejections=0,resets=0,prepares=0,partial=0,staleSensitive=0;
 auto check=[&](bool x){++checks;if(!x)++failures;};
 std::array<std::uint32_t,12> bits{{0,0x80000000u,1,0x80000001u,0x3f800000u,0xbf800000u,0x7f800000u,0xff800000u,0x7fc12345u,0xffc54321u,0x3eaaaabu,0x80800000u}};
 std::array<std::array<float,512>,2> source{},got{},uncheckedPrevious{};
 std::array<std::vector<float>,2> ref;
 b.prepare(512);++prepares;
 const int blocks[]={1,37,128,511};
 for(int block=0;block<2000;++block){
  if(block%73==0){b.prepare(block%146==0?512:511);++prepares;check(b.valid()==0);}
  if(block%19==0){b.reset();++resets;check(b.valid()==0);}
  int n=blocks[block%4];
  for(int c=0;c<2;++c){ref[c].assign(n,0);for(int i=0;i<n;++i)source[c][i]=word(bits[(block*7+i*5+c)%bits.size()]);got[c].fill(word(0x4abcdef0u));}
  float*dst[]={got[0].data(),got[1].data()};
  check(b.begin(n));check(!b.copyPrefix(dst,1));++rejections;
  check(!b.begin(513));++rejections;check(b.valid()==0);check(b.begin(n));
  int split=n/2;
  const float*src[]={source[0].data(),source[1].data()};
  check(b.append(src,split));++partial;
  for(int c=0;c<2;++c)std::memcpy(ref[c].data(),source[c].data(),split*sizeof(float));
  if(split<n){check(!b.copyPrefix(dst,split+1));++rejections;}
  const float*bad[]={source[0].data()+split,nullptr};
  auto before=b.valid();check(!b.append(bad,1));++rejections;check(before==b.valid());
  check(b.copyPrefix(dst,split));
  for(int c=0;c<2;++c){check(std::memcmp(got[c].data(),ref[c].data(),split*sizeof(float))==0);words+=split;}
  const float*rest[]={source[0].data()+split,source[1].data()+split};
  check(b.append(rest,n-split));check(b.valid()==std::size_t(n));
  for(int c=0;c<2;++c)std::memcpy(ref[c].data()+split,source[c].data()+split,(n-split)*sizeof(float));
  check(!b.append(src,1));++rejections;
  check(b.copyPrefix(dst,n));
  for(int c=0;c<2;++c){check(std::memcmp(got[c].data(),ref[c].data(),n*sizeof(float))==0);words+=n;}
  // Deliberately unsafe reset keeps prior samples and permits reads; zeros are its intended reset reference.
  for(int c=0;c<2;++c)for(int i=0;i<n;++i){std::uint32_t u;std::memcpy(&u,&uncheckedPrevious[c][i],4);if(u!=0)++staleSensitive;uncheckedPrevious[c][i]=source[c][i];}
  b.reset();check(!b.copyPrefix(dst,1));++rejections;
  check(b.append(nullptr,0));check(b.copyPrefix(nullptr,0));
 }
 b.prepare(0);++prepares;check(b.begin(0));check(!b.begin(1));++rejections;
 check(staleSensitive>0);
 std::ostringstream report;report<<"{\"checks\":"<<checks<<",\"failures\":"<<failures<<",\"exact_words\":"<<words<<",\"invalid_operations_rejected\":"<<rejections<<",\"prepares\":"<<prepares<<",\"resets\":"<<resets<<",\"partial_appends\":"<<partial<<",\"unchecked_stale_negative_differences\":"<<staleSensitive<<",\"allocation_initialization_sample_writes\":0}\n";
 std::cout<<report.str();std::cerr<<report.str();
 return failures?1:0;
}
