#include <dsp_lab/runtime_ring_spans.hpp>
#include <array>
#include <cassert>
#include <cstdio>
int main(){unsigned checks=0,negative=0;
for(unsigned start=256;start<384;++start)for(unsigned count=1;count<=64;++count){
 std::array<unsigned,128>a,b;for(unsigned k=start-128;k<start;++k)a[k&127]=b[k&127]=k;
 for(unsigned n=0;n<count;++n)a[(start+n)&127]=start+n;
 unsigned spans=0;dsp_lab::runtime::ring_spans(128,start,count,[&](auto dst,auto src,auto size){++spans;for(unsigned n=0;n<size;++n)b[dst+n]=start+src+n;});
 assert(a==b&&spans<=2);
 // Previous32 plus all current data remain addressable after each bounded capture.
 for(unsigned k=start-32;k<start+count;++k){assert(b[k&127]==k);++checks;}
 // Unsafe whole128-frame callback staging before rendering first64 loses preceding knees.
 auto unsafe=b;for(unsigned n=0;n<128;++n)unsafe[(start+n)&127]=start+n;
 negative+=unsafe[(start-16)&127]!=(start-16);
}
printf("{\"support_checks\":%u,\"unsafe_batch_witnesses\":%u,\"span_cases\":8192}\n",checks,negative);
assert(negative==8192);}
