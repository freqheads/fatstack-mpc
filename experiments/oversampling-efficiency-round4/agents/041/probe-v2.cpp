#include <dsp_lab/runtime_reset_generation_value_cache.hpp>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
// Deliberately broken comparison: same modulo generation resurrects old tag.
struct Broken {unsigned char generation=1,tag=0;int value=0;void reset(){generation=generation==255?1:generation+1;}int get(int x){if(tag!=generation){value=x;tag=generation;}return value;}};
int main(){using dsp_lab::runtime::ResetGenerationValueCache;
 unsigned checks=0,fail=0,calls=0,negative=0,resets=0;
 auto check=[&](bool ok){++checks;if(!ok)++fail;};
 ResetGenerationValueCache<int,128,std::uint8_t> c;
 auto reset=[&](){++resets;c.reset();};
 auto get=[&](std::uint64_t frame,std::uint64_t epoch,int value){return c.getOrCompute(frame,epoch,[&]{++calls;return value;});};
 check(get(0,0,11)==11);check(get(0,0,99)==11); // immutable-source hit
 reset();check(get(0,0,12)==12);
 check(get(0,1,13)==13);check(get(0,0,14)==14); // revisited source epoch
 check(get(128,0,15)==15);check(get(0,0,16)==16); // collision
 const auto max=std::numeric_limits<std::uint64_t>::max();
 check(get(max,0,17)==17);check(get(0,1,18)==18); // frame wrap + epoch
 reset();check(get(0,0,19)==19);
 // Leave slot 0 untouched across a complete uint8 generation cycle.
 for(int i=0;i<255;++i)reset();check(get(0,0,20)==20);
 for(int i=0;i<4096;++i){reset();check(get(i%128,7,i)==i);check(get(i%128,7,-1)==i);}
 Broken b;check(b.get(3)==3);for(int i=0;i<255;++i)b.reset();if(b.get(9)!=9)++negative;
 // Reset omission causes stale cache output, as does unchanged source identity.
 ResetGenerationValueCache<int,1> omitted;int source=3;
 check(omitted.getOrCompute(0,0,[&]{return source;})==3);source=9;
 if(omitted.getOrCompute(0,0,[&]{return source;})!=source)++negative;
 check(omitted.getOrCompute(0,1,[&]{return source;})==source);
 // Value representation preservation (signed zero, quiet NaN payload).
 ResetGenerationValueCache<float,2> words;
 std::array<std::uint32_t,2> bits{{0x80000000u,0x7fc12345u}};
 for(unsigned i=0;i<2;++i){float x;std::memcpy(&x,&bits[i],4);auto y=words.getOrCompute(i,0,[&]{return x;});std::uint32_t out;std::memcpy(&out,&y,4);check(out==bits[i]);}
 check(negative==2);
 std::cout<<"{\"checks\":"<<checks<<",\"failures\":"<<fail<<",\"computes\":"<<calls<<",\"negative_controls_detected\":"<<negative<<",\"uint8_resets\":"<<resets<<"}"<<std::endl;
 return fail?1:0;
}
