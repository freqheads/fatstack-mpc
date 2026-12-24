#pragma once
#include <array>
#include <memory>
#include <cstddef>
namespace dsp_lab { namespace runtime {
// Path owns its mutable state. Builder(size_t index) returns unique_ptr<Path>.
// prepareThrough is a non-realtime setup call. No allocation in select/get/reset.
template<class Path, std::size_t N> class PreparedCeilingBank {
    std::array<std::unique_ptr<Path>,N> paths_{};
    std::size_t selected_=N;
public:
    template<class Builder> bool prepareThrough(std::size_t count, Builder&& builder) {
        if(count>N)return false;
        for(std::size_t i=0;i<count;++i)if(!paths_[i]) {
            auto candidate=builder(i);if(!candidate)return false;
            paths_[i]=std::move(candidate);
        }
        return true;
    }
    bool select(std::size_t index) noexcept {
        if(index>=N||!paths_[index])return false;
        selected_=index;return true;
    }
    Path* selected() noexcept{return selected_<N?paths_[selected_].get():nullptr;}
    Path* get(std::size_t index) noexcept{return index<N?paths_[index].get():nullptr;}
    const Path* get(std::size_t index) const noexcept{return index<N?paths_[index].get():nullptr;}
    std::size_t readyCount() const noexcept {std::size_t n=0;for(const auto& p:paths_)n+=bool(p);return n;}
    void reset() noexcept {for(auto& p:paths_)if(p)p->reset();}
};
}}
