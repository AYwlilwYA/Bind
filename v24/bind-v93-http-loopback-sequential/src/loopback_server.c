/* Explicitly granted host-owned one-shot 127.0.0.1 listener. No HTTP parser
 * here: the ordinary Bind.HttpMessage library owns all protocol semantics.
 * Only unambiguous CRLF + bounded Content-Length framing is accepted; response ends at EOF.
 * No public address, DNS, dynamic graph endpoint or graph socket handle. */
#define _GNU_SOURCE
#include "loopback_server.h"
#include <sys/socket.h>
#include <netinet/in.h>
#include <poll.h>
#include <errno.h>
#include <unistd.h>
#include <time.h>
#include <string.h>
static unsigned port,timeout,request_cap,response_cap,state;
static int listener=-1,peer=-1;
static int64_t deadline;
static uint64_t receives,replies,listeners_opened,listeners_closed,peers_opened,peers_closed,bytes_read,bytes_written;
static const char*status="not_configured";
static void close_listener(void){if(listener>=0){close(listener);listener=-1;++listeners_closed;}}
static void close_peer(void){if(peer>=0){close(peer);peer=-1;++peers_closed;}}
static void close_all(void){close_listener();close_peer();}
static int64_t now_ms(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)!=0)return -1;return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static int remaining(void){int64_t t=now_ms();if(t<0){status="clock_error";return -1;}if(t>=deadline){status="timeout";return -1;}return (int)(deadline-t);}
static int wait_fd(int fd,short e){for(;;){int n=remaining();if(n<0)return -1;struct pollfd p={fd,e,0};int r=poll(&p,1,n);if(r<0&&errno==EINTR)continue;if(r<0||p.revents&POLLNVAL){status="poll_error";return -1;}if(r==0){status="timeout";return -1;}if(p.revents&(e|POLLERR|POLLHUP))return 0;}}
int bind_server_configure(unsigned p,unsigned t,unsigned req,unsigned res){if(state||p<1||p>65535||t<1||t>10000||req<1||req>4096||res<1||res>4096)return BC_BAD_ARGUMENT;port=p;timeout=t;request_cap=req;response_cap=res;state=1;status="ready";return BC_OK;}
void bind_server_shutdown(void){if(state==2)status="aborted_without_reply";else if(state==1)status="unused";close_all();state=3;}
const char* bind_server_status(void){return status;}
uint64_t bind_server_stats(unsigned i){switch(i){case 0:return receives;case 1:return replies;case 2:return listeners_opened;case 3:return listeners_closed;case 4:return peers_opened;case 5:return peers_closed;case 6:return bytes_read;case 7:return bytes_written;case 8:return (listener>=0)+(peer>=0);default:return 0;}}
/* Transport framing only, not an HTTP semantic parser. Return 0 until
 * complete header, 1 once exact byte boundary is known, -1 for ambiguity.
 * Pure Bind.HttpMessage independently parses the actual complete bytes. */
static int ascii_ieq(const unsigned char*p,size_t n,const char*q){if(strlen(q)!=n)return 0;for(size_t i=0;i<n;++i){unsigned c=p[i];if(c>='A'&&c<='Z')c+='a'-'A';if(c!=(unsigned char)q[i])return 0;}return 1;}
static int token(unsigned c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||strchr("!#$%&'*+-.^_`|~",(int)c)!=NULL;}
static int frame_size(const unsigned char*p,size_t n,size_t cap,size_t *want){
 size_t end=0;for(size_t i=0;i+3<n;++i)if(!memcmp(p+i,"\r\n\r\n",4)){end=i+4;break;}
 if(!end){if(n>=2048||n>=cap){status="header_or_request_limit";return -1;}return 0;}
 if(end>2048){status="header_limit";return -1;}
 size_t line=0,body=0;unsigned length_seen=0,lines=0;
 while(line<end-2){size_t e=line;while(e+1<end&&(p[e]!='\r'||p[e+1]!='\n'))++e;if(e+1>=end||e==line||e-line>512){status="ambiguous_header_framing";return -1;}
  for(size_t j=line;j<e;++j)if((p[j]<32&&p[j]!='\t')||p[j]>126){status="ambiguous_header_framing";return -1;}
  if(lines++){size_t colon=line;while(colon<e&&p[colon]!=':'){if(!p[colon]||!token(p[colon])){status="ambiguous_header_framing";return -1;}++colon;}
   if(colon==line||colon==e||lines>33){status="ambiguous_header_framing";return -1;}
   size_t first=colon+1,last=e;while(first<last&&(p[first]==' '||p[first]=='\t'))++first;while(last>first&&(p[last-1]==' '||p[last-1]=='\t'))--last;
   if(ascii_ieq(p+line,colon-line,"transfer-encoding")||ascii_ieq(p+line,colon-line,"expect")){status="unsupported_framing_header";return -1;}
   if(ascii_ieq(p+line,colon-line,"content-length")){
    if(length_seen++||first==last){status="ambiguous_content_length";return -1;}
    for(size_t j=first;j<last;++j){if(p[j]<'0'||p[j]>'9'){status="ambiguous_content_length";return -1;}if(body>2048/10){status="body_limit";return -1;}body=body*10+(p[j]-'0');if(body>2048){status="body_limit";return -1;}}
   }
  }
  line=e+2;
 }
 if(end>cap||body>cap-end){status="request_limit";return -1;}*want=end+body;
 if(n>*want){status="trailing_or_pipelined_bytes";return -1;}return 1;
}
static int receive_request(const BindCArg*a,size_t n,BindCResult*r){
 if(state!=1||receives){status="receive_out_of_order_or_reused";close_all();state=3;return BC_FAILED;}
 if(!a||n!=1||a[0].kind!=BC_I64||a[0].number<1||a[0].number>4096||!r||r->kind!=BC_BYTES||!r->data||r->size||request_cap>r->capacity){status="invalid_request_bound";close_all();state=3;return BC_BAD_ARGUMENT;}
 size_t cap=(size_t)a[0].number<request_cap?(size_t)a[0].number:request_cap;
 ++receives;int64_t t=now_ms();if(t<0){status="clock_error";goto fail;}deadline=t+timeout;
 listener=socket(AF_INET,SOCK_STREAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);if(listener<0){status="socket_error";goto fail;}++listeners_opened;
 struct sockaddr_in addr;memset(&addr,0,sizeof addr);addr.sin_family=AF_INET;addr.sin_port=htons((uint16_t)port);addr.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
 if(bind(listener,(const struct sockaddr*)&addr,sizeof addr)<0){status=errno==EADDRINUSE?"address_in_use":"bind_error";goto fail;}
 if(listen(listener,1)<0){status="listen_error";goto fail;}
 for(;;){if(remaining()<0)goto fail;struct sockaddr_in remote;socklen_t len=sizeof remote;peer=accept4(listener,(struct sockaddr*)&remote,&len,SOCK_NONBLOCK|SOCK_CLOEXEC);if(peer<0&&errno==EINTR)continue;if(peer<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(listener,POLLIN)<0)goto fail;continue;}if(peer<0){status="accept_error";goto fail;}++peers_opened;close_listener();if(len!=sizeof remote||remote.sin_family!=AF_INET||remote.sin_addr.s_addr!=htonl(INADDR_LOOPBACK)){status="non_loopback_peer";goto fail;}break;}
 size_t used=0,want=0;int framed=0;for(;;){
  if(remaining()<0)goto fail;
  if(!framed){framed=frame_size(r->data,used,cap,&want);if(framed<0)goto fail;}
  if(framed&&used==want){
   unsigned char extra;ssize_t peek=recv(peer,&extra,1,MSG_PEEK|MSG_DONTWAIT);
   if(peek>0){status="trailing_or_pipelined_bytes";goto fail;}
   if(peek<0&&errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR){status="receive_error";goto fail;}
   r->size=used;state=2;status="request_framed";return BC_OK;
  }
  size_t avail=framed?want-used:cap-used;if(!avail){status="request_limit";goto fail;}
  ssize_t rd=recv(peer,r->data+used,avail,0);if(rd<0&&errno==EINTR)continue;if(rd<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(peer,POLLIN)<0)goto fail;continue;}if(rd<0){status="receive_error";goto fail;}if(rd==0){status="short_request_eof";goto fail;}bytes_read+=(uint64_t)rd;used+=(size_t)rd;
 }
 fail: close_all();state=3;r->size=0;return BC_FAILED;
}
static int reply_request(const BindCArg*a,size_t n,BindCResult*r){
 if(state!=2||replies||peer<0){status="reply_out_of_order_or_reused";close_all();state=3;return BC_FAILED;}
 if(!a||n!=1||a[0].kind!=BC_BYTES||!a[0].data||a[0].size<1||a[0].size>response_cap||!r||r->kind!=BC_I64){status="response_limit_or_bad_argument";close_all();state=3;return BC_BAD_ARGUMENT;}
 ++replies;int result=BC_FAILED;size_t used=0;
 while(used<a[0].size){if(remaining()<0)goto done;ssize_t wr=send(peer,a[0].data+used,a[0].size-used,MSG_NOSIGNAL);if(wr<0&&errno==EINTR)continue;if(wr<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){if(wait_fd(peer,POLLOUT)<0)goto done;continue;}if(wr<=0){status="reply_error";goto done;}used+=(size_t)wr;bytes_written+=(uint64_t)wr;}
 if(shutdown(peer,SHUT_WR)!=0){status="shutdown_error";goto done;}status="response_sent";r->number=(int64_t)used;result=BC_OK;
 done: close_all();state=3;return result;
}
#define I64_T {BC_I64,NULL,0}
#define BYTE_T {BC_BYTES,NULL,4096}
static const BindCPort rp[]={{"max",I64_T}},wp[]={{"bytes",BYTE_T}};
static const BindCOperation ops[]={{"receive",1,rp,BYTE_T,0,receive_request},{"reply",1,wp,I64_T,0,reply_request}};
const BindCManifest bind_loopback_server_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.HttpTransport.LoopbackServer","1",0,NULL,0,NULL,2,ops};
