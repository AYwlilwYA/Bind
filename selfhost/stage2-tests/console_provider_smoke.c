/* Fixed SDK provider smoke: independent from the actual Bind hello graph. */
#include "console_provider.h"
#include <string.h>
int main(void){
    const uint8_t message[]="provider-smoke";
    BindCArg a={.kind=BC_BYTES,.data=message,.size=sizeof(message)-1};
    BindCResult r={.kind=BC_UNIT};
    if(strcmp(bind_console_v1.package,"Bind.Console")||strcmp(bind_console_v1.version,"1")||bind_console_v1.operation_count!=1)return 1;
    return bind_console_v1.operations[0].invoke(&a,1,&r);
}
