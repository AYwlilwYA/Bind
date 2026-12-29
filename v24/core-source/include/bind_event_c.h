#ifndef BIND_EVENT_C_H
#define BIND_EVENT_C_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Narrow in-process callback ABI for trusted, statically linked platform
   adapters. Context/version/token are data, not process addresses. The
   callback copies payload bytes before return; no pointer escapes. */
typedef struct BindEventToken { uint64_t hi,lo; } BindEventToken;
typedef struct BindEventEnvelope {
    BindEventToken token;
    uint64_t context,revision;
    const char* event;
    size_t event_size;
    const uint8_t* json;
    size_t json_size;
} BindEventEnvelope;
enum BindEventAck {
    BEC_ACCEPTED=0, BEC_DUPLICATE=1, BEC_DENIED=2, BEC_E_IDENTITY=3,
    BEC_E_TYPE=4, BEC_EXPIRED=5, BEC_REVOKED=6, BEC_RESOURCE=7
};
typedef int (*BindEventSink)(void*,const BindEventEnvelope*);
/* Actual C adapter computes input*3 then calls the sink, optionally using a
   native C11 thread. It joins the provider thread before returning. */
int bind_builtin_event_request_i64(BindEventSink,void*,BindEventToken,
                                   uint64_t context,uint64_t revision,
                                   int64_t input,int threaded);
#ifdef __cplusplus
}
#endif
#endif
