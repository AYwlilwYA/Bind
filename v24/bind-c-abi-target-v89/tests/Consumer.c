#include "bind_cabi.h"
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
/* No generated implementation headers, Bind runtime, or source parsing. */
int main(void) {
    char mode[24]; int64_t a,b,c,d,e; unsigned long id;
    while (scanf("%lu %23s %" SCNd64 " %" SCNd64 " %" SCNd64 " %" SCNd64 " %" SCNd64,&id,mode,&a,&b,&c,&d,&e)==7) {
        int64_t value=INT64_C(987654321012345); uint8_t boolean=UINT8_C(211); int32_t status=-1; int is_bool=0;
        if (!strcmp(mode,"report")) status=bind_report(a,b,(uint8_t)c,d,e,&value);
        else if (!strcmp(mode,"quote")) status=bind_quote(a,(uint8_t)b,c,d,&value);
        else if (!strcmp(mode,"eligible")) {is_bool=1;status=bind_eligible((uint8_t)a,b,c,&boolean);}
        else if (!strcmp(mode,"triangle")) status=bind_triangle(a,&value);
        else if (!strcmp(mode,"risk")) {is_bool=1;status=bind_risk(a,b,&boolean);}
        else if (!strcmp(mode,"checkDivide")) {is_bool=1;status=bind_check_divide(a,(uint8_t)b,c,&boolean);}
        else if (!strcmp(mode,"nullOutput")){status=bind_triangle(a,NULL);}
        else return 9;
        if (status!=BIND_OK && (value!=INT64_C(987654321012345)||boolean!=UINT8_C(211))) return 10;
        printf("%lu %" PRId32 " %" PRId64 "\n",id,status,status==BIND_OK?(is_bool?(int64_t)boolean:value):INT64_C(0));
    }
    return feof(stdin)?0:11;
}
