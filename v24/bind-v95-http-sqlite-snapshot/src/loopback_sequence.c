/* Bounded sequential local listener; one active accepted connection.
 * V92's framing algorithm is reused verbatim (exact extracted header).
 * No new graph runtime rule. Host state is not a graph socket handle. */
#define _GNU_SOURCE
#include "loopback_sequence.h"
#include <sys/socket.h>
#include <netinet/in.h>
#include <poll.h>
#include <errno.h>
#include <unistd.h>
#include <time.h>
#include <string.h>
#define MAX_REQUESTS 32
static unsigned port,timeout,request_cap,response_cap,max_requests,state;
static int listener=-1,peer=-1;
static int64_t deadline;
static uint64_t receives,replies,listeners_opened,listeners_closed,peers_opened,peers_closed,bytes_read,bytes_written,completed,receive_attempts,reply_attempts;
static const char*status="not_configured";
typedef struct {uint64_t read,sent;unsigned framed,replied,closed;const char *outcome;} RequestEvent;
static RequestEvent events[MAX_REQUESTS];static RequestEvent*current;
static void close_listener(void){if(listener>=0){close(listener);listener=-1;++listeners_closed;}}
static void close_peer(void){if(peer>=0){close(peer);peer=-1;++peers_closed;if(current)current->closed=1;}if(current){current->outcome=status;current=NULL;}}
static void close_all(void){close_peer();close_listener();}
static int64_t now_ms(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)!=0)return -1;return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static int remaining(void){int64_t t=now_ms();if(t<0){status="clock_error";return -1;}if(t>=deadline){status="timeout";return -1;}return (int)(deadline-t);}
static int wait_fd(int fd,short e){for(;;){int n=remaining();if(n<0)return -1;struct pollfd p={fd,e,0};int r=poll(&p,1,n);if(r<0&&errno==EINTR)continue;if(r<0||p.revents&POLLNVAL){status="poll_error";return -1;}if(r==0){status="timeout";return -1;}if(p.revents&(e|POLLERR|POLLHUP))return 0;}}
int bind_sequence_configure(unsigned p,unsigned t,unsigned req,unsigned res,unsigned max){if(state||p<1||p>65535||t<1||t>10000||req<1||req>4096||res<1||res>4096||max<1||max>MAX_REQUESTS)return BC_BAD_ARGUMENT;port=p;timeout=t;request_cap=req;response_cap=res;max_requests=max;state=1;status="ready";return BC_OK;}
int bind_sequence_completed(void){return completed>0&&completed==peers_opened&&(state==1||state==4);}
void bind_sequence_shutdown(void){if(state==2)status="aborted_without_reply";else if(state==1)status=completed?"completed_early":"unused";close_all();state=3;}
const char* bind_sequence_status(void){return status;}
uint64_t bind_sequence_stats(unsigned i){switch(i){case 0:return receives;case 1:return replies;case 2:return listeners_opened;case 3:return listeners_closed;case 4:return peers_opened;case 5:return peers_closed;case 6:return bytes_read;case 7:return bytes_written;case 8:return (listener>=0)+(peer>=0);case 9:return completed;case 10:return receive_attempts;case 11:return reply_attempts;default:return 0;}}
uint64_t bind_sequence_event(unsigned ordinal,unsigned field){if(ordinal<1||ordinal>peers_opened||ordinal>MAX_REQUESTS)return 0;const RequestEvent*e=&events[ordinal-1];switch(field){case 0:return e->read;case 1:return e->sent;case 2:return e->framed;case 3:return e->replied;case 4:return e->closed;default:return 0;}}
const char* bind_sequence_event_status(unsigned ordinal){if(ordinal<1||ordinal>peers_opened||ordinal>MAX_REQUESTS)return "invalid_ordinal";const char*s=events[ordinal-1].outcome;return s?s:"pending";}
#include "loopback_framing_verbatim.h"
static int receive_request(const BindCArg*a,size_t n,BindCResult*r){
 ++receive_attempts;
 if(state==4||peers_opened>=max_requests){status="request_count_limit";close_all();state=3;return BC_FAILED;}
 if(state!=1||peer>=0||current){status="receive_out_of_order";close_all();state=3;return BC_FAILED;}
 if(!a||n!=1||a[0].kind!=BC_I64||a[0].number<1||a[0].number>4096||!r||r->kind!=BC_BYTES||!r->data||r->size||request_cap>r->capacity){status="invalid_request_bound";close_all();state=3;return BC_BAD_ARGUMENT;}
 size_t cap=(size_t)a[0].number<request_cap?(size_t)a[0].number:request_cap;
 ++receives;
 if(listener<0){int64_t t=now_ms();if(t<0){status="clock_error";goto fail;}deadline=t+timeout;
  listener=socket(AF_INET,SOCK_STREAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);if(listener<0){status="socket_error";goto fail;}++listeners_opened;
  struct sockaddr_in addr;memset(&addr,0,sizeof addr);addr.sin_family=AF_INET;addr.sin_port=htons((uint16_t)port);addr.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
  if(bind(listener,(const struct sockaddr*)&addr,sizeof addr)<0){status=errno==EADDRINUSE?"address_in_use":"bind_error";goto fail;}
  if(listen(listener,1)<0){status="listen_error";goto fail;}
 }
 for(;;){if(remaining()<0)goto fail;struct sockaddr_in remote;socklen_t len=sizeof remote;peer=accept4(listener,(struct sockaddr*)&remote,&len,SOCK_NONBLOCK|SOCK_CLOEXEC);if(peer<0&&errno==EINTR)continue;if(peer<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(listener,POLLIN)<0)goto fail;continue;}if(peer<0){status="accept_error";goto fail;}current=&events[peers_opened++];current->outcome="accepted";if(len!=sizeof remote||remote.sin_family!=AF_INET||remote.sin_addr.s_addr!=htonl(INADDR_LOOPBACK)){status="non_loopback_peer";goto fail;}break;}
 size_t used=0,want=0;int framed=0;for(;;){
  if(remaining()<0)goto fail;
  if(!framed){framed=frame_size(r->data,used,cap,&want);if(framed<0)goto fail;}
  if(framed&&used==want){
   unsigned char extra;ssize_t peek=recv(peer,&extra,1,MSG_PEEK|MSG_DONTWAIT);
   if(peek>0){status="trailing_or_pipelined_bytes";goto fail;}
   if(peek<0&&errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR){status="receive_error";goto fail;}
   r->size=used;state=2;current->framed=1;status="request_framed";current->outcome=status;return BC_OK;
  }
  size_t avail=framed?want-used:cap-used;if(!avail){status="request_limit";goto fail;}
  ssize_t rd=recv(peer,r->data+used,avail,0);if(rd<0&&errno==EINTR)continue;if(rd<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(peer,POLLIN)<0)goto fail;continue;}if(rd<0){status="receive_error";goto fail;}if(rd==0){status="short_request_eof";goto fail;}bytes_read+=(uint64_t)rd;current->read+=(uint64_t)rd;used+=(size_t)rd;
 }
 fail: close_all();state=3;r->size=0;return BC_FAILED;
}
static int reply_request(const BindCArg*a,size_t n,BindCResult*r){
 ++reply_attempts;
 if(state!=2||peer<0||!current){status="reply_out_of_order";close_all();state=3;return BC_FAILED;}
 if(!a||n!=1||a[0].kind!=BC_BYTES||!a[0].data||a[0].size<1||a[0].size>response_cap||!r||r->kind!=BC_I64){status="response_limit_or_bad_argument";close_all();state=3;return BC_BAD_ARGUMENT;}
 ++replies;int result=BC_FAILED;size_t used=0;
 while(used<a[0].size){if(remaining()<0)goto fail;ssize_t wr=send(peer,a[0].data+used,a[0].size-used,MSG_NOSIGNAL);if(wr<0&&errno==EINTR)continue;if(wr<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(peer,POLLOUT)<0)goto fail;continue;}if(wr<=0){status="reply_error";goto fail;}used+=(size_t)wr;bytes_written+=(uint64_t)wr;current->sent+=(uint64_t)wr;}
 if(shutdown(peer,SHUT_WR)!=0){status="shutdown_error";goto fail;}status="response_sent";current->replied=1;++completed;r->number=(int64_t)used;close_peer();if(completed==max_requests){close_listener();state=4;status="request_limit_complete";}else state=1;return BC_OK;
 fail: close_all();state=3;return result;
}
#define I64_T {BC_I64,NULL,0}
#define BYTE_T {BC_BYTES,NULL,4096}
static const BindCPort rp[]={{"max",I64_T}},wp[]={{"bytes",BYTE_T}};
static const BindCOperation ops[]={{"receive",1,rp,BYTE_T,0,receive_request},{"reply",1,wp,I64_T,0,reply_request}};
const BindCManifest bind_loopback_sequence_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.HttpTransport.LoopbackSequence","1",0,NULL,0,NULL,2,ops};
