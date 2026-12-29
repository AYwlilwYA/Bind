#!/usr/bin/env python3
"""Bounded source-only package closure admission cache. Whole global check remains mandatory."""
import argparse, collections, copy, hashlib, json, os, pathlib, stat, subprocess, sys, tempfile, time
P=pathlib.Path
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
CLI='195ae8ec75d5cbe77f6529b3760b5d2745ee995c8b3e21628c20746837139025'
PINS={'bind-public-cli-release-v26-next/package_resolution.py':'f218f38238a0eef5faeebb88015566e9a8cdcc38c39625c4829d7012756a0b64',
      'bind-public-cli-release-v26-next/library_lock.py':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b',
      'bind-object-model-unify/experiments/object_view.py':'9f1cbc7d029493edec53f93208052bc21d947b7399b9a1d794f3eea8f8881b4c'}
GOAL='585887195f314f3335108145715f627394a57663d0b9ed24a30b79304e6bebde'
GOAL_DOMAIN='ecd511d87dec181d9757ed5d37c71ea5053cdb5b4068a2ee0fdd481086ad32d0'
GOAL_PIN={'approved_revision':1,'approved_sha256':'25810a22ed80a3a92555916552e03076f4e5f65fc326e9ecacb80febb2776957','store_id':'41f0e06c9ff04a5c8b953984a12fa66e','target_id':'synthetic-two-reservation-boundary-v1'}
OPS={'load','prim','const','bind','jump','jump_false','end','variant','call','record','unbind','match','list'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return digest(canon(x))
def pairs(xs):
    out={}
    for k,v in xs:
        need(k not in out,'duplicate JSON key');out[k]=v
    return out
def parse(raw):
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda v: (_ for _ in ()).throw(ValueError('invalid JSON constant')))
def read(path):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_size<=16*1024*1024,'ordinary bounded regular file required')
        with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(16*1024*1024+1)
        need(len(b)<=16*1024*1024,'file bound');return b
    finally:os.close(fd)
def coord(p):return p['id']+'@'+p['version']
def lock(s):
    return {'schema':'bind-local-module-source-lock-v1','packages':[{'coordinate':coord(p),'source_sha256':sha(p)}for p in sorted(s['packages'],key=coord)]}
def interface(p):
    defs={}
    for m in [p,*p.get('modules',{}).values()]:
        need(not m.get('imports'),'host imports outside module evidence profile')
        for id,d in m.get('defs',{}).items():
            need(id not in defs,'duplicate def')
            defs[id]={k:v for k,v in d.items() if k!='body'}
    need(all(id in defs for id in p['exports']),'invalid declared exports')
    return {id:defs[id] for id in sorted(p['exports'])}
def closure(k,edges):
    seen=set();todo=[k]
    while todo:
        x=todo.pop()
        if x in seen:continue
        seen.add(x);todo.extend(edges[x]-seen)
    return sorted(seen)
def projection(source,pkg,entry,deps):
    p,v=pkg.rsplit('@',1)
    # Exact closed subset in original order; never stubs or inferred signatures.
    return {'schema':source['schema'],'entry':{'package':p,'version':v,'def':entry},
            'packages':[x for x in source['packages'] if coord(x) in deps]}
def normalized(ir):
    # Dense function indexes differ between valid projected and whole programs.
    # This limited comparison lifts only direct call index to stable DefID;
    # every other declared signature, local, path, op, argument and PC remains.
    need(not ir.get('imports') and not ir.get('constraints') and not ir.get('atomic_regions'),'IR scope is not ordinary direct pure')
    fs=ir['functions'];ids=[f['id']for f in fs]
    need(len(set(ids))==len(ids) and [f['index'] for f in fs]==list(range(len(fs))),'function id/index mismatch')
    result={}
    for f in fs:
        x=copy.deepcopy(f);x.pop('index')
        for i in x['code']:
            need(i['op'] in OPS,'unsupported instruction in comparison: '+i['op'])
            if i['op']=='call':
                need(type(i['a'])is int and 0<=i['a']<len(ids),'bad target index')
                i['a']=ids[i['a']]
        result[f['id']]=sha(x)
    return result

class Checker:
    def __init__(self,b,goal,domain):
        self.b=b;self.cli=b/'bind-public-cli-release-v26-next/bind'
        self.core=b/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
        self.verify()
        sys.path[:0]=[str(b/'bind-public-cli-release-v26-next'),str(b/'bind-object-model-unify')]
        import package_resolution
        self.resolver=package_resolution
        self.goal_raw=read(goal);need(digest(self.goal_raw)==GOAL,'exact earlier independent synthetic goal required')
        self.goal=parse(self.goal_raw)['value'];need(self.goal['pin']==GOAL_PIN,'goal pin mismatch')
        need(self.goal['object']['root_def_id']=='workflow@1::Batch','unexpected synthetic target root')
        domain_raw=read(domain);need(digest(domain_raw)==GOAL_DOMAIN,'exact historical target input domain required');self.domain=parse(domain_raw)
        self.cache=collections.OrderedDict()
        self.env={'core_sha256':CORE,'public_cli_sha256':CLI,'resolver_files':PINS,'tool_sha256':digest(read(P(__file__))),'runtime':sys.version}
    def verify(self):
        need(digest(read(self.core))==CORE and digest(read(self.cli))==CLI,'exact frozen core/public CLI required')
        for path,h in PINS.items():need(digest(read(self.b/path))==h,'resolver pin changed')
    def invoke(self,cmd):
        t=time.perf_counter();r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        d=parse(r.stdout);need(isinstance(d,dict)and type(d.get('ok'))is bool and d['ok']==(r.returncode==0),'actual core status mismatch')
        return d,time.perf_counter()-t
    def admit(self,s,work):
        p=work/'source.json';p.write_bytes(canon(s))
        tr,t=self.invoke([self.core,'translate',p,'--expect-source-sha',sha(s)])
        evidence={'source_sha256':sha(s),'translation_seconds':t,'ok':tr['ok'],'entry':s['entry']}
        if not tr['ok']:
            evidence['rejection']=tr;return evidence
        need(tr['source_sha256']==sha(s) and tr['independent_transport_verified'] and tr['checked_ir_serializable'],'translation provenance mismatch')
        ir=tr['ir'];p=work/'ir.json';p.write_bytes(canon(ir))
        h=sha(ir);need(tr['checked_ir_sha256']==h,'IR digest mismatch')
        rr,t2=self.invoke([self.core,'check-ir',p,'--expect-ir-sha',h])
        need(rr['ok'] and rr['checked_ir_sha256']==h and rr['checked_ir_raw_sha256']==h and rr['independent_transport_verified'],'actual independent IR reload mismatch')
        evidence.update(checked_ir_sha256=h,checked_ir_bytes=len(canon(ir)),actual_reload=rr,reload_seconds=t2,
                        normalized_functions=normalized(ir),instruction_count=sum(len(f['code'])for f in ir['functions']))
        return evidence
    def graph(self,s):
        need(set(s)=={'schema','entry','packages'} and s['schema']=='bind-bundle-v1','explicit ordinary bundle required')
        ps={coord(p):p for p in s['packages']}
        need(len(ps)==len(s['packages']) and len(ps)<=32,'duplicate or too many package coordinates')
        deps={k:set()for k in ps};roots=collections.defaultdict(set)
        for k,p in ps.items():
            interface(p)
            for target,path,fn in self.resolver.sites(p):
                q='@'.join(target)
                need(q in ps,'missing explicit package '+q)
                deps[k].add(q);roots[q].add(fn)
        e=s['entry'];q=e['package']+'@'+e['version'];need(q in ps,'entry coordinate missing');roots[q].add(e['def'])
        need(all(set(roots[k])<=set(ps[k]['exports']) for k in ps),'root lacks explicit source export')
        need(sum(len(r)for r in roots.values())<=100,'probe bound')
        return ps,deps,roots
    def observed_goal(self,s,work):
        # Pinned historical target, independently selected before current
        # candidates. Three neighboring finite cases, not an approval.
        ps,edges,_=self.graph(s);proj=projection(s,'workflow@1','Batch',closure('workflow@1',edges))
        p=work/'source.json';p.write_bytes(canon(proj));a=work/'args.json'
        cases={c['id']:c for c in self.goal['object']['cases']};rows=[]
        for q in (59,60,61):
            args=copy.deepcopy(self.domain['base']['args']);args['requests'][0]['qty']=30;args['requests'][1]['qty']=q
            case=cases['q30-'+str(q)];need(sha(args)==case['input_sha256'],'historical goal input digest mismatch')
            a.write_bytes(canon(args));r,t=self.invoke([self.core,'run',p,'--expect-source-sha',sha(proj),'--args-file',a,'--budget','10000'])
            if not r['ok']:
                rows.append({'case':case['id'],'actual_rejection':r,'status':'unknown'});continue
            obs=[]
            for ch in self.goal['object']['channels']:
                x={'result':r['value']}
                for z in ch['path']:x=x[z]
                expected=case['observations'][ch['id']][0]
                need(sha(expected['value'])==expected['value_sha256'],'goal expected value digest mismatch')
                obs.append({'channel':ch['id'],'actual':x,'expected':expected['value'],'match':sha(x)==expected['value_sha256']})
            rows.append({'case':case['id'],'input_sha256':sha(args),'status':'match' if all(x['match']for x in obs) else 'conflict','checks':obs,'run_seconds':t,'actual_checked_ir_sha256':r['checked_ir_sha256']})
        return {'authority':'earlier explicit synthetic local test target, not user or implementation approval','pin':GOAL_PIN,'view_sha256':GOAL,'cases':rows}
    def check(self,s,source_lock,work):
        self.verify();need(source_lock==lock(s),'explicit package content/version lock differs')
        ps,edges,roots=self.graph(s);closures={k:closure(k,edges)for k in ps}
        goal_scope=set(closures['workflow@1'])
        rows=[];seen=collections.defaultdict(set);t0=time.perf_counter()
        for k in sorted(ps):
            dep=closures[k]
            inputs={'coordinate':k,'roots':sorted(roots[k]),'exact_package_locks':[{'coordinate':q,'source_sha256':sha(ps[q]),'export_interface_sha256':sha(interface(ps[q]))}for q in dep],
                    'projected_package_order':[coord(p)for p in s['packages']if coord(p) in dep],'environment':self.env,
                    'independent_goal_pin':GOAL_PIN if goal_scope&set(dep) else None,'independent_goal_view_sha256':GOAL if goal_scope&set(dep) else None,'independent_goal_domain_sha256':GOAL_DOMAIN if goal_scope&set(dep) else None}
            key=sha(inputs);hit=key in self.cache
            if hit:
                entries=self.cache.pop(key);self.cache[key]=entries
            else:
                entries=[self.admit(projection(s,k,root,dep),work) for root in inputs['roots']]
                if entries and all(x['ok']for x in entries):
                    self.cache[key]=entries
                    while len(self.cache)>48:self.cache.popitem(last=False)
            row={'package':k,'scope':'incoming static exported roots only, not all library exports','key_sha256':key,'cache_hit':hit,'inputs':inputs,'checks':entries}
            rows.append(row)
            for x in entries:
                for f,h in x.get('normalized_functions',{}).items():seen[f].add(h)
        t1=time.perf_counter()
        # Mandatory whole-source check + reload, regardless of cache hit or a
        # projected rejection. Projection evidence is not a publish authority.
        whole=self.admit(s,work);t2=time.perf_counter()
        fns=whole.get('normalized_functions',{})
        coverage={'matched':[f for f,h in fns.items() if seen[f]=={h}],'missing':[f for f in fns if not seen[f]],
                  'mismatch':[f for f,h in fns.items() if seen[f] and seen[f]!={h}],
                  'whole_functions':len(fns),'projected_conflicting_descriptors':sorted(k for k,v in seen.items() if len(v)>1),'projected_only':sorted(set(seen)-set(fns))}
        # Test the actual public entry's static admission independently as well.
        p=work/'source.json';p.write_bytes(canon(s));public,pt=self.invoke([self.cli,'check','--source',p])
        need(public['ok']==whole['ok'],'whole translation and public checker verdict differ')
        if whole['ok']:
            need(public['program']['source_sha256']==sha(s) and public['core']['checked_ir_sha256']==whole['checked_ir_sha256'],'public source/checked IR pin differs')
        else:need(public['code']==whole['rejection']['code'],'public rejection code differs')
        goal=self.observed_goal(s,work) if whole['ok'] else {'status':'unknown_global_check_failed','pin':GOAL_PIN}
        self.verify()
        return {'schema':'bind-local-module-check-evidence-v1','whole_authority_retained':True,'program_static_ok':whole['ok'],
                'package_scope_count':len(rows),'package_hits':sum(x['cache_hit']for x in rows),'package_misses':sum(not x['cache_hit']for x in rows),
                'actual_projected_root_admissions':sum(len(x['checks'])for x in rows if not x['cache_hit']),
                'reused_root_receipts':sum(len(x['checks'])for x in rows if x['cache_hit']),
                'package_checks':rows,'whole':whole,'whole_public_check':public,'comparison':coverage,'independent_goal_observation':goal,
                'times':{'projected_root_check_seconds':t1-t0,'whole_translate_and_reload_seconds':t2-t1,'public_check_seconds':pt},
                'may_publish_program':False,'scope':'incremental closed package-root diagnostic admissions, not full module interface/link authority'}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--release-root',type=P,required=True);a.add_argument('--goal-view',type=P,required=True);a.add_argument('--goal-domain',type=P,required=True)
    a.add_argument('--source',type=P,action='append',required=True);a.add_argument('--lock',type=P,action='append',required=True);a.add_argument('--output',type=P,required=True)
    x=a.parse_args();need(len(x.source)==len(x.lock) and 1<=len(x.source)<=8,'one exact lock per source required')
    c=Checker(x.release_root.resolve(),x.goal_view,x.goal_domain)
    need(not os.path.lexists(x.output),'new output directory required');x.output.mkdir()
    results=[]
    with tempfile.TemporaryDirectory(prefix='bind-v31-module-check-') as t:
        for i,(sf,lf) in enumerate(zip(x.source,x.lock)):
            r=c.check(parse(read(sf)),parse(read(lf)),P(t));(x.output/f'build-{i:02d}.json').write_bytes(canon(r))
            results.append({'static_ok':r['program_static_ok'],'package_hits':r['package_hits'],'actual_root_checks':r['actual_projected_root_admissions'],'comparison':r['comparison'],'times':r['times']})
    all_static=all(r['static_ok']for r in results)
    print(json.dumps({'ok':all_static,'all_programs_static_ok':all_static,'evidence_completed':True,'results':results}))
    return 0 if all_static else 1
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,RuntimeError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:
        print(json.dumps({'ok':False,'error':str(e)}));raise SystemExit(1)
