#!/usr/bin/env python3
"""Bounded checked-IR control-path inversion, including real short-circuit branches."""
import argparse,copy,hashlib,json,os,stat
from pathlib import Path
L=-(1<<63);U=(1<<63)-1
class Unknown(ValueError):pass
class Infeasible(ValueError):pass
def need(x,m):
    if not x:raise Unknown(m)
def possible(x,m):
    if not x:raise Infeasible(m)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,h):
    p=Path(p);need(p.is_absolute()and p.resolve()==p,'canonical exact input')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
        need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=4*1024*1024,'bounded regular single-link input')
        with os.fdopen(os.dup(fd),'rb')as x:b=x.read(a.st_size+1)
        need(len(b)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p and sha(b)==h,'exact captured SHA')
    finally:os.close(fd)
    def reject(_):raise Unknown('invalid JSON constant')
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=reject)
def domains(ports,spec):
    need(set(ports)==set(spec),'explicit complete root domain')
    result={};n=1
    for k,t in ports.items():
        q=spec[k];need(q['type']==t,'exact root domain type')
        if t=='i64':
            need(set(q)=={'type','min','max'}and type(q['min'])is int and type(q['max'])is int and L<=q['min']<=q['max']<=U,'explicit i64 closed interval')
            result[k]=[q['min'],q['max'],set()];n*=q['max']-q['min']+1
        elif t=='bool':
            need(set(q)=={'type','allowed'}and type(q['allowed'])is list and 1<=len(q['allowed'])<=2 and all(type(v)is bool for v in q['allowed'])and len(q['allowed'])==len(set(q['allowed'])),'explicit Boolean finite domain')
            result[k]=set(q['allowed']);n*=len(result[k])
        else:raise Unknown('only i64 and Bool roots are admitted')
    return result,n
def narrow(e,want,d,log):
    if e[0]=='not':return narrow(e[1],not want,d,log)
    if e[0]=='param':
        need(e[2]=='bool','not a Bool condition');d[e[1]]&={want}
        log.append({'parameter':e[1],'operator':'eq','constant':want});possible(bool(d[e[1]]),'Boolean domain inconsistent');return
    if e[0]=='const':
        need(type(e[1])is bool,'nonboolean predicate');possible(e[1]is want,'constant branch inconsistent');return
    need(e[0]=='cmp','unsupported predicate')
    _,op,a,b=e;neg={'eq':'ne','ne':'eq','lt':'ge','le':'gt','gt':'le','ge':'lt'};flip={'eq':'eq','ne':'ne','lt':'gt','le':'ge','gt':'lt','ge':'le'}
    if not want:op=neg[op]
    if a[0]=='const'and b[0]=='param':a,b=b,a;op=flip[op]
    need(a[0]=='param'and a[2]=='i64'and b[0]=='const'and type(b[1])is int and L<=b[1]<=U,'not a supported i64 formal-to-constant comparison')
    k=a[1];v=b[1];z=d[k]
    if op=='eq':z[0]=max(z[0],v);z[1]=min(z[1],v)
    elif op=='ne':z[2].add(v)
    elif op=='gt':z[0]=max(z[0],v+1)
    elif op=='ge':z[0]=max(z[0],v)
    elif op=='lt':z[1]=min(z[1],v-1)
    elif op=='le':z[1]=min(z[1],v)
    log.append({'parameter':k,'operator':op,'constant':v});possible(z[0]<=z[1],'i64 interval inconsistent')
def pick(d,ports):
    out={};bounds={}
    for k,t in ports.items():
        z=d[k]
        if t=='i64':
            lo,hi,exclude=z;v=lo
            while v in exclude:v+=1
            possible(v<=hi,'i64 interval and exclusions inconsistent')
            out[k]=v;bounds[k]={'min':lo,'max':hi,'excluded':sorted(exclude)}
        else:possible(bool(z),'empty Bool domain');out[k]=min(z);bounds[k]={'allowed':sorted(z)}
    return out,bounds
def solve(ir,receipt,goal):
    ig=sha(canonical(ir))
    need(ir['schema']==5 and ir['imports']==ir['constraints']==ir['atomic_regions']==[]and all(f['effect_mask']==0 and not f['requires_atomic']and not f['may_pause']for f in ir['functions']),'exact pure schema5')
    root=ir['functions'][ir['entry']]
    need(receipt['ok']is True and receipt['source_kind']=='checked_ir_only' and receipt['checked_ir_sha256']==receipt['checked_ir_raw_sha256']==receipt['input_raw_sha256']==ig and receipt['entry']==root['id']and receipt['independent_transport_verified']is True and receipt['effect_mask']==0 and not receipt['may_pause']and not receipt['requires_atomic'],'exact actual independent checked receipt')
    need(set(goal)=={'schema','definition','branch_source_path','condition','max_control_paths','root_domain'} and goal['schema']=='bind-root-path-inverse-goal-v1' and goal['definition']==root['id'] and type(goal['condition'])is bool and goal['max_control_paths']in (4,8),'exact bounded root goal')
    ports={p['id']:p['type']for p in root['ports']};d,card=domains(ports,goal['root_domain'])
    code=root['code'];need(len(code)<=1024 and all(z['pc']==i for i,z in enumerate(code)),'bounded checked code')
    target=[z for z in code if z['op']=='jump_false'and z['path']==goal['branch_source_path']];need(len(target)==1,'one exact root target branch origin');target=target[0];tp=target['pc']
    def nexts(i):
        q=code[i];op=q['op']
        if op=='end':return []
        if op=='jump':return [(q['a'],None)]
        if op=='jump_false':return [(i+1,True),(q['a'],False)]
        if op=='match':raise Unknown('match path inversion unsupported')
        return [(i+1,None)]
    # Enumerate only checked CFG paths to the selected branch; never enumerate
    # concrete inputs. Fail closed on loops, unsupported control, or > cap.
    reach={tp}
    for i in range(tp-1,-1,-1):
        ns=nexts(i);need(all(type(z)is int and i<z<len(code)for z,_ in ns),'backward/invalid edge is outside scope')
        if any(z in reach for z,_ in ns):reach.add(i)
    need(0 in reach,'no structural root path to target')
    pending=[(0,[])];routes=[]
    while pending:
        pc,seq=pending.pop()
        if pc==tp:
            routes.append(seq+[(pc,goal['condition'])]);need(len(routes)<=goal['max_control_paths'],'control path cap exceeded');continue
        for dst,v in reversed(nexts(pc)):
            if dst in reach:pending.append((dst,seq+[(pc,v)]))
        need(len(pending)+len(routes)<=goal['max_control_paths'],'control path cap exceeded')
    results=[]
    for route in routes:
        state=copy.deepcopy(d);log=[];stack=[];slots={p['slot']:('param',p['id'],p['type'])for p in root['ports']};r={'branch_decisions':[], 'constraints':log,'status':'UNKNOWN'}
        results.append(r)
        try:
            for pc,v in route:
                q=code[pc];op=q['op']
                if op=='load':need(q['a']in slots,'unresolved load');stack.append(slots[q['a']])
                elif op=='const':need(type(q['literal'])in (bool,int),'unsupported literal');stack.append(('const',q['literal']))
                elif op=='bind':need(q['a']not in slots and stack,'unsupported root binding');slots[q['a']]=stack.pop()
                elif op=='prim':
                    n=q['primitive'];arity=q['b'];need(type(arity)is int and 0<arity<=len(stack),'invalid checked stack arity')
                    a=stack[-arity:];del stack[-arity:]
                    if n=='not':need(arity==1,'not arity');stack.append(('not',a[0]))
                    else:need(n in ('eq','ne','lt','le','gt','ge') and arity==2,'unsupported primitive '+n);stack.append(('cmp',n,*a))
                elif op=='jump_false':
                    need(type(v)is bool and stack,'exact checked branch decision')
                    e=stack.pop();r['branch_decisions'].append({'pc':pc,'path':q['path'],'condition':v,'successor_pc':pc+1 if v else q['a']})
                    narrow(e,v,state,log)
                elif op=='jump':pass
                else:raise Unknown('unsupported instruction '+op)
            args,bounds=pick(state,ports);r.update(status='PREDICTED_WITNESS_NOT_EXECUTED',candidate_root_args=args,narrowed_root_domain=bounds)
        except Infeasible as e:r.update(status='INFEASIBLE_THIS_SUPPLIED_DOMAIN_PATH',reason=str(e))
        except (Unknown,KeyError,IndexError,TypeError)as e:r.update(status='UNKNOWN',reason=str(e))
    # Each path may yield a witness; inability to model a path (or all paths)
    # never asserts arbitrary program unreachability.
    status='PREDICTED_WITNESSES_NOT_EXECUTED'if any(x['status']=='PREDICTED_WITNESS_NOT_EXECUTED'for x in results)else'UNKNOWN'
    return {'ok':status!='UNKNOWN','status':status,'checked_ir_sha256':ig,'target':{'definition':root['id'],'pc':tp,'path':target['path'],'condition':goal['condition']},'control_paths_count':len(routes),'root_domain_cardinality':card,'enumerated_candidate_root_inputs':0,'paths':results,'all_inputs_proved':False,'approval_granted':False,'committed':False,'runtime_revision_label_only':receipt['revision']}
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for k in ('ir','receipt','goal'):
        a.add_argument('--'+k,required=True);a.add_argument('--'+k+'-sha256',required=True)
    x=a.parse_args()
    try:
        v=solve(*(read(getattr(x,k),getattr(x,k+'_sha256'))for k in ('ir','receipt','goal')))
        print(canonical(v).decode());return 0 if v['ok']else 2
    except Exception as e:
        print(canonical({'ok':False,'status':'UNKNOWN','reason':str(e),'enumerated_candidate_root_inputs':0,'approval_granted':False,'committed':False}).decode());return 2
if __name__=='__main__':raise SystemExit(main())
