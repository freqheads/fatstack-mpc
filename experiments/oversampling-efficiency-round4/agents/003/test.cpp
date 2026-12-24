#include <dsp_lab/runtime_tagged_value_cache.hpp>
#include <cassert>
#include <cstring>
#include <limits>
#include <iostream>
int main(){dsp_lab::runtime::TaggedValueCache<float,128> c;int calls=0;
auto one=[&](){++calls;return -0.f;};float a=c.getOrCompute(0,one),b=c.getOrCompute(0,one);assert(calls==1&&std::memcmp(&a,&b,4)==0);
c.getOrCompute(128,[&](){++calls;return 3.f;});c.getOrCompute(0,one);assert(calls==3);
c.reset();c.getOrCompute(0,one);assert(calls==4);
auto max=std::numeric_limits<unsigned long long>::max();assert(c.getOrCompute(max,[]{return 7.f;})==7);assert(c.getOrCompute(0,[]{return 8.f;})==-0.f);
// Negative control: mutating an immutable-key source yields stale output.
float source=2;assert(c.getOrCompute(9,[&]{return source;})==2);source=5;assert(c.getOrCompute(9,[&]{return source;})==2);c.reset();assert(c.getOrCompute(9,[&]{return source;})==5);
std::cout<<"{\"signed_zero_exact\":true,\"same_key_computes_once\":true,\"slot_collision_recomputed\":true,\"reset_invalidates\":true,\"uint64_boundary_checked\":true,\"mutable_source_negative_control_detected\":true}";
}