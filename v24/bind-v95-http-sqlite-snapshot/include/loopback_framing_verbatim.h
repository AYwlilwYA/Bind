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
