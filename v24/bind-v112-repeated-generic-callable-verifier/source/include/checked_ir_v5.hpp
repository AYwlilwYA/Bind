#pragma once
#include "ir.hpp"
#include <memory>
#include <set>
#include <utility>
namespace bind {
// Source-independent wire modules. No layout change to Program or Value.
Json describe_checked_ir_v5(const Program&);
Program load_checked_ir_v5(const Json&);
// Opaque independent proof for a sealed local closed Float execution.
// Raw Program/old VM/native APIs cannot use this as authorization.
class ClosedFloatAdmission final {
 using Site=std::pair<uint32_t,uint32_t>;
 const std::shared_ptr<const Program> program_;
 const std::string digest_;
 const std::map<Site,uint32_t> constructs_;
 const std::map<Site,std::set<uint32_t>> invokes_;
 ClosedFloatAdmission(std::shared_ptr<const Program> p,std::string hash,
                      std::map<Site,uint32_t> c,std::map<Site,std::set<uint32_t>> i)
  :program_(std::move(p)),digest_(std::move(hash)),constructs_(std::move(c)),invokes_(std::move(i)){}
 friend std::shared_ptr<const ClosedFloatAdmission> verify_closed_float_wire(const Json&,std::string_view);
public:
 ClosedFloatAdmission(const ClosedFloatAdmission&)=delete;
 ClosedFloatAdmission& operator=(const ClosedFloatAdmission&)=delete;
 const std::shared_ptr<const Program>& program()const noexcept{return program_;}
 const std::string& checked_ir_sha256()const noexcept{return digest_;}
 bool construct_permitted(uint32_t fn,uint32_t pc,uint32_t target)const{
  auto i=constructs_.find({fn,pc});return i!=constructs_.end()&&i->second==target;
 }
 bool invoke_permitted(uint32_t fn,uint32_t pc,uint32_t target)const{
  auto i=invokes_.find({fn,pc});return i!=invokes_.end()&&i->second.contains(target);
 }
};
std::shared_ptr<const ClosedFloatAdmission> verify_closed_float_wire(const Json&,std::string_view);
bool closed_float_wire_candidate(const Json&); // routing hint ONLY, not proof
}
