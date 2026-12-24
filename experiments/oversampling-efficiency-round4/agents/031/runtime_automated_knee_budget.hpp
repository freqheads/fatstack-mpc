#pragma once
#include <algorithm>
#include <cmath>
#include <limits>
namespace dsp_lab::runtime {
// Private affine-input/affine-knee exact-real quadrature model, NOT a FIR permit.
struct AutomatedKneeBudget {
 bool valid=false;
 double fixedKnee=std::numeric_limits<double>::infinity();
 double kneeVariation=std::numeric_limits<double>::infinity();
 double total=std::numeric_limits<double>::infinity();
 static AutomatedKneeBudget evaluate(double a,double b,double k0,double k1,unsigned m,unsigned n,bool affineKnee=true) noexcept {
  if(!affineKnee||!std::isfinite(a)||!std::isfinite(b)||!std::isfinite(k0)||!std::isfinite(k1)||!(k0>0&&k0<1)||!(k1>=0&&k1<=1)||m<1||n<1||m>64||n>64)return {};
  double M=std::max(std::abs(a),std::abs(b))<=k0?0.:4./(3.*std::sqrt(3.)*(1.-k0));
  double d=b-a, fixed=M*d*d/12.*(1./(double(m)*m)+1./(double(n)*n));
  // |partial softClip/partial knee| <= 2 for k in [0,1]. Each
  // normalized trapezoid has average |k(t)-k0| = |k1-k0|/2.
  double variation=2.*std::abs(k1-k0),total=fixed+variation;
  if(!std::isfinite(total))return {};
  return {true,fixed,variation,total};
 }
};
}
