"""Read-only structural text from an exact accepted ordinary direct PortID graph.

This is presentation, never source, parser, evaluator, edit authority or fallback.
Workspace.read already validated the exact original Project/Pin/Gate.
"""
import hashlib,json
from pathlib import Path
from text_projection import TextRefusal,need
from standard_direct_large import defs_raw,ENC,INV,SCHEMA
BIN={'add':'+','sub':'-','mul':'*','eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>=','and':'and','or':'or'}
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def quote(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def name(x):
    # A display label cannot smuggle a newline or pseudo-code annotation.
    if isinstance(x,str)and x.isidentifier()and all(ch not in x for ch in '\n\r\t'):return x
    return quote(x)
def exact(x,required,optional=()):
    need(isinstance(x,dict)and set(required)<=set(x)<=set(required)|set(optional),'E_UNSUPPORTED','unmapped direct structural object fields')
def at(x,path):
    for k in path:
        if isinstance(x,dict):need(type(k)is str and k in x,'E_REFERENCE','exact stable node path missing');x=x[k]
        elif isinstance(x,list):need(type(k)is int and 0<=k<len(x),'E_REFERENCE','exact stable node index missing');x=x[k]
        else:raise TextRefusal('E_REFERENCE','exact stable node path is not structural')
    return x
class Presentation:
    def __init__(self,snapshot,program):
        self.s=snapshot;self.src=snapshot['source'];self.program=program
        need(self.src.get('schema')==SCHEMA and self.src.get('port_encoding')==ENC and self.src.get('invoke_encoding') in (INV,'direct-declared-callable-v1'),'E_SCOPE','exact accepted ordinary direct static PortID source required')
        need(self.src.get('types')=={} and self.src.get('role_scope')==[],'E_SCOPE','ordinary structural view does not project nominal-role definitions; unsupported callable operations are refused per definition')
        need(sha(self.src)==program['source_sha256'],'E_PIN','exact accepted source authority differs')
        self.defs=defs_raw(self.src);self.entry=self.src['entry']['package']+'@'+self.src['entry']['version']+'::'+self.src['entry']['def']
        report=snapshot['relation_report'];registry=report['identity_registry'];self.live=registry['live']
        need(isinstance(self.live,dict)and len(self.live)<=262144,'E_RESOURCE','bounded accepted stable identity registry required')
        self.lookup={};self.ports={}
        for f,d in self.defs.items():
            need(isinstance(d.get('ports'),dict)and isinstance(d.get('port_display_order'),list)and set(d['ports'])==set(d['port_display_order'])and len(d['ports'])==len(d['port_display_order']),'E_PORT','exact port declaration/display order')
            for pid,p in d['ports'].items():
                need(pid not in self.ports and pid.startswith('port:')and isinstance(p.get('name'),str)and isinstance(p.get('abi_name'),str)and 'type'in p,'E_PORT','exact stable port registry')
                self.ports[pid]=(f,p)
        proof=report.get('library_lock_provenance',{});self.locked={p['id']+'@'+p['version']for p in proof.get('locked_dependencies',[])}
        self.f=None;self.types={};self.type_order=[];self.calls=[];self.anchors={}
    def select(self,f):
        need(f in self.defs,'E_REFERENCE','unknown exact stable DefID')
        self.f=f;self.lookup={}
        for nid,row in self.live.items():
            if row.get('definition_id')!=f or row.get('kind')not in ('stmt','expr','block'):continue
            p=row.get('path');need(isinstance(p,list)and len(p)<=192 and all(type(x)in (str,int)and (type(x)is str or x>=0)for x in p),'E_PIN','invalid accepted stable semantic path')
            k=tuple(p);need(k not in self.lookup,'E_PIN','ambiguous accepted stable node path')
            self.lookup[k]=(nid,row['kind'])
        return self.defs[f]
    def identity(self,path,kind):
        x=self.lookup.get(tuple(path));need(x is not None and x[1]==kind,'E_PIN','missing exact stable '+kind+' identity at '+quote(list(path)))
        return x[0]
    def anchor(self,path,kind,obj):
        nid=self.identity(path,kind)
        self.anchors[nid]={'node_id':nid,'kind':kind,'relative_path':list(path),'node_sha256':sha(obj)}
        return nid
    def typ(self,t):
        if isinstance(t,str):return name(t)
        need(isinstance(t,dict),'E_UNSUPPORTED','unknown type descriptor')
        if set(t)=={'list'}:return 'List<'+self.typ(t['list'])+'>'
        if set(t)=={'map'}:return 'Map<text, '+self.typ(t['map'])+'>'
        # Alias exact whole complex descriptors, not inferred nominal types.
        d=sha(t)
        if d not in self.types:
            a='T'+str(len(self.type_order)+1);self.types[d]=(a,t);self.type_order.append(d)
        return self.types[d][0]
    def type_lines(self):
        lines=[];i=0
        while i<len(self.type_order):
            d=self.type_order[i];a,t=self.types[d]
            if set(t)=={'record'}and isinstance(t['record'],dict):
                z='{'+', '.join(name(k)+': '+self.typ(x)for k,x in sorted(t['record'].items()))+'}'
            elif set(t)=={'sum'}and isinstance(t['sum'],dict):
                s=t['sum']
                z='Result<'+self.typ(s['Ok'])+', '+self.typ(s['Error'])+'>' if set(s)=={'Ok','Error'} else 'Sum<'+', '.join(name(k)+'('+self.typ(x)+')'for k,x in sorted(s.items()))+'>'
            else:
                # Do not guess native semantics of other checked types.
                z='exact type descriptor '+quote(t)
            lines.append('type '+a+' = '+z);i+=1
        return lines
    def port(self,pid,owner):
        need(pid in self.ports and self.ports[pid][0]==owner,'E_PORT','stable PortID belongs to another definition')
        return name(self.ports[pid][1]['name'])+'‹'+pid+'›'
    def ref(self,x):
        if isinstance(x,str)and x.startswith('port:'):return self.port(x,self.f)
        return name(x)
    def expr(self,x,path):
        need(isinstance(x,dict),'E_UNSUPPORTED','direct expression object required')
        nid=self.anchor(path,'expr',x);op=x.get('op')
        if op=='const':exact(x,('op','value'));return quote(x['value'])
        if op=='ref':exact(x,('op','id'));return self.ref(x['id'])
        if op=='list':exact(x,('op','items'));return '['+', '.join(self.expr(z,[*path,'items',i])for i,z in enumerate(x['items']))+']'
        if op=='record':
            exact(x,('op','fields'),('type',));z='{'+', '.join(name(k)+': '+self.expr(t,[*path,'fields',k])for k,t in sorted(x['fields'].items()))+'}'
            return self.typ(x['type'])+' '+z if 'type'in x else z
        if op=='call':
            exact(x,('op','target','args'));f=x['target'];need(f in self.defs,'E_REFERENCE','exact stable call target missing')
            edges=[];audit=[];seen=set()
            for i,e in enumerate(x['args']):
                exact(e,('port_id','value'));pid=e['port_id'];need(pid not in seen,'E_PORT','duplicate direct call port');seen.add(pid);label=self.port(pid,f);p=self.ports[pid][1]
                value_path=[*path,'args',i,'value'];rendered=self.expr(e['value'],value_path)
                edges.append(label+' = '+rendered)
                audit.append({'position':i,'port_id':pid,'display_name':p['name'],'abi_name':p['abi_name'],'value_node_id':self.identity(value_path,'expr')})
            need(seen==set(self.defs[f]['ports']),'E_PORT','direct call edge set differs from exact declared ports')
            self.calls.append({'node_id':nid,'target_definition_id':f,'evaluation_edges':audit})
            return name(f)+'('+', '.join(edges)+')'
        if op=='prim':
            exact(x,('op','name','args'));args=[self.expr(z,[*path,'args',i])for i,z in enumerate(x['args'])];n=x['name']
            if n in BIN and len(args)==2:return '('+args[0]+' '+BIN[n]+' '+args[1]+')'
            if n=='not'and len(args)==1:return '(not '+args[0]+')'
            return name(n)+'('+', '.join(args)+')'
        if op=='variant':
            exact(x,('op','type','case','value'));return self.typ(x['type'])+'.'+name(x['case'])+'('+self.expr(x['value'],[*path,'value'])+')'
        if op=='const_int':exact(x,('op','type','bits_hex'));return self.typ(x['type'])+' bits '+quote(x['bits_hex'])
        if op=='cast_int':
            exact(x,('op','to','mode','value'));return 'cast_int('+self.typ(x['to'])+', '+name(x['mode'])+', '+self.expr(x['value'],[*path,'value'])+')'
        if op in ('int_binary','bit_binary','bit_unary','int_compare','shift'):
            opt=('overflow',)if op=='int_binary'else('count_policy',)if op=='shift'else()
            exact(x,('op','operator','args',*opt));return name(op)+'('+', '.join([name(x['operator']),*(quote(x[k])for k in opt),*(self.expr(z,[*path,'args',i])for i,z in enumerate(x['args']))])+')'
        raise TextRefusal('E_UNSUPPORTED','unmapped direct structural expression '+str(op))
    def block(self,body,path,depth=1):
        need(isinstance(body,list),'E_UNSUPPORTED','direct structural block required')
        bid=self.anchor(path,'block',body)
        z=[];pad='  '*depth
        if not body:return [pad+'(empty)  # '+bid]
        z.append(pad+'# '+bid)
        for i,x in enumerate(body):z+=self.stmt(x,[*path,i],depth)
        return z
    def stmt(self,x,path,depth):
        need(isinstance(x,dict),'E_UNSUPPORTED','direct statement object required')
        nid=self.anchor(path,'stmt',x);op=x.get('op');pad='  '*depth;tag='  # '+nid
        if op=='bind':
            exact(x,('op','target','value'));return [pad+('unbind '+self.ref(x['target'])if x['value']is None else self.ref(x['target'])+' = '+self.expr(x['value'],[*path,'value']))+tag]
        if op=='end':
            exact(x,('op','value'),('reason','target'));need(x.get('target','current')=='current','E_UNSUPPORTED','nonlocal end not projected')
            head='return ' if x.get('reason','value')=='value' else 'exit '+name(x['reason'])+' '
            return [pad+head+self.expr(x['value'],[*path,'value'])+tag]
        if op=='activate':
            exact(x,('op','mode','cond','body'),('else',));need(x['mode']in ('once','keep'),'E_UNSUPPORTED','unknown activation mode')
            z=[pad+('if ' if x['mode']=='once'else 'while ')+self.expr(x['cond'],[*path,'cond'])+':'+tag]
            z+=self.block(x['body'],[*path,'body'],depth+1)
            if 'else'in x:z+=[pad+'else:']+self.block(x['else'],[*path,'else'],depth+1)
            return z
        if op in ('break','continue'):exact(x,('op',));return [pad+op+tag]
        if op=='match':
            exact(x,('op','value','cases'));z=[pad+'match '+self.expr(x['value'],[*path,'value'])+':'+tag]
            for k,case in sorted(x['cases'].items()):
                exact(case,('body',),('bind',));binder=name(case['bind'])if case.get('bind')is not None else '_'
                z.append(pad+'  case '+name(k)+'('+binder+'):')
                z+=self.block(case['body'],[*path,'cases',k,'body'],depth+2)
            return z
        raise TextRefusal('E_UNSUPPORTED','unmapped direct structural statement '+str(op))
    def header(self,f):
        d=self.defs[f];params=[]
        for pid in d['port_display_order']:
            p=d['ports'][pid];label=self.port(pid,f)+': '+self.typ(p['type'])
            if p['abi_name']!=p['name']:label+=' [ABI='+name(p['abi_name'])+']'
            params.append(label)
        if isinstance(d.get('exits'),dict):ret='Exits<'+', '.join(name(k)+': '+self.typ(v)for k,v in sorted(d['exits'].items()))+'>'
        else:need('returns'in d,'E_UNSUPPORTED','missing return type');ret=self.typ(d['returns'])
        tp='<'+', '.join(name(x)for x in d['type_params'])+'>' if d.get('type_params')else ''
        return 'def '+name(f)+tp+'('+', '.join(params)+') -> '+ret
    def selected(self,f,route=None,node_id=None,expected=None):
        d=self.select(f)
        if route is not None or node_id is not None:
            if node_id is not None:
                row=self.live.get(node_id);need(row is not None and row.get('definition_id')==f and row.get('kind')in ('stmt','expr','block'),'E_NOT_FOUND','no current exact stable semantic NodeID for selected definition');route=row['path'];kind=row['kind']
            else:
                found=self.lookup.get(tuple(route));need(found is not None,'E_NOT_FOUND','no exact current stable semantic path');node_id,kind=found
            obj=at(d,route);fingerprint=sha(obj);need(expected is None or expected==fingerprint,'E_STALE','exact stable node fingerprint differs')
            loc={'node_id':node_id,'definition_id':f,'relative_path':route,'kind':kind,'node_sha256':fingerprint,'scope':'original accepted stable NodeID at exact ProgramPin'}
            text=['# definition '+name(f),'# selected original '+node_id]
            if kind=='expr':text+=[self.expr(obj,route)]
            elif kind=='stmt':text+=self.stmt(obj,route,1)
            else:text+=self.block(obj,route,1)
            return text,loc,len(canon(obj))
        need(expected is None,'E_INPUT','node fingerprint requires exact node selection')
        text=[self.header(f)+':']+self.block(d['body'],['body'],1)
        return text,None,len(canon(d))
    def overview(self):
        selected=[f for f in sorted(self.defs)if f.split('::',1)[0]not in self.locked]
        lines=['# Application definition directory; select a DefID for body.','entry: '+name(self.entry),'']
        lines += [self.header(f) for f in selected]
        lines+=['',str(len(self.defs)-len(selected))+' locked dependency definitions not expanded in this application overview.']
        return lines,selected
def execute(args,snapshot,program,publish_files):
    x=Presentation(snapshot,program)
    cap=args.max_bytes if args.max_bytes is not None else 65536
    need(type(cap)is int and 1024<=cap<=1024*1024,'E_QUERY','bounded text view 1024..1048576 bytes')
    need(not(args.node_id and args.node_path is not None),'E_INPUT','select one stable NodeID or one exact path')
    route=None
    if args.node_path is not None:
        try:route=json.loads(args.node_path)
        except ValueError:raise TextRefusal('E_QUERY','invalid semantic path JSON')
        need(isinstance(route,list)and len(route)<=192 and all(type(a)in (str,int)and (type(a)is str or a>=0)for a in route),'E_QUERY','invalid exact semantic path')
    definition=args.definition
    if args.node_id is not None and definition is None:
        row=x.live.get(args.node_id);need(row is not None,'E_NOT_FOUND','unknown current stable NodeID');definition=row['definition_id']
    if definition is None:
        need(route is None and args.expected_node_sha is None,'E_INPUT','node view requires exact definition or stable NodeID')
        lines,shown=x.overview();loc=None;selected_bytes=len(canon(x.src))
    else:
        lines,loc,selected_bytes=x.selected(definition,route,args.node_id,args.expected_node_sha);shown=[definition]
    type_lines=x.type_lines()
    text='\n'.join(['# Bind 0.1 structural projection — READ ONLY, NOT executable text.','# Original ProgramPin revision '+str(program['revision'])+' / source '+program['source_sha256'],'# Signature display order is not evaluation/ABI order; calls show exact stored edge order and stable ports.','',*lines,'',*(['# Derived exact type aliases (not declarations):',*type_lines]if type_lines else[])])+'\n'
    b=text.encode('utf8');need(len(b)<=cap,'E_BUDGET','selected structural text exceeds byte budget; choose a stable NodeID or larger explicit cap')
    out={'ok':True,'program':program,'definition_id':definition,'node':loc,'format':'bind-standard-direct-structural-read-v1','view_sha256':hashlib.sha256(b).hexdigest(),'statistics':{'definition_count':len(x.defs),'shown_definition_count':len(shown),'locked_definition_count':sum(f.split('::',1)[0]in x.locked for f in x.defs),'whole_source_canonical_bytes':len(canon(x.src)),'selected_canonical_bytes':selected_bytes,'view_bytes':len(b),'view_lines':len(text.splitlines()),'type_alias_count':len(x.type_order),'viewed_semantic_nodes':len(x.anchors),'viewed_static_calls':len(x.calls)},'authority_scope':'original_accepted_standard_program_projection_read_only_not_second_source'}
    if args.show_map:
        out['type_aliases']=[{'alias':x.types[d][0],'canonical_type_sha256':d}for d in x.type_order]
        out['node_anchors']=[x.anchors[n]for n in sorted(x.anchors)]
        out['call_edges']=x.calls
        out['shown_definition_ids']=shown
        out['port_declarations']=[{'definition_id':f,'display_index':i,'port_id':pid,'display_name':x.defs[f]['ports'][pid]['name'],'abi_name':x.defs[f]['ports'][pid]['abi_name'],'canonical_type_sha256':sha(x.defs[f]['ports'][pid]['type'])}for f in shown for i,pid in enumerate(x.defs[f]['port_display_order'])]
    if args.output:out['output']=str(args.output.absolute())
    else:out['text']=text
    need(len(canon(out))+1<=cap,'E_BUDGET','structural text response exceeds byte budget; omit map, select a stable NodeID, or increase cap')
    if args.output:
        p=args.output.absolute();publish_files([(p,b)]);need(hashlib.sha256(p.read_bytes()).hexdigest()==out['view_sha256'],'E_OUTPUT','published read-only projection differs')
    return out,0
