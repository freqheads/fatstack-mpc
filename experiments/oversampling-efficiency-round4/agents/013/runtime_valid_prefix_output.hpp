#pragma once
#include <array>
#include <cstddef>
#include <cstring>
#include <memory>
#include <type_traits>
namespace dsp_lab { namespace runtime {
// Prepared storage is deliberately uninitialized. Only committed prefixes may escape.
template<class T, std::size_t Channels> class ValidPrefixOutput {
 static_assert(std::is_trivially_copyable<T>::value,"bit-copy samples required");
 std::array<std::unique_ptr<T[]>,Channels> data_;
 std::size_t capacity_=0,requested_=0,valid_=0;
public:
 void prepare(std::size_t capacity) {
  std::array<std::unique_ptr<T[]>,Channels> replacement;
  if(capacity)for(auto& p:replacement)p.reset(new T[capacity]);
  data_=std::move(replacement);capacity_=capacity;reset();
 }
 void reset() noexcept {requested_=valid_=0;}
 bool begin(std::size_t requested) noexcept {
  reset(); if(requested>capacity_)return false;requested_=requested;return true;
 }
 bool append(const T*const* source,std::size_t count) noexcept {
  if(count>requested_-valid_)return false;
  if(count){if(!source)return false;for(std::size_t c=0;c<Channels;++c)if(!source[c])return false;
   for(std::size_t c=0;c<Channels;++c)std::memcpy(data_[c].get()+valid_,source[c],count*sizeof(T));}
  valid_+=count;return true;
 }
 bool copyPrefix(T*const* target,std::size_t count) const noexcept {
  if(count>valid_)return false;
  if(count){if(!target)return false;for(std::size_t c=0;c<Channels;++c)if(!target[c])return false;
   for(std::size_t c=0;c<Channels;++c)std::memcpy(target[c],data_[c].get(),count*sizeof(T));}
  return true;
 }
 std::size_t valid()const noexcept{return valid_;}
 std::size_t requested()const noexcept{return requested_;}
 std::size_t capacity()const noexcept{return capacity_;}
};
}}
