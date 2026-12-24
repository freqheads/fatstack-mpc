#pragma once
#include <cstdint>
#include <limits>
#include <numeric>
namespace dsp_lab { namespace runtime {
// Exact rational duration, checked integer arithmetic; no allocation or clock reads.
class RationalSafetyHold {
    std::uint64_t durationN_=1,durationD_=4,n_=1,d_=4,rateN_=48000,rateD_=1;
    static bool mul(std::uint64_t a,std::uint64_t b,std::uint64_t& out) {
        if(b&&a>std::numeric_limits<std::uint64_t>::max()/b)return false;
        out=a*b;return true;
    }
public:
    bool configure(std::uint64_t n,std::uint64_t d) {
        if(!d)return false;const auto g=std::gcd(n,d);durationN_=n/g;durationD_=d/g;reset();return true;
    }
    bool setRate(std::uint64_t n,std::uint64_t d=1) {
        if(!n||!d)return false;const auto g=std::gcd(n,d);rateN_=n/g;rateD_=d/g;return true;
    }
    void reset(){n_=durationN_;d_=durationD_;}
    bool eligible()const{return n_==0;}
    // Returns false on checked overflow without modifying elapsed duration.
    bool appendSafe(std::uint64_t frames=1) {
        if(!frames||!n_)return true;
        std::uint64_t en;
        if(!mul(frames,rateD_,en))return false;
        auto ed=rateN_;auto q=std::gcd(en,ed);en/=q;ed/=q;
        const auto g=std::gcd(d_,ed),a=ed/g,b=d_/g;
        std::uint64_t left,right,den;
        if(!mul(n_,a,left)||!mul(en,b,right))return false;
        if(right>=left){n_=0;d_=1;return true;}
        if(!mul(d_,a,den))return false;
        auto num=left-right;q=std::gcd(num,den);n_=num/q;d_=den/q;return true;
    }
    bool observe(bool safe){if(!safe){reset();return true;}return appendSafe();}
    std::uint64_t remainingNumerator()const{return n_;}
    std::uint64_t remainingDenominator()const{return d_;}
};
}}
