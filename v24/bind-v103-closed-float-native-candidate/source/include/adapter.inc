// Auto-generated exact JVM typed carrier manifest.
static int invoke_java(size_t,const BindCArg*,size_t,BindCResult*) noexcept;
static const BindCPort ports_0[]={{"left",{BC_I64,nullptr,0}},{"right",{BC_I64,nullptr,0}}};
static const JSpec spec_0[]={{BC_I64,INT64_MIN,INT64_MAX,0},{BC_I64,INT64_MIN,INT64_MAX,0}};
static int adapter_0(const BindCArg* a,size_t n,BindCResult* r) noexcept {return invoke_java(0,a,n,r);}
static const BindCPort ports_1[]={{"left",{BC_BYTES,nullptr,65536}},{"right",{BC_BYTES,nullptr,65536}}};
static const JSpec spec_1[]={{BC_BYTES,INT64_C(0),INT64_C(0),65536},{BC_BYTES,INT64_C(0),INT64_C(0),65536}};
static int adapter_1(const BindCArg* a,size_t n,BindCResult* r) noexcept {return invoke_java(1,a,n,r);}
static const BindCPort ports_2[]={{"bytes",{BC_BYTES,nullptr,65536}},{"length",{BC_I64,nullptr,0}}};
static const JSpec spec_2[]={{BC_BYTES,INT64_C(0),INT64_C(0),65536},{BC_I64,INT64_C(0),INT64_C(65536),0}};
static int adapter_2(const BindCArg* a,size_t n,BindCResult* r) noexcept {return invoke_java(2,a,n,r);}
static const BindCPort ports_3[]={{"bytes",{BC_BYTES,nullptr,64}}};
static const JSpec spec_3[]={{BC_BYTES,INT64_C(0),INT64_C(0),64}};
static int adapter_3(const BindCArg* a,size_t n,BindCResult* r) noexcept {return invoke_java(3,a,n,r);}
static const JOperation jops[]={{spec_0,2,{BC_I64,INT64_MIN,INT64_MAX,0}},{spec_1,2,{BC_I64,(-INT64_C(1)),INT64_C(65536),0}},{spec_2,2,{BC_BYTES,INT64_C(0),INT64_C(0),65536}},{spec_3,1,{BC_I64,INT64_MIN,INT64_MAX,0}}};
static const BindCOperation operations[]={{"add_exact",2,ports_0,{BC_I64,nullptr,0},0,adapter_0},{"mismatch",2,ports_1,{BC_I64,nullptr,0},0,adapter_1},{"copy_bytes",2,ports_2,{BC_BYTES,nullptr,65536},0,adapter_2},{"bigint_long",1,ports_3,{BC_I64,nullptr,0},0,adapter_3}};
extern "C" const BindCManifest bind_generated_java_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.Jdk","21.0.13.1",0,nullptr,0,nullptr,sizeof(operations)/sizeof(operations[0]),operations};
