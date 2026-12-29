/* Explicit nonrecursive POSIX directory metadata capability. No file contents,
 * no pathname in the graph, no symlink traversal, no snapshot guarantee. */
#define _GNU_SOURCE
#include "directory_transport.h"
#include <sys/stat.h>
#include <fcntl.h>
#include <dirent.h>
#include <unistd.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
static char configured[4096];
static unsigned limit, state;
static uint64_t calls, opened, closed, live, entries, bytes;
static const char *status="not_configured";
static int path_ok(const char *p){
 if(!p||p[0]!='/'||!p[1]||strlen(p)>=sizeof configured)return 0;
 for(const char *c=p+1;;){const char *q=strchr(c,'/');size_t n=q?(size_t)(q-c):strlen(c);
  if(!n||n>255||(n==1&&c[0]=='.')||(n==2&&c[0]=='.'&&c[1]=='.'))return 0;
  if(!q)return 1;
  c=q+1;
 }
}
int bind_directory_configure(const char *path,unsigned max_entries){
 if(state||!path_ok(path)||max_entries<1||max_entries>128)return BC_BAD_ARGUMENT;
 strcpy(configured,path);limit=max_entries;state=1;status="ready";return BC_OK;
}
void bind_directory_shutdown(void){state=2;}
uint64_t bind_directory_stats(unsigned i){switch(i){case 0:return calls;case 1:return opened;case 2:return closed;case 3:return live;case 4:return entries;case 5:return bytes;default:return 0;}}
const char* bind_directory_status(void){return status;}
static int record_fd(int fd){if(fd>=0){++opened;++live;}return fd;}
static void close_fd(int fd){if(fd>=0){(void)close(fd);++closed;--live;}}
static int open_dir(void){
 int fd=record_fd(open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW));if(fd<0)return -1;
 char path[4096];strcpy(path,configured+1);char *save=NULL;
 for(char *p=strtok_r(path,"/",&save);p;p=strtok_r(NULL,"/",&save)){
  int next=record_fd(openat(fd,p,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW));
  close_fd(fd);if(next<0)return -1;fd=next;
 }return fd;
}
struct Row{unsigned char name[256];size_t len;unsigned kind;uint64_t size;};
static int cmp(const void *a,const void*b){return strcmp((const char*)((const struct Row*)a)->name,(const char*)((const struct Row*)b)->name);}
static int directory_list(const BindCArg*a,size_t n,BindCResult*r){
 if(state!=1||calls){status="not_configured_or_single_scan_used";return BC_FAILED;}
 if(!a||n!=1||a[0].kind!=BC_BYTES||!a[0].data||a[0].size!=1||a[0].data[0]!=1||!r||r->kind!=BC_BYTES||!r->data||r->size||r->capacity<4096){status="bad_marker";return BC_BAD_ARGUMENT;}
 ++calls;int fd=open_dir();if(fd<0){status="directory_open_refused";return BC_FAILED;}
 DIR *dir=fdopendir(fd);if(!dir){close_fd(fd);status="directory_open_refused";return BC_FAILED;}
 struct Row rows[128];size_t used=0,total=1;int rc=BC_FAILED;
 for(;;){errno=0;struct dirent *d=readdir(dir);if(!d){if(errno){status="directory_read_error";goto done;}break;}
  if(!strcmp(d->d_name,".")||!strcmp(d->d_name,".."))continue;
  if(used>=limit){status="entry_limit";goto done;}
  size_t len=strlen(d->d_name);if(!len||len>255||total+10+len>4096){status="byte_limit";goto done;}
  struct stat st;
  if(fstatat(fd,d->d_name,&st,AT_SYMLINK_NOFOLLOW)<0){status="metadata_error";goto done;}
  struct Row *row=&rows[used++];memcpy(row->name,d->d_name,len+1);row->len=len;
  row->kind=S_ISREG(st.st_mode)?1:S_ISDIR(st.st_mode)?2:S_ISLNK(st.st_mode)?3:4;
  if(row->kind==1 && st.st_size<0){status="size_error";goto done;}
  row->size=row->kind==1?(uint64_t)st.st_size:0;
  total+=10+len;
 }
 qsort(rows,used,sizeof rows[0],cmp);
 for(size_t i=1;i<used;i++)if(!cmp(&rows[i-1],&rows[i])){status="duplicate_name";goto done;}
 size_t at=0;r->data[at++]=(unsigned char)used;
 for(size_t i=0;i<used;i++){struct Row *row=&rows[i];r->data[at++]=(unsigned char)row->len;r->data[at++]=(unsigned char)row->kind;
  for(unsigned k=0;k<8;k++)r->data[at++]=(unsigned char)(row->size>>(8*k));
  memcpy(r->data+at,row->name,row->len);at+=row->len;
 }
 entries=used;bytes=at;r->size=at;status="complete";rc=BC_OK;
 done: (void)closedir(dir);++closed;--live;if(rc!=BC_OK)r->size=0;return rc;
}
#define BYTES_T {BC_BYTES,NULL,4096}
static const BindCPort ports[]={{"marker",BYTES_T}};
static const BindCOperation ops[]={{"list",1,ports,BYTES_T,0,directory_list}};
const BindCManifest bind_directory_transport_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.FSTransport.Directory","1",0,NULL,0,NULL,1,ops};
