/* GENERATED trusted build-time policy */
static const char *const java_exec="/usr/lib/jvm/java-21-openjdk-amd64/bin/java";
static const FilePin pin_java={"/usr/lib/jvm/java-21-openjdk-amd64/bin/java",14384,"4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70"};
static const FilePin pin_modules={"/usr/lib/jvm/java-21-openjdk-amd64/lib/modules",141124896,"04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac"};
static const FilePin pin_release={"/usr/lib/jvm/java-21-openjdk-amd64/release",1212,"7c62f38a96da5ad023e5884844cf1b64b05d01b346065ae234d3b330995a7a11"};
static const FilePin* const pins[]={&pin_java,&pin_modules,&pin_release};
static const Spec specs_0[]={{BC_I64,INT64_C(0),INT64_C(4096),0}};
static const BindCPort ports_0[]={{"capacity_bits",{BC_I64,NULL,0}}};
static int call_0(const BindCArg *a,size_t n,BindCResult*r){return invoke(0,a,n,r);}
static const Spec specs_1[]={{BC_I64,INT64_C(0),INT64_C(4096),0},{BC_I64,INT64_C(0),INT64_C(4096),0}};
static const BindCPort ports_1[]={{"receiver",{BC_HANDLE,"Jdk.BitSet",0}},{"from",{BC_I64,NULL,0}},{"to",{BC_I64,NULL,0}}};
static int call_1(const BindCArg *a,size_t n,BindCResult*r){return invoke(1,a,n,r);}
static const Spec specs_2[]={{BC_I64,INT64_C(0),INT64_C(4095),0}};
static const BindCPort ports_2[]={{"receiver",{BC_HANDLE,"Jdk.BitSet",0}},{"index",{BC_I64,NULL,0}}};
static int call_2(const BindCArg *a,size_t n,BindCResult*r){return invoke(2,a,n,r);}
static const Spec specs_3[]={{BC_I64,INT64_C(0),INT64_C(4095),0}};
static const BindCPort ports_3[]={{"receiver",{BC_HANDLE,"Jdk.BitSet",0}},{"index",{BC_I64,NULL,0}}};
static int call_3(const BindCArg *a,size_t n,BindCResult*r){return invoke(3,a,n,r);}
static const BindCPort ports_4[]={{"receiver",{BC_HANDLE,"Jdk.BitSet",0}}};
static int call_4(const BindCArg *a,size_t n,BindCResult*r){return invoke(4,a,n,r);}
static const BindCPort ports_5[]={{"receiver",{BC_HANDLE,"Jdk.BitSet",0}}};
static int call_5(const BindCArg *a,size_t n,BindCResult*r){return invoke(5,a,n,r);}
static const BindCPort ports_6[]={{"receiver",{BC_HANDLE,"Jdk.BitSet",0}}};
static int call_7(const BindCArg *a,size_t n,BindCResult*r){return invoke(7,a,n,r);}
static const Spec specs_8[]={{BC_BYTES,INT64_C(0),INT64_C(0),4096},{BC_I64,INT64_C(0),INT64_C(4096),0},{BC_I64,INT64_C(0),INT64_C(4096),0}};
static const BindCPort ports_8[]={{"receiver",{BC_HANDLE,"Jdk.CRC32",0}},{"bytes",{BC_BYTES,NULL,4096}},{"offset",{BC_I64,NULL,0}},{"count",{BC_I64,NULL,0}}};
static int call_8(const BindCArg *a,size_t n,BindCResult*r){return invoke(8,a,n,r);}
static const BindCPort ports_9[]={{"receiver",{BC_HANDLE,"Jdk.CRC32",0}}};
static int call_9(const BindCArg *a,size_t n,BindCResult*r){return invoke(9,a,n,r);}
static const BindCPort ports_10[]={{"receiver",{BC_HANDLE,"Jdk.CRC32",0}}};
static int call_10(const BindCArg *a,size_t n,BindCResult*r){return invoke(10,a,n,r);}
static const BindCPort ports_11[]={{"receiver",{BC_HANDLE,"Jdk.CRC32",0}}};
static const OpSpec operations[]={
{0,1,0,1,specs_0,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{0,0,0,2,specs_1,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{0,0,0,1,specs_2,{BC_BOOL,INT64_C(0),INT64_C(1),0}},
{0,0,0,1,specs_3,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{0,0,0,0,NULL,{BC_I64,INT64_C(0),INT64_C(4096),0}},
{0,0,0,0,NULL,{BC_BYTES,INT64_C(0),INT64_C(0),512}},
{0,0,1,0,NULL,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{1,1,0,0,NULL,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{1,0,0,3,specs_8,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{1,0,0,0,NULL,{BC_I64,INT64_C(0),INT64_C(4294967295),0}},
{1,0,0,0,NULL,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
{1,0,1,0,NULL,{BC_UNIT,INT64_C(0),INT64_C(0),0}},
};
static void release_0(void*h){release_handle(0,h);}
static void release_1(void*h){release_handle(1,h);}
static const BindCResource resources[]={
{"Jdk.BitSet",release_0},
{"Jdk.CRC32",release_1},
};
static const BindCOperation manifest_ops[]={
{"bitset_open",1,ports_0,{BC_HANDLE,"Jdk.BitSet",0},0,call_0},
{"bitset_set_range",3,ports_1,{BC_UNIT,NULL,0},0,call_1},
{"bitset_get",2,ports_2,{BC_BOOL,NULL,0},0,call_2},
{"bitset_flip",2,ports_3,{BC_UNIT,NULL,0},0,call_3},
{"bitset_count",1,ports_4,{BC_I64,NULL,0},0,call_4},
{"bitset_bytes",1,ports_5,{BC_BYTES,NULL,512},0,call_5},
{"bitset_close",1,ports_6,{BC_UNIT,NULL,0},BC_RELEASE_HANDLE,NULL},
{"crc_open",0,NULL,{BC_HANDLE,"Jdk.CRC32",0},0,call_7},
{"crc_update",4,ports_8,{BC_UNIT,NULL,0},0,call_8},
{"crc_value",1,ports_9,{BC_I64,NULL,0},0,call_9},
{"crc_reset",1,ports_10,{BC_UNIT,NULL,0},0,call_10},
{"crc_close",1,ports_11,{BC_UNIT,NULL,0},BC_RELEASE_HANDLE,NULL},
};
const BindCManifest bind_jvm_objects_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,0x01020304,sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.Jdk.Objects","21.0.13.1",0,NULL,sizeof(resources)/sizeof(*resources),resources,sizeof(manifest_ops)/sizeof(*manifest_ops),manifest_ops};
