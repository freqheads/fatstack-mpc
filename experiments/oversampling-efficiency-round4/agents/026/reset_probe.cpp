#include <dsp_lab/runtime_revision_value_cache.hpp>
#include <iostream>
#include <limits>
int main(){dsp_lab::runtime::RevisionValueCache<float,128> c;unsigned checks=0,fail=0,calls=0;auto get=[&](unsigned long long frame,unsigned long long rev,float x){return c.getOrCompute(frame,rev,[&]{++calls;return x;});};
auto check=[&](bool ok){++checks;if(!ok)++fail;};
check(get(0,0,1)==1);check(get(0,0,2)==1);c.reset();check(get(0,0,2)==2);check(get(128,0,3)==3);check(get(0,0,4)==4);check(get(0,1,5)==5);const auto u=std::numeric_limits<unsigned long long>::max();check(get(u,0,6)==6);check(get(0,2,7)==7);c.reset();check(get(u,0,8)==8);check(get(0,0,9)==9);check(calls==9);std::cout<<checks<<":"<<fail<<":"<<calls<<"\n";std::cerr<<"{\"checks\":"<<checks<<",\"failures\":"<<fail<<",\"computes\":"<<calls<<"}\n";return fail?1:0;}
