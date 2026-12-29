/* Generated from actual C header and independent host binding policy. */
#include "bind_c_abi.h"
#include "/usr/include/zlib.h"
#include <limits.h>
#include <stdint.h>
_Static_assert(CHAR_BIT==8 && sizeof(void*)==8 && sizeof(int64_t)==8,"host ABI layout");
_Static_assert(_Generic(&crc32, uLong (*)(uLong, const Bytef *, uInt):1, default:0),"exact declared C function signature 0");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(const Bytef *)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(sizeof(uInt)*CHAR_BIT==32,"actual C carrier width");
_Static_assert(_Generic((uInt)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
static const BindCPort ports_0[]={{"seed",{BC_I64,NULL,0}},{"bytes",{BC_BYTES,NULL,1048576}}};
static int invoke_0(const BindCArg* a,size_t n,BindCResult* r){
    if(!a||!r||n!=2||a[0].kind!=BC_I64||a[0].number < INT64_C(0)||a[0].number > INT64_C(4294967295)||a[1].kind!=BC_BYTES||a[1].size>1048576||(a[1].size&&!a[1].data))return BC_BAD_ARGUMENT;
    static const uint8_t empty_1=0;
    uLong result=crc32((uLong)a[0].number, (const Bytef *)(a[1].size?a[1].data:&empty_1), (uInt)a[1].size);
    if((uint64_t)result > UINT64_C(4294967295))return BC_BAD_ARGUMENT;
    r->kind=BC_I64;r->number=(int64_t)result;r->size=0;return BC_OK;
}
_Static_assert(_Generic(&adler32, uLong (*)(uLong, const Bytef *, uInt):1, default:0),"exact declared C function signature 1");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(const Bytef *)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(sizeof(uInt)*CHAR_BIT==32,"actual C carrier width");
_Static_assert(_Generic((uInt)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
static const BindCPort ports_1[]={{"seed",{BC_I64,NULL,0}},{"bytes",{BC_BYTES,NULL,1048576}}};
static int invoke_1(const BindCArg* a,size_t n,BindCResult* r){
    if(!a||!r||n!=2||a[0].kind!=BC_I64||a[0].number < INT64_C(0)||a[0].number > INT64_C(4294967295)||a[1].kind!=BC_BYTES||a[1].size>1048576||(a[1].size&&!a[1].data))return BC_BAD_ARGUMENT;
    static const uint8_t empty_1=0;
    uLong result=adler32((uLong)a[0].number, (const Bytef *)(a[1].size?a[1].data:&empty_1), (uInt)a[1].size);
    if((uint64_t)result > UINT64_C(4294967295))return BC_BAD_ARGUMENT;
    r->kind=BC_I64;r->number=(int64_t)result;r->size=0;return BC_OK;
}
_Static_assert(_Generic(&crc32_combine, uLong (*)(uLong, uLong, off_t):1, default:0),"exact declared C function signature 2");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(uLong)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((uLong)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==0,"actual C carrier signedness");
_Static_assert(sizeof(off_t)*CHAR_BIT==64,"actual C carrier width");
_Static_assert(_Generic((off_t)0,signed char:1,short:1,int:1,long:1,long long:1,unsigned char:0,unsigned short:0,unsigned int:0,unsigned long:0,unsigned long long:0,default:-1)==1,"actual C carrier signedness");
static const BindCPort ports_2[]={{"left",{BC_I64,NULL,0}},{"right",{BC_I64,NULL,0}},{"right_length",{BC_I64,NULL,0}}};
static int invoke_2(const BindCArg* a,size_t n,BindCResult* r){
    if(!a||!r||n!=3||a[0].kind!=BC_I64||a[0].number < INT64_C(0)||a[0].number > INT64_C(4294967295)||a[1].kind!=BC_I64||a[1].number < INT64_C(0)||a[1].number > INT64_C(4294967295)||a[2].kind!=BC_I64||a[2].number < INT64_C(0)||a[2].number > INT64_C(1048576))return BC_BAD_ARGUMENT;
    uLong result=crc32_combine((uLong)a[0].number, (uLong)a[1].number, (off_t)a[2].number);
    if((uint64_t)result > UINT64_C(4294967295))return BC_BAD_ARGUMENT;
    r->kind=BC_I64;r->number=(int64_t)result;r->size=0;return BC_OK;
}
static const BindCOperation operations[]={{"crc32",2,ports_0,{BC_I64,NULL,0},0,invoke_0},{"adler32",2,ports_1,{BC_I64,NULL,0},0,invoke_1},{"crc32_combine",3,ports_2,{BC_I64,NULL,0},0,invoke_2}};
const BindCManifest bind_generated_c_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.Zlib","1.3.1",0,NULL,0,NULL,sizeof(operations)/sizeof(operations[0]),operations};
