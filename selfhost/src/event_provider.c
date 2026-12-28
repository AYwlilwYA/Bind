#include "bind_event_c.h"
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <threads.h>
#include <stdatomic.h>
#define EVENT_ID "@callback/builtin-c.i64"
typedef struct Work { BindEventSink sink; void* cookie; BindEventEnvelope env; int ack; atomic_int done; } Work;
static int publish_work(void* arg) {
    Work* w=arg;w->ack=w->sink(w->cookie,&w->env);atomic_store_explicit(&w->done,1,memory_order_release);return 0;
}
int bind_builtin_event_request_i64(BindEventSink sink,void* cookie,BindEventToken token,
                                   uint64_t context,uint64_t revision,int64_t input,int threaded) {
    if(!sink) return -2;
    if(input>INT64_MAX/3||input<INT64_MIN/3)return -1;
    char payload[64];
    int len=snprintf(payload,sizeof payload,"%" PRId64,input*3);
    if(len<=0||(size_t)len>=sizeof payload)return -2;
    Work work={sink,cookie,{token,context,revision,EVENT_ID,sizeof(EVENT_ID)-1,
                            (const uint8_t*)payload,(size_t)len},BEC_DENIED,ATOMIC_VAR_INIT(0)};
    if(threaded){
        thrd_t worker;
        if(thrd_create(&worker,publish_work,&work)!=thrd_success)return -2;
        int result=0;
        if(thrd_join(worker,&result)!=thrd_success){
            /* Never return a stack cookie while the successfully created
               worker might still be calling it, even on host join failure. */
            while(!atomic_load_explicit(&work.done,memory_order_acquire))thrd_yield();
            (void)thrd_detach(worker);return -2;
        }
        if(result!=0)return -2;
    }else publish_work(&work);
    return work.ack;
}
