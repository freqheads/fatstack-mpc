#include <dsp_lab/runtime_causal_crest_witness.hpp>
#include <cstdio>
#include <limits>
using W=dsp_lab::runtime::CausalCrestWitness;
int main(){W w({1});double x=.9;auto u=w.classify(&x,1,.9,1e-12);auto i=w.classify(&x,1,.9,-1);x=-0.;auto z=w.classify(&x,1,.9,1e-12);x=std::numeric_limits<double>::denorm_min();auto d=w.classify(&x,1,.9,1e-12);bool ok=u.verdict==W::Verdict::undecided&&i.verdict==W::Verdict::invalid&&z.verdict==W::Verdict::below&&d.verdict==W::Verdict::below;const char* s="{\"targeted_checks\":4,\"undecided_requires_high_fallback\":true,\"invalid_requires_high_fallback\":true}\n";std::fputs(s,stdout);std::fputs(s,stderr);return !ok;}
