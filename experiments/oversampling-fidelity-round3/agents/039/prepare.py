from pathlib import Path
import shutil
R=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');H=R/'experiments/oversampling-fidelity-round3/agents/039';T=Path('/private/tmp/fatstack-r3-039');T.mkdir(exist_ok=True)
shutil.copytree('/private/tmp/fatstack-r3-038/dsp-lab',T/'dsp-lab',dirs_exist_ok=True)
shutil.copytree('/private/tmp/fatstack-r3-038/src',T/'src',dirs_exist_ok=True)
p=T/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_neon_bounded_symmetric_fir.hpp';s=p.read_text().replace('bool eligible_=false;','bool eligible_=false; bool historyCertified_=true;')
s=s.replace('fast_=slow_=0;', 'fast_=slow_=0;historyCertified_=true;')
s=s.replace('std::copy(o.s_.begin(),o.s_.end(),s_.begin());return true;','std::copy(o.s_.begin(),o.s_.end(),s_.begin());historyCertified_=o.historyCertified_;return true;')
s=s.replace('bool process(const float* in,float* out,std::size_t count)noexcept{','''bool historyIsCertifiedBounded()const noexcept{return historyCertified_;}
 // Precondition: every current input is finite and abs(input)<=configured bound.
 // A false history certificate triggers the checked route; caller cannot assert history.
 bool processAssumingBounded(const float* in,float* out,std::size_t count)noexcept{
  return processImpl(in,out,count,historyCertified_);
 }
 bool process(const float* in,float* out,std::size_t count)noexcept{return processImpl(in,out,count,false);}
private:
 bool processImpl(const float* in,float* out,std::size_t count,bool certified)noexcept{''')
s=s.replace('for(std::size_t i=0;safe&&i<h+count;++i)', 'for(std::size_t i=0;!certified&&safe&&i<h+count;++i)')
s=s.replace('std::memmove(s_.data(),s_.data()+count,h*sizeof(float));return true;', '''std::memmove(s_.data(),s_.data()+count,h*sizeof(float));
  historyCertified_=certified||safe;
  if(!historyCertified_){historyCertified_=true;for(std::size_t i=0;i<h;++i)if(!std::isfinite(s_[i])||std::abs(s_[i])>bound_){historyCertified_=false;break;}}
  return true;''')
p.write_text(s);(H/p.name).write_text(s)
p=T/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_hermite_tanh_block.hpp';s=p.read_text();s=s.replace(' float operator()(float input)', ''' // Constructor table coefficients, not a universal Cells assumption. Conservative
 // absolute Horner enclosure for t in [0,1], one Float rounding per FMA.
 double coefficientRoundoffBound()const noexcept {
  if constexpr(Cells!=512)return std::numeric_limits<double>::infinity();
  if(10.f*(float(Cells)/10.f)>float(Cells))return std::numeric_limits<double>::infinity();
  const double e=std::ldexp(1.,-23),tiny=std::numeric_limits<float>::denorm_min();double worst=1;
  for(const auto& c:table_){double b=std::abs(double(c[3]));for(int j=2;j>=0;--j)b=(b+std::abs(double(c[j])))*(1+e)+tiny;worst=std::max(worst,b);}
  return worst;
 }
 double softClipMagnitudeBound()const noexcept {
  const double e=std::ldexp(1.,-23);return coefficientRoundoffBound()*(1+e)*(1+e)+4*std::numeric_limits<float>::denorm_min();
 }
 float operator()(float input)''');p.write_text(s)
p=T/'src/LimiterIsland.h';s=p.read_text().replace('unsigned(f));}', 'unsigned(f),2.f);}')
s=s.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','''// Only constant-knee Hermite output has the table-specific proof.
                if(constantKnee && fatstackHermiteBlock.softClipMagnitudeBound()<2.)
                    down[c].processAssumingBounded(hi.data(),output[c].data(),std::size_t(count*factor));
                else down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));''')
# Cache constructor-specific proof rather than loop through table in callback.
s=s.replace('inline const dsp_lab::runtime::HermiteTanhBlock<512> fatstackHermiteBlock;', 'inline const dsp_lab::runtime::HermiteTanhBlock<512> fatstackHermiteBlock;\ninline const bool fatstackHermiteBounded2=fatstackHermiteBlock.softClipMagnitudeBound()<2.;').replace('fatstackHermiteBlock.softClipMagnitudeBound()<2.)','fatstackHermiteBounded2)')
p.write_text(s)
