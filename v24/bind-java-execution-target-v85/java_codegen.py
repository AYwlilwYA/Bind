"""Ordinary scalar canonical Bind -> structured Java source, no embedded VM.

Static calls bind actual PortID and evaluate each edge in original order.
This backend deliberately admits only checked i64/Bool, local scalar state,
ordinary static calls and structured finite computations.
"""
import hashlib,re
class Refusal(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(ok,message,code='E_TARGET_UNSUPPORTED'):
 if not ok:raise Refusal(code,message)
def fields(x,required,optional=()):
 need(isinstance(x,dict)and set(required)<=set(x)<=set(required)|set(optional),'unsupported operation fields: '+str(x)[:160])
def sha_name(prefix,x):return prefix+hashlib.sha256(x.encode()).hexdigest()[:24]
def scalar(t):
 if t=='i64' or t=={'kind':'int','signed':True,'bits':64}:return 'i64'
 if t=='bool' or t=={'kind':'bool'}:return 'bool'
 raise Refusal('E_TARGET_UNSUPPORTED','Java target currently admits exact checked i64 or Bool only')
J={'i64':'long','bool':'boolean'}
D={'i64':'J','bool':'Z'}
KEYWORDS=set('abstract assert boolean break byte case catch char class const continue default do double else enum extends final finally float for goto if implements import instanceof int interface long native new package private protected public return short static strictfp super switch synchronized this throw throws transient try void volatile while true false null _'.split())
def ident(s):return isinstance(s,str)and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',s) and s not in KEYWORDS and not s.startswith('bindInternal')
def port_order(x):
 need(isinstance(x,str)and re.fullmatch(r'port:[1-9][0-9]*',x),'exact stable PortID')
 return int(x[5:])
class Generator:
 def __init__(self,defs,exports,package,cls):
  need(isinstance(package,str)and 1<=len(package)<=120 and all(ident(x)for x in package.split('.'))and package.split('.')[0]not in ('java','javax','sun','jdk'),'explicit valid nonplatform Java package')
  need(ident(cls)and cls!='BindTrap','explicit valid Java class name')
  need(1<=len(defs)<=128,'bounded ordinary target definition count')
  self.defs=defs;self.exports=exports;self.package=package;self.cls=cls;self.sigs={};self.symbols={};self.edges={};self.map={}
  need(exports and len(exports)<=32 and len(set(exports.values()))==len(exports)and all(ident(k) and k not in ('getClass','wait','notify','notifyAll','toString','hashCode','equals','clone','finalize')and v in defs for k,v in exports.items()),'explicit distinct safe public Java aliases and exact exported DefIDs')
  for f,d in sorted(defs.items()):
   fields(d,('ports','port_display_order','returns','body'),('type_params','exits'))
   need(d.get('type_params',[])==[] and d.get('exits',['value'])==['value'],'generic or multi-exit function not admitted')
   ports=d['ports'];need(isinstance(ports,dict)and len(ports)<=32 and isinstance(d['port_display_order'],list)and set(d['port_display_order'])==set(ports),'bounded exact canonical ports')
   ps={}
   for pid,z in sorted(ports.items(),key=lambda v:port_order(v[0])):
    fields(z,('name','abi_name','type'));ps[pid]=scalar(z['type'])
   need(len(set(ps))==len(ps),'exact unique ports')
   self.sigs[f]=(ps,scalar(d['returns']));self.symbols[f]=sha_name('bindInternalFn',f);self.edges[f]=set()
  need(len(set(self.symbols.values()))==len(self.symbols),'stable function symbol collision')
 def fresh(self,t,out,code,path):
  v='t'+str(self.seq);self.seq+=1
  out.append(J[t]+' '+v+' = '+code+';');self.temps.append({'path':path,'symbol':v,'type':t});return v,t
 def local(self,k):
  need(isinstance(k,str)and k and len(k)<=256,'bounded local identifier')
  return sha_name('v',k)
 def const(self,v):
  if type(v)is bool:return ('true'if v else 'false'),'bool'
  need(type(v)is int and -(1<<63)<=v<(1<<63),'exact i64/Bool literal')
  return ('java.lang.Long.MIN_VALUE'if v==-(1<<63)else str(v)+'L'),'i64'
 def expr(self,x,out,path):
  need(isinstance(x,dict),'ordinary expression object');op=x.get('op')
  if op=='const':
   fields(x,('op','value'));v,t=self.const(x['value']);return self.fresh(t,out,v,path)
  if op=='ref':
   fields(x,('op','id'));k=x['id'];need(k in self.locals,'unknown local/PortID','E_REF');return self.fresh(self.locals[k],out,self.local(k),path)
  if op=='call':
   fields(x,('op','target','args'));f=x['target'];need(f in self.sigs,'unknown static DefID','E_REF');ps,t=self.sigs[f];args={};order=[];self.edges[self.current].add(f)
   need(isinstance(x['args'],list),'exact ordered call edges')
   for i,e in enumerate(x['args']):
    fields(e,('port_id','value'));pid=e['port_id'];need(pid in ps and pid not in args,'unknown/duplicate static target PortID','E_BIND')
    a,k=self.expr(e['value'],out,path+['args',i,'value']);need(k==ps[pid],'exact target port type','E_TYPE');args[pid]=a;order.append(pid)
   need(set(args)==set(ps),'missing static argument','E_BIND')
   self.calls.append({'path':path,'target':f,'original_evaluation_order':order,'java_parameter_order':list(ps)})
   return self.fresh(t,out,self.symbols[f]+'('+', '.join(args[k]for k in ps)+')',path)
  if op=='prim':
   fields(x,('op','name','args'));n=x['name'];a=x['args'];need(isinstance(a,list),'ordinary primitive args')
   if n in ('and','or'):
    need(len(a)==2,'binary bool');v,t=self.expr(a[0],out,path+['args',0]);need(t=='bool','bool operand','E_TYPE')
    dst,_=self.fresh('bool',out,v,path);later=[];b,t=self.expr(a[1],later,path+['args',1]);need(t=='bool','bool operand','E_TYPE')
    out.append('if ('+('!'if n=='or'else '')+dst+') {');out.extend('    '+z for z in later);out+=['    '+dst+' = '+b+';','}'];return dst,'bool'
   args=[self.expr(y,out,path+['args',i])for i,y in enumerate(a)];vs=[v for v,_ in args];ts=[t for _,t in args]
   n={'int_add':'add','int_sub':'sub','int_mul':'mul','int_div':'div','int_mod':'mod','less':'lt'}.get(n,n)
   if n in ('add','sub','mul','div','mod'):
    need(ts==['i64','i64'],'checked i64 arithmetic','E_TYPE')
    return self.fresh('i64',out,'bindInternal'+n+'('+', '.join(vs)+')',path)
   if n in ('eq','ne','lt','le','gt','ge'):
    need(len(ts)==2 and ts[0]==ts[1] and (ts[0]=='i64'or n in ('eq','ne')),'exact scalar comparison','E_TYPE')
    sym={'eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='}[n]
    return self.fresh('bool',out,vs[0]+' '+sym+' '+vs[1],path)
   if n=='not':
    need(ts==['bool'],'bool not','E_TYPE');return self.fresh('bool',out,'!'+vs[0],path)
   if n=='select':
    # Existing ordinary primitive select evaluates ALL operands. Explicit
    # temporaries preserve even an unselected arm's exception.
    need(len(ts)==3 and ts[0]=='bool'and ts[1]==ts[2],'typed eager select','E_TYPE')
    return self.fresh(ts[1],out,vs[0]+' ? '+vs[1]+' : '+vs[2],path)
   raise Refusal('E_TARGET_UNSUPPORTED','unsupported ordinary Java primitive '+str(n))
  raise Refusal('E_TARGET_UNSUPPORTED','unsupported Java target expression '+str(op))
 def block(self,rows,out,path):
  need(isinstance(rows,list),'ordinary ordered body');ended=False
  for i,s in enumerate(rows):
   need(not ended,'unreachable trailing source statements require separate proof');need(isinstance(s,dict),'ordinary statement')
   p=path+[i];op=s.get('op')
   if op=='bind':
    fields(s,('op','target','value'));v,t=self.expr(s['value'],out,p+['value']);k=s['target'];need(k not in self.locals or self.locals[k]==t,'local type changes','E_TYPE')
    self.locals[k]=t;out.append(self.local(k)+' = '+v+';')
   elif op=='end':
    fields(s,('op','value'),('reason','target'));need(s.get('reason','value')=='value' and s.get('target','current')=='current','ordinary value return only')
    v,t=self.expr(s['value'],out,p+['value']);need(t==self.sigs[self.current][1],'wrong return type','E_TYPE')
    out.append('return '+v+';');ended=True
   elif op=='activate':
    fields(s,('op','mode','cond','body'),('else',));mode=s['mode'];need(mode in ('once','keep'),'structured once/keep only')
    if mode=='once':
     v,t=self.expr(s['cond'],out,p+['cond']);need(t=='bool','branch condition','E_TYPE')
     yes=[];a=self.block(s['body'],yes,p+['body']);out.append('if ('+v+') {');out.extend('    '+z for z in yes);out.append('}')
     no=[];b=self.block(s.get('else',[]),no,p+['else'])
     if no:out.append('else {');out.extend('    '+z for z in no);out.append('}')
     ended=a and b
    else:
     inner=[];v,t=self.expr(s['cond'],inner,p+['cond']);need(t=='bool','loop condition','E_TYPE');inner.append('if (!'+v+') break;')
     self.block(s['body'],inner,p+['body']);out.append('while (true) {');out.extend('    '+z for z in inner);out.append('}')
     ended=self.block(s.get('else',[]),out,p+['else'])
   else:raise Refusal('E_TARGET_UNSUPPORTED','unsupported Java target statement '+str(op))
  return ended
 def generate(self):
  cls=self.cls
  lines=['package '+self.package+';','', '/* Derived from exact checked Bind authority. Edit Bind, not this output. */','public final class '+cls+' {',
         '    private '+cls+'() {}',
         '    public static final class BindTrap extends java.lang.RuntimeException {',
         '        private static final long serialVersionUID = 1L;',
         '        public final java.lang.String code;',
         '        BindTrap(java.lang.String code) { super(code); this.code = code; }',
         '    }',
         '    private static long bindInternaladd(long a, long b) { try { return java.lang.Math.addExact(a,b); } catch (java.lang.ArithmeticException e) { throw new BindTrap("E_OVERFLOW"); } }',
         '    private static long bindInternalsub(long a, long b) { try { return java.lang.Math.subtractExact(a,b); } catch (java.lang.ArithmeticException e) { throw new BindTrap("E_OVERFLOW"); } }',
         '    private static long bindInternalmul(long a, long b) { try { return java.lang.Math.multiplyExact(a,b); } catch (java.lang.ArithmeticException e) { throw new BindTrap("E_OVERFLOW"); } }',
         '    private static long bindInternaldiv(long a, long b) { if (b == 0L) throw new BindTrap("E_DIV_ZERO"); if (a == java.lang.Long.MIN_VALUE && b == -1L) throw new BindTrap("E_OVERFLOW"); return a / b; }',
         '    private static long bindInternalmod(long a, long b) { if (b == 0L) throw new BindTrap("E_DIV_ZERO"); return a % b; }','']
  for f,d in sorted(self.defs.items()):
   self.current=f;ps,t=self.sigs[f];self.locals=dict(ps);self.seq=0;self.temps=[];self.calls=[];body=[]
   need(self.block(d['body'],body,['body']),'every ordinary function path must explicitly return or diverge')
   locnames={k:self.local(k)for k in self.locals};need(len(set(locnames.values()))==len(locnames),'stable local symbol collision')
   lines.append('    private static '+J[t]+' '+self.symbols[f]+'('+', '.join(J[k]+' '+locnames[p]for p,k in ps.items())+') {')
   lines.extend('        '+J[k]+' '+locnames[p]+';'for p,k in sorted(self.locals.items())if p not in ps)
   lines.extend('        '+v for v in body);lines+=['    }','']
   self.map[f]={'internal_symbol':self.symbols[f],'ports':[{'port_id':p,'abi_name':d['ports'][p]['abi_name'],'type':k,'java_symbol':locnames[p]}for p,k in ps.items()],'returns':t,'calls':self.calls,'temporaries':self.temps}
  # Refuse recursion until its source-level host stack/resource boundary has
  # independently audited correspondence, rather than promising VM budgets.
  done=set();busy=set()
  def visit(f):
   need(f not in busy,'recursive Java target outside admitted scope')
   if f in done:return
   busy.add(f)
   for g in self.edges[f]:visit(g)
   busy.remove(f);done.add(f)
  for f in self.exports.values():visit(f)
  need(done==set(self.defs),'target cannot silently omit unchecked/unreachable source definitions')
  abi={}
  for alias,f in sorted(self.exports.items()):
   ps,t=self.sigs[f];params=[('p'+str(i),pid,k)for i,(pid,k)in enumerate(ps.items())]
   lines.append('    public static '+J[t]+' '+alias+'('+', '.join(J[k]+' '+p for p,_,k in params)+') {')
   lines.append('        return '+self.symbols[f]+'('+', '.join(p for p,_,_ in params)+');');lines+=['    }','']
   abi[alias]={'definition_id':f,'descriptor':'('+''.join(D[k]for _,_,k in params)+')'+D[t],'ports':[{'java_parameter':p,'port_id':pid,'abi_name':self.defs[f]['ports'][pid]['abi_name'],'type':k}for p,pid,k in params],'returns':t}
  lines+=['}',''];return '\n'.join(lines),{'schema':'bind-java-execution-map-v1','java_class':self.package+'.'+cls,'exports':abi,'functions':self.map,'stable_abi_order':'ascending original numeric PortID, never mutable display order','no_embedded_vm':True}
