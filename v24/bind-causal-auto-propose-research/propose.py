#!/usr/bin/env python3
"""Infer a bounded paired causal repair hypothesis from independent flow intent."""
import argparse,base64,gzip,hashlib,json,os,stat,subprocess,sys
from collections import defaultdict
from pathlib import Path
BIND_SHA='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
FLOW_SHA='4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04'
sys.dont_write_bytecode=True
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def need(x,m):
    if not x:raise ValueError(m)
def cap(p,digest=None,limit=8*1024*1024):
    p=Path(p);need(p.is_absolute()and p.resolve()==p,'exact canonical input')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
        need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,'bounded single-link regular file')
        with os.fdopen(os.dup(fd),'rb')as f:b=f.read(limit+1)
        need(len(b)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p and (digest is None or sha(b)==digest),'exact input changed')
        return b,sig(a)
    finally:os.close(fd)
def j(b):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate input field');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite input')))
def one(a,msg):need(len(a)==1,msg);return a[0]
def same(anchor,e):return all(anchor.get(k)==v for k,v in e.items())
def path(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('bind','locator','pin','intent','flow','output'):a.add_argument('--'+n,type=Path,required=True)
    for n in ('intent-sha256','flow-sha256'):a.add_argument('--'+n,required=True)
    x=a.parse_args();out=x.output;raw=None;caps={}
    try:
        b=x.bind;d=b.parent;r=d.parent;loc=x.locator;pf=x.pin;db=loc.parent/'program.sqlite';pol=loc.parent/'policy.json';wal=loc.parent/'program.sqlite-wal'
        def add(p,digest=None,limit=8*1024*1024):
            z=cap(p,digest,limit);caps[p]=(z,limit);return z[0]
        def obj(p):return j(caps[p][0][0])
        def watch():
            need(all(cap(p,limit=lim)==row for p,(row,lim)in caps.items())and (wal in caps or not os.path.lexists(wal)),'original authority, evidence or input changed')
        add(b,BIND_SHA);lc=j(add(loc));pin=j(add(pf));policy=j(add(pol,lc['policy_raw_sha256']));add(db,limit=64*1024*1024)
        if os.path.lexists(wal):add(wal,limit=0)
        need(lc['schema']=='bind-local-source-development-locator-v1'and lc['store_id']==pin['store_id'],'exact original current pure locator')
        intent=j(add(x.intent,x.intent_sha256));fp=x.flow/'call-flow-reference.json';previous=j(add(fp,x.flow_sha256))
        need(intent['schema']=='bind-independent-fulfillment-intent-v1'and previous['ok']is True and previous['program']==pin and previous['catalog']['program']==pin and previous['source_local_read_only']is True and previous['database_write']is False and previous['approval_granted']is False,'explicit independent intent and actual original flow')
        sc=x.flow/'checked/transport.json';ip=x.flow/'checked/checked-ir.json';si=sha(add(sc));ir=j(add(ip));ih=sha(canon(ir))
        need(ih==sha(caps[ip][0][0])==previous['catalog']['checked_ir_sha256']and ir['schema']==5 and ir['imports']==ir['constraints']==ir['atomic_regions']==[]and all(f['effect_mask']==0 and not f['requires_atomic']and not f['may_pause']for f in ir['functions']),'actual pure checked IR')
        sr=j(add(x.flow/'checked/source-check.stdout'));ic=j(add(x.flow/'checked/independent-check-ir.stdout'))
        need(sr['source_sha256']==sr['input_raw_sha256']==si and sr['checked_ir_sha256']==ic['checked_ir_sha256']==ic['checked_ir_raw_sha256']==ic['input_raw_sha256']==ih and ic['source_kind']=='checked_ir_only'and ic['independent_transport_verified']is True,'same true original independent checked IR')
        att=Path(lc['local_build_attestation']);ad=j(add(att,lc['local_build_attestation_sha256']));core=att.parent/'bind-core';add(core,lc['core_sha256'],64*1024*1024)
        need(ad['core_sha256']==lc['core_sha256']and ad['authority_granted']is False,'original attested core identity')
        fl=d/'source_local_flow.py';add(fl,FLOW_SHA);sys.path[:0]=[str(r/'bind-flat-authority-next/src'),str(r/'bind-object-model-v30-next'),str(r/'bind-object-model-unify'),str(d)]
        import source_local_flow as flow
        need(Path(flow.__file__)==fl,'exact flow loader')
        for n,h in flow.PINS.items():add(d/n,h)
        ref,life,*_=flow.load(d,{p:z[0]for p,z in caps.items()},sha)
        ref.sidecar_state(db,{(z[0][1][0],z[0][1][1])for p,z in caps.items()if p.name not in ('program.sqlite-wal','program.sqlite-shm')})
        anchors=previous['catalog']['anchors'];fs={f['id']:f for f in ir['functions']};root=ir['functions'][ir['entry']]['id'];rules={c['id']:c for c in policy['cases']};cases=intent['cases'];roleanchors={k:one([z for z in anchors if same(z,e)],'independent role anchor not unique: '+k)for k,e in intent['roles'].items()}
        need(bool(cases)and set(cases)<=set(rules),'independent case IDs must reference actual original Gate')
        # Validate all supplied role anchors against actual checked origins.
        for z in roleanchors.values():
            f=fs[z['caller']];i=f['code'][z['checked_pc']]
            need(i['op']=='call'and i['path']==z['source_path']and ir['functions'][i['a']]['id']==z['callee'],'actual checked role origin differs')
        obs={};groups=defaultdict(list)
        for k,z in roleanchors.items():groups[z['caller']].append(k)
        for idx,c in enumerate(previous['actual_cases']):
            cid=c['case_id']
            if cid not in cases:continue
            need(c['actual_source_ir_agreement']is True and c['complete_validated_lifecycle']is True and c['original_gate_case_result_verified']is True,'actual complete original case evidence')
            cp=x.flow/f'case-{idx:02d}';args=j(add(cp/'args.json'));u=j(add(cp/'source.stdout'));v=j(add(cp/'ir.stdout'))
            need(args==rules[cid]['args']and u['entry']==v['entry']==root and u['revision']==v['revision']==pin['revision']and u['source_sha256']==si and v['checked_ir_raw_sha256']==ih and u['checked_ir_sha256']==v['checked_ir_sha256']==ih and u['value']==v['value']==rules[cid]['expected']and ref.prior.outcome(u)==ref.prior.outcome(v)and {k:z for k,z in u['trace'].items()if k!='program'}=={k:z for k,z in v['trace'].items()if k!='program'},'exact original actual source/IR and independent numerical case')
            t={'rev':pin['revision'],'ir':ir,'root':root,'h':ih};lv=life(t,u,16384);need(lv is not None and lv==life(t,v,16384),'complete actual original lifecycle')
            acts,rets=lv;roles={}
            for k,q in roleanchors.items():roles[k]=[e for e in acts.values()if e['definition']==q['callee']and e.get('callsite',{}).get('definition')==q['caller']and e['callsite']['pc']==q['checked_pc']and e['callsite']['path']==q['source_path']]
            expected=cases[cid];need(set(expected['counts'])==set(roles),'complete independent role counts')
            obs[cid]=(roles,acts,rets,u['trace']['events'],expected)
        need(set(obs)==set(cases),'all independent selected cases have actual original lifecycle')
        # Exact swapped sibling calls, both directions witnessed. For every
        # supplied relevant case, no mixed currently-correct branch is ignored.
        eligible=[]
        for owner,labels in groups.items():
            if len(labels)!=2:continue
            f=fs[owner];code=f['code'];br=[i for i in code if i['op']=='jump_false']
            if len(br)!=1 or br[0]['pc']!=1 or code[0]['op']!='load':continue
            q=br[0];mapping={};witnesses=[];valid=True
            fp0=[p for p in f['ports']if p['slot']==code[0]['a']and p['type']=='bool']
            if len(fp0)!=1:continue
            formal=fp0[0]['id']
            for cid,(roles,acts,rets,ev,exp) in obs.items():
                want=[k for k in labels if exp['counts'][k]==1];got=[k for k in labels if len(roles[k])==1]
                if not want and not got and all(exp['counts'][k]==0 and not roles[k]for k in labels):continue
                if len(want)!=1 or len(got)!=1 or want[0]==got[0]or any(exp['counts'][k]not in (0,1)or len(roles[k])>1 for k in labels):valid=False;break
                child=roles[got[0]][0];ctx=child['parent_context'];sel=acts[ctx]
                if sel['definition']!=owner:valid=False;break
                zz=[z for z in ev if z['kind']=='branch'and z['context']==ctx and z['definition']==owner and z['pc']==q['pc']and z['path']==q['path']]
                if len(zz)!=1:valid=False;break
                e=zz[0];c=e['condition']
                if type(c)is not bool or e['successor_pc']!=(q['pc']+1 if c else q['a']) or sel.get('inputs_complete')is not True or sel['inputs'].get(formal)!={'kind':'bool','value':c} or (c in mapping and mapping[c]!=(got[0],want[0])):valid=False;break
                mapping[c]=(got[0],want[0]);witnesses.append({'case_id':cid,'actual_branch':c,'actual_formal_input':{'id':formal,'type':'bool','value':c},'actual_role':got[0],'independent_expected_role':want[0],'actual_checked_pc':q['pc'],'actual_successor':e['successor_pc'],'actual_callsite_node':roleanchors[got[0]]['node_id']})
            if valid and set(mapping)=={False,True}and mapping[True]==tuple(reversed(mapping[False])):eligible.append((owner,q,mapping,witnesses))
        owner,branch,directions,contrast=one(eligible,'no unique simple selector with independent opposite-role contrast on BOTH actual directions')
        # Verify the two source branches are pure direct return paths. No
        # transformation based only on numerical equality; unsupported control
        # shapes are UNKNOWN.
        f=fs[owner];code=f['code']
        def direct_return(pc,role):
            wanted=roleanchors[role];calls=[]
            while pc<len(code):
                i=code[pc];op=i['op']
                if op=='call':calls.append(i)
                elif op=='end':break
                else:need(op in ('load','const'),'unsupported non-simple branch return')
                pc+=1
            need(pc<len(code)and len(calls)==1 and code[pc-1] is calls[0] and calls[0]['pc']==wanted['checked_pc']and calls[0]['path']==wanted['source_path'],'branch not a unique direct role return')
        direct_return(branch['pc']+1,directions[True][0]);direct_return(branch['a'],directions[False][0])
        # Static independent missing required source / existing forbidden source.
        required=[z['edge']for z in intent['static_edges']if z['present']is True]
        forbidden=[(z['edge'],a)for z in intent['static_edges']if z['present']is False for a in anchors if same(a,z['edge'])]
        bad,anchor=one(forbidden,'not one explicit forbidden actual static edge')
        want=one([z for z in required if z['caller']==bad['caller']and z['caller_module']==bad['caller_module']and z['boundary']==bad['boundary']=='APP'and not any(same(a,z)for a in anchors)],'not one explicit absent required replacement source edge')
        need(bad['callee']!=want['callee'],'distinct independently required source')
        need(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(p)for p in (b.parent.parent,loc.parent,x.flow)),'fresh external private evidence')
        out.mkdir(mode=0o700);raw=gzip.open(out/'actual-queries.jsonl.gz','xb',compresslevel=9)
        def remember(n,bb,ee=b'',rc=0,argv=None):
            raw.write(canon({'name':n,'raw_b64':base64.b64encode(bb).decode(),'sha256':sha(bb),'stderr_b64':base64.b64encode(ee).decode(),'rc':rc,'argv':list(map(str,argv))if argv else None})+b'\n');raw.flush()
        base=[sys.executable,'-B',b,'project','source-local'];flags=['--locator',loc,'--local-pin',pf];file=out/'query.request'
        def run(n,args):
            watch();z=subprocess.run(list(map(str,args)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});remember(n,z.stdout,z.stderr,z.returncode,args);watch();need(z.returncode==0 and not z.stderr,'original '+n+' refused');v=j(z.stdout);need(v['ok']and v['program']==pin,'actual current pin differs');return v
        def query(n,q):
            file.write_bytes(canon({**q,'max_bytes':65536}));remember(n+'-request',file.read_bytes());return run(n,[*base,'query',*flags,'--request-file',file])
        current=run('current-check',[*base,'check',*flags]);need(current['core']['checked_ir_sha256']==ih and current['core']['source_sha256']==si,'current live graph checked identity differs')
        old=query('forbidden-node',{'relation':'node','node_id':anchor['node_id']})['node']
        opt=query('forbidden-options',{'relation':'standard-development-options','node_id':anchor['node_id']})
        need(old['node_sha']==anchor['node_sha256']==opt['node_sha']and opt['app_owned']is True and old['definition_id']==bad['caller']and old['value']['op']=='call'and old['value']['target']==bad['callee'],'exact current app-owned expression target')
        newdef=query('required-owner',{'relation':'standard-development-options','definition_id':want['callee']});need(newdef['app_owned']is True,'required source is exact owned definition')
        op=query('old-ports',{'relation':'standard-ports','definition_id':bad['callee']})['ports'];np=query('new-ports',{'relation':'standard-ports','definition_id':want['callee']})['ports']
        need(len(op)==len(np)==len(old['value']['args'])and {z['abi_name']:z['type']for z in op}=={z['abi_name']:z['type']for z in np},'exact matching source target port ABI/types')
        oldports={z['port_identity']:z for z in op};newports={z['abi_name']:z['port_identity']for z in np}
        v={'op':'call','target':want['callee'],'args':[{'port_id':newports[oldports[a['port_id']]['abi_name']],'value':a['value']}for a in old['value']['args']]}
        first={**opt['replace_expression']['request_template'],'value':v}
        nodes=query('selector-nodes',{'relation':'node-list','definition_id':owner});need(nodes['next_cursor']is None,'complete bounded selector node list')
        stmt=one([z for z in nodes['nodes']if z['kind']=='stmt'and path(owner,z['path'])==branch['path']],'unique stable original selector statement')
        n0=one([z for z in nodes['nodes']if z['kind']=='expr'and z['path']==stmt['path']+['cond']],'unique original condition expression')
        n=query('condition-node',{'relation':'node','node_id':n0['node_id']})['node'];o=query('condition-options',{'relation':'standard-development-options','node_id':n0['node_id']})
        ports=query('selector-ports',{'relation':'standard-ports','definition_id':owner})['ports']
        need(n['node_sha']==n0['node_sha']==o['node_sha']and n['value']['op']=='ref'and o['app_owned']is True and o['source_result_type']=='bool','exact original closed Bool root')
        p=one([p for p in ports if p['port_identity']==n['value']['id']and p['type']=='bool'],'actual stable Bool formal PortID')
        ck=one([z for z in f['ports']if z['id']==p['abi_name']and z['type']=='bool'and z['slot']==code[0]['a']],'actual checked Bool call/frame formal')
        need(code[0]['path']==path(owner,n['path']),'actual condition load same stable root')
        second={**o['replace_expression']['request_template'],'value':{'op':'prim','name':'not','args':[n['value']]}}
        need(first['node_id']!=second['node_id'] and old['definition_id']!=n['definition_id'],'distinct different app-owned repair roots')
        watch();result={'schema':'bind-causal-repair-hypothesis-v1','ok':True,'status':'PROPOSED_NOT_PREVIEWED','program':pin,'checked_ir_sha256':ih,'independent_intent_sha256':x.intent_sha256,'actual_prior_flow_sha256':x.flow_sha256,'static_edge_conflict':{'forbidden':bad,'required':want,'stable_node_id':old['node_id'],'old_node_sha':old['node_sha'],'old_ports':op,'new_ports':np},'selector_conflict':{'definition_id':owner,'condition_node_id':n['node_id'],'old_node_sha':n['node_sha'],'type':'bool','formal_port_id':p['port_identity'],'actual_checked_condition_pc':branch['pc'],'observed_independent_contrasts':contrast},'expression_requests':[first,second],'minimum_scope':'two distinct explicit local expression-root hypotheses in this bounded simple shape; not a global minimality or all-input proof','formal_atomic_batch_available':False,'candidate_checked':False,'approval_granted':False,'database_write':False,'committed':False}
        remember('summary',canon(result));print(canon(result).decode());return 0
    except Exception as e:
        print(canon({'schema':'bind-causal-repair-hypothesis-v1','ok':False,'status':'UNKNOWN','reason':str(e),'candidate_checked':False,'approval_granted':False,'database_write':False,'committed':False}).decode());return 2
    finally:
        if raw:raw.close()
if __name__=='__main__':raise SystemExit(main())
