/* Trusted Linux local-only one-shot byte exchange using the existing Bind C ABI.
 * The HTTP policy, message formatting and parsing are ordinary Bind library code.
 * This provider never resolves addresses, listens, follows redirects, retries,
 * or exposes a socket/port/timeout to graph source. A sent request is an external
 * effect and cannot be rolled back on error. */
#define _GNU_SOURCE
#include "loopback_transport.h"
#include <sys/socket.h>
#include <netinet/in.h>
#include <poll.h>
#include <errno.h>
#include <unistd.h>
#include <time.h>
#include <limits.h>
#include <string.h>
static unsigned configured_port,configured_timeout,configured_max;
static unsigned lifecycle; /* 0 unconfigured, 1 configured, 2 closed */
static uint64_t calls,opened,closed,live,sent,received;
static const char* status="not_configured";
int bind_loopback_configure(unsigned port,unsigned timeout_ms,unsigned max_response){
 if(lifecycle||port<1||port>65535||timeout_ms<1||timeout_ms>10000||max_response<1||max_response>4096)return BC_BAD_ARGUMENT;
 configured_port=port;configured_timeout=timeout_ms;configured_max=max_response;lifecycle=1;status="ready";return BC_OK;
}
void bind_loopback_shutdown(void){lifecycle=2;}
uint64_t bind_loopback_stats(unsigned i){switch(i){case 0:return calls;case 1:return opened;case 2:return closed;case 3:return live;case 4:return sent;case 5:return received;default:return 0;}}
const char* bind_loopback_status(void){return status;}
static int64_t now_ms(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)!=0)return -1;return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static int wait_fd(int fd,short events,int64_t deadline){
 for(;;){int64_t now=now_ms();if(now<0){status="clock_error";return -1;}if(now>=deadline){status="timeout";return -1;}int64_t n=deadline-now;
  struct pollfd p={fd,events,0};int r=poll(&p,1,(int)n);if(r<0&&errno==EINTR)continue;if(r<0){status="poll_error";return -1;}if(r==0){status="timeout";return -1;}if(p.revents&POLLNVAL){status="poll_error";return -1;}if(p.revents&(events|POLLERR|POLLHUP))return 0;}
}
static int alive_deadline(int64_t deadline){int64_t n=now_ms();if(n<0){status="clock_error";return 0;}if(n>=deadline){status="timeout";return 0;}return 1;}
static int exchange(const BindCArg*a,size_t n,BindCResult*r){
 if(lifecycle!=1||calls){status="not_configured_or_single_exchange_used";return BC_FAILED;}
 if(!a||n!=1||a[0].kind!=BC_BYTES||!a[0].data||a[0].size<1||a[0].size>4096||!r||r->kind!=BC_BYTES||!r->data||r->size||configured_max>r->capacity){status="invalid_request_bounds";return BC_BAD_ARGUMENT;}
 ++calls;int result=BC_FAILED,fd=-1;int64_t start=now_ms();if(start<0){status="clock_error";return result;}int64_t deadline=start+configured_timeout;
 fd=socket(AF_INET,SOCK_STREAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);if(fd<0){status="socket_error";return result;}++opened;++live;
 struct sockaddr_in endpoint;memset(&endpoint,0,sizeof endpoint);endpoint.sin_family=AF_INET;endpoint.sin_port=htons((uint16_t)configured_port);endpoint.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
 int rc=connect(fd,(const struct sockaddr*)&endpoint,sizeof endpoint);if(rc<0&&errno!=EINPROGRESS){status=errno==ECONNREFUSED?"connection_refused":"connect_error";goto done;}
 if(rc<0){if(wait_fd(fd,POLLOUT,deadline)<0)goto done;int err=0;socklen_t sz=sizeof err;if(getsockopt(fd,SOL_SOCKET,SO_ERROR,&err,&sz)<0){status="connect_error";goto done;}if(err){status=err==ECONNREFUSED?"connection_refused":"connect_error";goto done;}}
 size_t used=0;while(used<a[0].size){if(!alive_deadline(deadline))goto done;ssize_t wr=send(fd,a[0].data+used,a[0].size-used,MSG_NOSIGNAL);if(wr<0&&errno==EINTR)continue;if(wr<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(fd,POLLOUT,deadline)<0)goto done;continue;}if(wr<=0){status="send_error";goto done;}used+=(size_t)wr;sent+=(uint64_t)wr;}
 if(shutdown(fd,SHUT_WR)!=0){status="shutdown_error";goto done;}
 used=0;for(;;){if(!alive_deadline(deadline))goto done;unsigned char extra;int full=used==configured_max;unsigned char *dst=full?&extra:r->data+used;size_t capacity=full?1:configured_max-used;
  ssize_t rd=recv(fd,dst,capacity,0);if(rd<0&&errno==EINTR)continue;if(rd<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(fd,POLLIN,deadline)<0)goto done;continue;}if(rd<0){status="receive_error";goto done;}if(rd==0){r->size=used;status="completed_eof";result=BC_OK;break;}received+=(uint64_t)rd;if(full){status="response_limit";goto done;}used+=(size_t)rd;}
 done: if(fd>=0){(void)close(fd);++closed;--live;}if(result!=BC_OK)r->size=0;return result;
}
#define BYTES_T {BC_BYTES,NULL,4096}
static const BindCPort ports[]={{"request",BYTES_T}};
static const BindCOperation ops[]={{"exchange",1,ports,BYTES_T,0,exchange}};
const BindCManifest bind_loopback_transport_v1={ BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.HttpTransport.Loopback","1",0,NULL,0,NULL,1,ops };
