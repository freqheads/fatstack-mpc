#pragma once
#include <cmath>
#include <algorithm>
#include <limits>
namespace dsp_lab::runtime {
// Exact-real trapezoidal quadrature budget on ONE affine segment, fixed knee.
// This is not a FIR/interpolation/alias certificate.
struct CurvatureQuadratureBudget {
 bool valid=false; double bound=std::numeric_limits<double>::infinity();
 static CurvatureQuadratureBudget evaluate(double a,double b,double k0,double k1,unsigned m,unsigned n){
  if(!std::isfinite(a)||!std::isfinite(b)||!std::isfinite(k0)||!std::isfinite(k1)||k0!=k1||!(k0>0&&k0<1)||m<1||n<1)return {};
  const double M=std::max(std::abs(a),std::abs(b))<=k0?0.:4./(3.*std::sqrt(3.)*(1.-k0));
  const double d=b-a;return {true,M*d*d/12.*(1./(double(m)*m)+1./(double(n)*n))};
 }
};
}
