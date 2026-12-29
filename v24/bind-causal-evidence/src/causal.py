#!/usr/bin/env python3
"""Derive evidence-only happens-before edges from an existing real Bind trace.
No execution, no assumed total order between contexts/channels.
"""
import argparse,hashlib,json,pathlib,sys
from collections import defaultdict,deque
from bisect import bisect_left,bisect_right
MAX_ROWS=16384
def need(x,m):
    if not x:raise ValueError(m)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:
        need(k not in d,'duplicate JSON key '+k);d[k]=v
    return d
def read_checked(path,digest):
    path=pathlib.Path(path);need(path.stat().st_size<=16*1024*1024,'evidence input too large')
    raw=path.read_bytes();need(sha(raw)==digest,'requested exact evidence SHA does not match')
    return json.loads(raw,object_pairs_hook=pairs)
def write(path,x):
    with pathlib.Path(path).open('xb') as f:f.write(canon(x)+b'\n')
def exact_int(v):return v if type(v)is int else None
def scalar(outline,kind):
    if isinstance(outline,dict) and outline.get('kind')==kind and 'value'in outline:
        v=outline['value']
        if kind=='i64':return exact_int(v)
        if kind=='text' and type(v)is str:return v
    return None
def value_complete(v):
    # Only full typed outline evidence; incomplete prefix/alias/ref never
    # serves as an equality witness, even if two projections look equal.
    if not isinstance(v,dict):return False
    k=v.get('kind')
    if k=='unit':return 'value'in v and v['value']is None
    if k=='bool':return type(v.get('value'))is bool
    if k=='i64':return type(v.get('value'))is int
    if k=='text':return type(v.get('value'))is str and not v.get('omitted',False)
    if k=='fixed_int':
        x=v.get('value')
        if not isinstance(x,dict) or set(x)!={'type','bits_hex'}:return False
        t=x['type'];bits=x['bits_hex']
        return (isinstance(t,dict) and set(t)=={'kind','bits','signed'} and t['kind']=='int'
                and type(t['bits']) is int and t['bits'] in (8,16,32,64) and type(t['signed']) is bool
                and isinstance(bits,str) and len(bits)==t['bits']//4
                and all(c in '0123456789abcdef' for c in bits))
    if k=='list':return v.get('complete')is True and isinstance(v.get('prefix'),list) and len(v['prefix'])==v.get('length') and all(value_complete(x)for x in v['prefix'])
    if k=='record':return v.get('complete')is True and isinstance(v.get('fields'),dict) and len(v['fields'])==v.get('field_count') and all(value_complete(x)for x in v['fields'].values())
    return False
def first_arg(e):
    args=e.get('args',{})
    return scalar(args.get('prefix',[None])[0],'i64') if args.get('prefix') else None
def field(v,key):
    return v.get('fields',{}).get(key) if isinstance(v,dict) and v.get('kind')=='record' else None
def by_seq(events):return [e['seq']for e in events]
class Evidence:
    def __init__(self,journal,raw_sha,core_sha):
        need(journal.get('schema')=='bind.virtual-reexecution-journal-v1','not a frozen virtual execution journal')
        j=journal.copy();rid=j.pop('journal_sha256',None)
        need(rid==sha(canon(j)) and j['result_sha256']==sha(canon(j['result'])),'journal checksum mismatch')
        lock=j['lock'];need(lock['core_sha256']==core_sha,'independent core pin mismatch')
        r=j['result'];need(r.get('status')=='actual_execution' and r.get('trace_available')is True,'no actual trace')
        a=r['actual'];t=a['trace'];need(t['schema']=='bind.actual-flow-trace-v1' and t['scope']=='interpreted_actual_dispatch','unsupported trace profile')
        key='checked_ir_sha256' if lock['kind']=='checked-ir' else 'source_sha256'
        need(a[key]==lock['expected_canonical_sha256'] and a['input_raw_sha256']==lock['raw_program_sha256'] and a['revision']==lock['revision'] and
             t['program'][key]==lock['expected_canonical_sha256'] and t['program_revision']==lock['revision'] and t['program']['entry']==j['entry'],'trace/program lock mismatch')
        self.run=rid;self.raw_sha=raw_sha;self.lock=lock;self.t=t;self.mode=a['mode']
        self.events=t['events'];need(isinstance(self.events,list) and len(self.events)<=MAX_ROWS,'trace row bound')
        seq=by_seq(self.events)
        need(all(type(x)is int and x>0 for x in seq)and seq==sorted(set(seq)),'occurrence seq not unique/increasing')
        need(t['total_events']>=len(seq) and (not seq or seq[-1]<=t['total_events'])and t['omitted_events']==t['total_events']-len(seq),'trace omission mismatch')
        need(t['event_stream_complete']==(t['omitted_events']==0),'inconsistent trace completeness')
        self.prefix=0
        for x in seq:
            if x==self.prefix+1:self.prefix=x
            else:break
        self.all_events={e['seq']:e for e in self.events};self.edges=[];self.edge_keys=set();self.unknown=[];self.unlisted_unknown=0
        self.lanes=defaultdict(list);self.activation={};self.terminal={};self.registration={};self.returns={}
        self.ambiguous_contexts=set()
        for e in self.events:
            if 'program_revision'in e:need(e['program_revision']==lock['revision'],'event crosses pinned revision')
            k=self.lane(e)
            if k is not None:self.lanes[k].append(e)
            if e['kind']=='activation':self.put_unique(self.activation,e.get('context'),e,'activation')
            if e['kind']=='task_registered':self.put_unique(self.registration,e.get('task_context'),e,'registration')
            if e['kind']=='task_terminal':self.put_unique(self.terminal,e.get('task_context'),e,'terminal')
            if e['kind']=='return':self.put_unique(self.returns,e.get('context'),e,'return')
        self.lane_seq={k:by_seq(v)for k,v in self.lanes.items()}
    def put_unique(self,m,k,e,role):
        need(type(k)is int and k>0,'invalid '+role+' context')
        if k in m:self.ambiguous_contexts.add(k);self.note(e,'ambiguous_'+role,'duplicate context lifecycle occurrence')
        else:m[k]=e
    def occurrence(self,e):return 'run:'+self.run+':'+str(e['seq'])
    def note(self,e,kind,reason,candidates=()):
        if len(self.unknown)>=1024:self.unlisted_unknown+=1;return
        self.unknown.append({'occurrence':self.occurrence(e),'kind':kind,'reason':reason,'candidates':[self.occurrence(c)for c in list(candidates)[:16]]})
    def edge(self,a,b,kind,**proof):
        if a is None or b is None:return
        if a['seq']>=b['seq']:
            self.note(b,'invalid_direction','actual evidence order does not support proposed '+kind,[a]);return
        key=(a['seq'],b['seq'],kind,canon(proof))
        if key in self.edge_keys:return
        self.edge_keys.add(key);self.edges.append({'from':self.occurrence(a),'to':self.occurrence(b),'kind':kind,'evidence':proof})
    @staticmethod
    def lane(e):
        # Only genuine activation/task-context observations. Merely naming a
        # target_context on an external scheduler event does not enter its lane.
        k=e.get('context')
        if type(k)is not int and e['kind'] in ('task_registered','task_terminal'):k=e.get('task_context')
        if type(k)is int and k>0 and type(e.get('root_context'))is int and type(e.get('program_revision'))is int:return (e['program_revision'],e['root_context'],k)
        return None
    def neighbor(self,k,s,previous):
        seq=self.lane_seq.get(k,[])
        i=bisect_left(seq,s)-1 if previous else bisect_right(seq,s)
        return self.lanes[k][i] if 0<=i<len(seq) else None
    def local(self):
        for k,events in self.lanes.items():
            if k[2]in self.ambiguous_contexts:continue
            previous=None;last_step=None
            for e in events:
                new_step=exact_int(e.get('step'))
                if last_step is not None and new_step is not None and new_step<last_step:
                    self.note(e,'step_regression','same actual activation step regressed; no local edge');previous=None
                if previous:self.edge(previous,e,'activation_order',context=k[2],root_context=k[1],basis='same observed activation/program order; not adjacency')
                if new_step is not None:last_step=new_step
                previous=e
        for context,child in self.activation.items():
            parent=child.get('parent_context')
            if type(parent)is not int:continue
            pa=self.activation.get(parent)
            if not pa or parent in self.ambiguous_contexts or context in self.ambiguous_contexts or pa['root_context']!=child['root_context']:
                self.note(child,'call_parent_unknown','no exact same-VM parent activation');continue
            origin=child.get('origin');site=child.get('callsite')
            if origin=='call_or_invoke':
                if not isinstance(site,dict)or site.get('definition')!=pa['definition']or site.get('kind')not in ('call','invoke')or type(site.get('pc'))is not int:
                    self.note(child,'callsite_unknown','no actual stable caller site');continue
                edge_kind='synchronous_call';proof={'callsite':site}
            elif origin=='constraint':
                edge_kind='constraint_activation';proof={'constraint':child.get('constraint')}
            else:continue
            k=self.lane(pa);before=self.neighbor(k,child['seq'],True)
            if before:self.edge(before,child,edge_kind,parent_context=parent,**proof)
            if edge_kind=='synchronous_call':
                ret=self.returns.get(context)
                if ret and ret.get('parent_context')==parent:
                    after=self.neighbor(k,ret['seq'],False)
                    # Parent cannot execute ordinary operations while its
                    # synchronous child runs. Missing records are not guessed.
                    during=self.neighbor(k,child['seq'],False)
                    if during and during['seq']<ret['seq']:
                        self.note(ret,'synchronous_parent_ambiguous','parent observations occurred before child return',[during]);continue
                    self.edge(ret,after,'synchronous_return',parent_context=parent,callsite=site)
                else:self.note(child,'return_not_observed','synchronous child return absent (may have failed or trace omitted)')
        # Predicate verdict is an actual boundary outcome; not equivalent to
        # target publication, especially for optimistic transaction attempts.
        for e in self.events:
            if e['kind']!='constraint_verdict':continue
            target=e.get('target_context');pa=self.activation.get(target)
            if pa and pa['root_context']==e['root_context']:
                after=self.neighbor(self.lane(pa),e['seq'],False)
                self.edge(e,after,'constraint_boundary_continuation',target_context=target,verdict=e.get('status'),publication='not inferred')
    def pauses(self):
        requests=defaultdict(list);pairs_map={}
        def key(e):return (e.get('program_revision'),e.get('root_context'),e.get('context'),e.get('step'),e.get('pause_kind'),e.get('name'))
        for e in self.events:
            k=e['kind']
            if k=='pause_request':requests[key(e)].append(e)
            elif k=='pause_response':
                xs=requests.get(key(e),[])
                if len(xs)!=1:
                    self.note(e,'pause_request_unknown','no unique exact pause request (checkpoint retry or trace omission possible)',xs);continue
                p=xs.pop();pairs_map[e['seq']]=p
                self.edge(p,e,'pause_response',context=e['context'],pause_kind=e['pause_kind'],logical_step=e['step'])
        for e in self.events:
            if e['kind']!='pause_response'or e['seq']not in pairs_map:continue
            p=pairs_map[e['seq']]
            if e['pause_kind']=='spawn':
                child=scalar(e.get('value'),'i64');group=first_arg(p);reg=self.registration.get(child);act=self.activation.get(child)
                if child is None or group is None or not reg or not act or child in self.ambiguous_contexts or reg.get('group')!=group or not(p['seq']<act['seq']<reg['seq']<e['seq']):
                    self.note(e,'spawn_link_unknown','no exact registered child task ID/group response');continue
                self.edge(p,act,'spawn_activation',child_task=child,group=group)
                self.edge(reg,e,'spawn_registration_response',child_task=child,group=group,owner_task=reg.get('parent_task'))
            elif e['pause_kind']=='join':
                group=first_arg(p);out=e.get('value',{})
                if group is None or out.get('kind')!='list':
                    self.note(e,'join_members_unknown','join group or response members unavailable');continue
                ids=[]
                for v in out.get('prefix',[]):
                    child=scalar(field(v,'context'),'i64')
                    if child is not None:ids.append(child)
                if len(ids)!=len(set(ids)):self.note(e,'join_members_unknown','duplicate projected member IDs');continue
                if len(ids)!=out.get('length'):self.note(e,'join_members_omitted','only explicit observed response member IDs admitted; other members unknown')
                for child in ids:
                    reg=self.registration.get(child);end=self.terminal.get(child)
                    if reg and end and reg.get('group')==group and child not in self.ambiguous_contexts and reg['seq']<end['seq']<e['seq']:
                        self.edge(end,e,'join_terminal_dependency',group=group,member_task=child,registration=self.occurrence(reg),terminal_status=end.get('status'))
                    else:self.note(e,'join_member_unknown','response member lacks exact matching observed registration/terminal', [z for z in (reg,end)if z])
    def message_key(self,e,source=False):
        kind=e['kind'];t=e.get('virtual_time')
        if source:
            if kind=='simulated_input_requested':
                delay=exact_int(e.get('delay'));due=t+delay if type(t)is int and delay is not None else None
            else:due=t if type(t)is int else None
        else:due=exact_int(e.get('due'))
        if due is None or type(e.get('target_context'))is not int or not isinstance(e.get('event'),str):return None
        # Route and actual due are not a cause by themselves. Full typed
        # value witness and unique unmatched producer are required below.
        return(e['target_context'],e['event'],due)
    def events_transfer(self):
        # New actual queue identities never fall back to payload/timestamp
        # matching, even when their enqueue or delivery record was omitted.
        if any('event_id' in e for e in self.events):
            self.events_transfer_by_id()
            return
        sends=defaultdict(list);sends_exact=defaultdict(list);sends_incomplete=defaultdict(list);timers=defaultdict(list);cancels=defaultdict(list)
        used=set();taint=set();used_timers=set();taint_timers=set();used_cancel=set();taint_cancel=set()
        buffered=defaultdict(list);buffered_exact=defaultdict(list);buffered_incomplete=defaultdict(list);used_buffer=set();taint_buffer=set()
        current=None;segment=[]
        def unique(e,candidates,used_,taint_,bucket,kind,require_payload=False):
            if self.prefix<e['seq'] or bucket in taint_:
                self.note(e,kind+'_unknown','missing prefix or earlier ambiguous producer',candidates[:16]);taint_.add(bucket);return None
            candidates=[c for c in candidates if c['seq']<e['seq'] and c['seq']not in used_]
            # Missing prefix rows could hide a different producer; do not
            # infer from later timestamps or use a duplicate as unique.
            if len(candidates)!=1 or (require_payload and (not value_complete(candidates[0].get('value'))or not value_complete(e.get('value'))or canon(candidates[0]['value'])!=canon(e['value']))):
                self.note(e,kind+'_unknown','no unique complete observed origin (duplicate, incomplete outline, or trace gap)',candidates);taint_.add(bucket);return None
            a=candidates[0];used_.add(a['seq']);self.edge(a,e,kind,target_context=e.get('target_context'),event=e.get('event'),due=e.get('due'),
                basis='unique complete prior producer with matching actual route and scheduler semantics',**({'typed_value_outline_sha256':sha(canon(e['value']))}if require_payload else {}))
            return a
        for e in self.events:
            kind=e['kind']
            if kind in ('simulated_input_requested','event_emitted'):
                k=self.message_key(e,True)
                if k is not None:
                    sends[k].append(e)
                    if value_complete(e.get('value')):sends_exact[(k,sha(canon(e['value'])))].append(e)
                    else:sends_incomplete[k].append(e)
            if kind=='simulated_cancel_scheduled' and type(e.get('virtual_time'))is int and type(e.get('delay'))is int:
                cancels[(e.get('target_context'),e['virtual_time']+e['delay'])].append(e)
            if kind=='pause_request' and e.get('pause_kind')=='wait' and type(e.get('virtual_time'))is int:
                ttl=first_arg(e)
                if ttl is not None and ttl>=0:timers[(e['context'],e.get('name'),e['virtual_time']+ttl)].append(e)
            if kind=='scheduled_event_dequeued':
                if current is not None:self.note(current,'disposition_not_observed','no matching scheduler handler disposition before next dequeue')
                current=e;segment=[]
                ek=e.get('event_kind')
                if ek=='message':
                    k=self.message_key(e);xs=sends.get(k,[])[:16]
                    # Distinct complete payloads can disambiguate same route;
                    # incomplete outlines remain possible candidates.
                    if k not in taint and value_complete(e.get('value')):
                        xs=sends_exact.get((k,sha(canon(e['value']))),[])+sends_incomplete.get(k,[])
                    # An earlier incomplete/ambiguous dequeue may have used
                    # ANY matching route producer, not just its truncated
                    # payload. Taint the whole route rather than guessing
                    # identity for a later dequeue on that route.
                    unique(e,xs,used,taint,k,'message_origin',True)
                elif ek=='timeout':
                    k=(e.get('target_context'),e.get('event'),e.get('due'));unique(e,timers.get(k,[]),used_timers,taint_timers,k,'wait_timeout_origin')
                elif ek=='cancel':
                    k=(e.get('target_context'),e.get('due'));unique(e,cancels.get(k,[]),used_cancel,taint_cancel,k,'cancel_origin')
                continue
            if kind=='scheduled_event_disposition':
                if current is None or any(current.get(k)!=e.get(k)for k in ('target_context','event','due'))or self.prefix<e['seq']:
                    self.note(e,'disposition_unknown','no exact contiguous scheduler dequeue-handler record');current=None;segment=[];continue
                q=current;current=None
                self.edge(q,e,'event_handler_disposition',status=e['status'],target_context=e['target_context'],event_kind=q['event_kind'])
                status=e['status']
                if status in ('message_response','timeout_response'):
                    xs=[z for z in segment if z['kind']=='pause_response' and z.get('context')==q['target_context'] and z.get('pause_kind')=='wait' and z.get('name')==q['event']]
                    wanted='event' if status=='message_response' else 'timeout'
                    xs=[z for z in xs if scalar(field(z.get('value'),'status'),'text')==wanted]
                    if status=='message_response':
                        xs=[z for z in xs if value_complete(field(z.get('value'),'value')) and value_complete(q.get('value')) and canon(field(z['value'],'value'))==canon(q['value'])]
                    if len(xs)==1:
                        self.edge(q,xs[0],'event_resume',target_context=q['target_context'],event=q['event'],status=wanted)
                        self.edge(xs[0],e,'response_disposition',status=status)
                    else:self.note(e,'event_resume_unknown','no unique actual matching wait response and complete payload',xs)
                elif status=='cancelled':
                    xs=[z for z in segment if z['kind']=='task_terminal'and z.get('task_context')==q['target_context']and z.get('status')in ('cancelled','timed_out')]
                    if len(xs)==1:self.edge(q,xs[0],'cancel_terminal',task_context=q['target_context'],actual_status=xs[0]['status'])
                    else:self.note(e,'cancel_target_unknown','descendant or owner cancellation needs actual cause/membership IDs',xs)
                elif status=='buffered':
                    k=(q['target_context'],q['event']);buffered[k].append((q,e))
                    if value_complete(q.get('value')):buffered_exact[(k,sha(canon(q['value'])))].append((q,e))
                    else:buffered_incomplete[k].append((q,e))
                segment=[];continue
            if current is not None:segment.append(e)
            if kind=='buffered_event_observed':
                k=(e.get('context'),e.get('event'));xs=[]
                candidates=buffered.get(k,[])[:16]
                if k not in taint_buffer and value_complete(e.get('value')):
                    candidates=buffered_exact.get((k,sha(canon(e['value']))),[])+buffered_incomplete.get(k,[])
                for q,d in candidates:
                    if d['seq'] not in used_buffer and (not value_complete(q.get('value'))or not value_complete(e.get('value'))or canon(q['value'])==canon(e['value'])):xs.append((q,d))
                if self.prefix>=e['seq'] and k not in taint_buffer and len(xs)==1 and value_complete(xs[0][0].get('value')) and value_complete(e.get('value')):
                    used_buffer.add(xs[0][1]['seq']);self.edge(xs[0][1],e,'buffered_message_consumed',target_context=k[0],event=k[1],typed_value_outline_sha256=sha(canon(e['value'])))
                else:self.note(e,'buffer_consume_unknown','no unique completed buffered message',[d for _,d in xs]);taint_buffer.add(k)
        if current:self.note(current,'disposition_not_observed','trace ended before handler disposition')
    def events_transfer_by_id(self):
        # Identity is issued by the same actual scheduler queue, not derived
        # from a Value outline, virtual time, or host-side occurrence index.
        origin_kinds={'simulated_input_requested':'message','event_emitted':'message',
                      'wait_timeout_scheduled':'timeout','simulated_cancel_scheduled':'cancel',
                      'expiry_scheduled':'expire'}
        role_kinds={'scheduled_event_enqueued':'enqueue','scheduled_event_dequeued':'dequeue',
                    'scheduled_event_disposition':'disposition','buffered_event_observed':'consume',
                    'event_resume_requested':'resume','event_resume_outcome':'outcome'}
        buckets=defaultdict(dict);ambiguous=set()
        for e in self.events:
            k=e['kind'];role='origin' if k in origin_kinds else role_kinds.get(k)
            if role is None:continue
            if 'event_id' not in e:
                self.note(e,'event_id_missing','no actual queue identity; no route/payload fallback')
                continue
            ident=e['event_id'];need(type(ident)is int and 0<=ident<=2**63-1,'invalid actual event identity')
            if role in buckets[ident]:
                ambiguous.add(ident);self.note(e,'event_id_ambiguous','duplicate lifecycle role with same actual event ID',[buckets[ident][role]])
            else:buckets[ident][role]=e
        for ident,rows in buckets.items():
            if ident in ambiguous:continue
            origin,q,d,disp,consume,request,outcome=(rows.get(x) for x in ('origin','enqueue','dequeue','disposition','consume','resume','outcome'))
            basis={'event_id':ident,'basis':'actual_scheduler_queue_sequence'}
            # Check explicit identity fields before inferring any relation.
            # A missing field cannot authorize an alternate producer.
            def consistent(a,b,fields):
                if a is not None and b is not None:
                    need(all(a.get(k)==b.get(k) for k in fields),'same event ID has contradictory route/lifecycle fields')
            consistent(q,d,('event_kind','target_context','due','generation'))
            consistent(d,disp,('event_kind','target_context','due','generation','event'))
            for before,after in ((q,d),(d,disp),(disp,consume),(consume,request),(request,outcome)):
                if before is not None and after is not None:need(before['seq']<after['seq'],'contradictory actual event lifecycle order')
            if request is not None and not request['buffered']:
                for before,after in ((d,request),(outcome,disp)):
                    if before is not None and after is not None:need(before['seq']<after['seq'],'contradictory actual immediate resume order')
            if origin is not None:
                kind=origin_kinds[origin['kind']]
                actual=q or d
                if actual is not None:
                    need(actual['event_kind']==kind and actual['target_context']==origin['target_context'],'event origin differs from actual enqueue route')
                    if kind=='timeout':need(actual['generation']==origin['generation'],'timeout generation differs')
                if d is not None and 'event' in origin:need(d['event']==origin['event'],'same event ID has contradictory event name')
                if d is not None and value_complete(origin.get('value')) and value_complete(d.get('value')):
                    need(canon(origin['value'])==canon(d['value']),'complete message observations differ for same actual ID')
                if q is not None:
                    if origin['kind']=='simulated_input_requested':
                        need(origin['seq']<q['seq'],'event intent occurs after actual enqueue')
                        self.edge(origin,q,'event_enqueue_from_intent',**basis)
                    else:
                        need(q['seq']<origin['seq'],'event receipt occurs before actual enqueue')
                        self.edge(q,origin,'event_enqueue_receipt',**basis)
                if d is not None:need(origin['seq']<d['seq'],'event origin occurs after actual dequeue')
                if d is not None and q is not None:self.edge(origin,d,'event_origin',**basis)
                elif d is not None:self.note(d,'event_enqueue_unknown','actual origin seen but successful enqueue record not retained',[origin])
            elif q is not None:self.note(q,'event_origin_unknown','origin receipt not retained')
            if q is not None and d is not None:self.edge(q,d,'event_dequeued',**basis)
            elif d is not None:self.note(d,'event_enqueue_unknown','successful enqueue record not retained')
            if d is not None and disp is not None:self.edge(d,disp,'event_handler_disposition',status=disp['status'],**basis)
            elif d is not None:self.note(d,'disposition_not_observed','actual handler disposition not retained')
            if consume is not None:
                if d is not None:
                    need(d['event_kind']=='message' and d['target_context']==consume['context'] and d['event']==consume['event'],'buffered consumption differs from actual dequeue route')
                if disp is not None:
                    need(disp['status']=='buffered','non-buffered event cannot have inbox consumption')
                    if d is not None:self.edge(disp,consume,'buffered_message_consumed',**basis)
                else:self.note(consume,'buffer_disposition_unknown','actual buffering disposition not retained')
            if request is not None:
                need(request['target_context']==request['context'] and request['delivery'] in ('message','timeout') and type(request['buffered']) is bool,'invalid actual wait resume route')
                if d is not None:
                    need(d['target_context']==request['context'] and d['event']==request['event'] and d['event_kind']==request['delivery'],'actual wait resumption differs from queued event route')
                    if request['delivery']=='timeout':need(d['generation']==request['generation'],'stale timeout cannot resume wait')
                if request['buffered']:
                    if consume is not None:
                        need(consume['context']==request['context'] and consume['event']==request['event'],'buffered consume/resume context differs')
                        self.edge(consume,request,'event_resume_requested',**basis)
                    else:self.note(request,'buffer_consume_unknown','actual buffered consume row not retained')
                elif d is not None:self.edge(d,request,'event_resume_requested',**basis)
                else:self.note(request,'event_dequeue_unknown','actual triggering dequeue not retained')
                if outcome is not None:
                    consistent(request,outcome,('target_context','context','root_context','program_revision','event','generation','step'))
                    self.edge(request,outcome,'event_resume_outcome',status=outcome['status'],**basis)
                    lane=self.lane(request);seqs=self.lane_seq.get(lane,[])
                    lo,hi=bisect_right(seqs,request['seq']),bisect_left(seqs,outcome['seq'])
                    candidates=[e for e in self.lanes.get(lane,[])[lo:hi] if e['kind']=='pause_response' and e.get('step')==request['step'] and e.get('pause_kind')=='wait' and e.get('name')==request['event']]
                    if len(candidates)==1:
                        response=candidates[0]
                        # The scheduler explicitly invoked resume, not an
                        # inferred equality of partial Map or Sum payloads.
                        expected='event' if request['delivery']=='message' else 'timeout'
                        actual=scalar(field(response.get('value'),'status'),'text')
                        need(actual is None or actual==expected,'actual VM wait response disagrees with scheduler delivery')
                        self.edge(request,response,'event_resume',**basis)
                        self.edge(response,outcome,'response_outcome',status=outcome['status'],**basis)
                    else:self.note(outcome,'vm_response_unknown','no unique actual VM response in exact resume interval',candidates)
                else:self.note(request,'event_resume_outcome_unknown','actual VM resume outcome not retained')
                if disp is not None and not request['buffered']:
                    need(disp['status']==('message_response' if request['delivery']=='message' else 'timeout_response'),'handler disposition contradicts actual wait resumption')
                    if outcome is not None:self.edge(outcome,disp,'response_disposition',**basis)
            elif outcome is not None:self.note(outcome,'event_resume_request_unknown','actual resume request not retained')
            if disp is not None and disp['status']=='cancelled' and d is not None:
                end=self.terminal.get(d['target_context'])
                if end is not None and d['seq']<end['seq']<disp['seq'] and end.get('status') in ('cancelled','timed_out'):
                    self.edge(d,end,'cancel_terminal',**basis)
                else:self.note(disp,'cancel_target_unknown','exact target terminal not retained; descendant cause not inferred')
    def transactions(self):
        if self.mode!='interpreted_scheduler':return
        # One CellStore instance in this actual public virtual scheduler run.
        # Cell/version equality is meaningful only inside this lock/run.
        writers=defaultdict(list);commits=[];attempts=defaultdict(list)
        for e in self.events:
            k=e['kind']
            if k in ('atomic_commit','atomic_conflict','atomic_reject','constraint_attempt_disposition') or k=='constraint_verdict' and e.get('boundary')=='commit':
                x=(e.get('program_revision'),e.get('root_context'),e.get('target_context')if k=='constraint_verdict'else e.get('context'),e.get('atomic_begin_step'),e.get('attempt'))
                if all(type(v)is int and v>=0 for v in x):attempts[x].append(e)
                else:self.note(e,'transaction_attempt_unknown','no exact attempt identity')
            if k=='atomic_commit':
                receipt=e.get('receipt',{})
                if receipt.get('committed')is not True:self.note(e,'commit_unknown','missing actual successful receipt');continue
                commits.append(e)
                for cell,v in receipt.get('writes',{}).get('versions',{}).items():
                    if type(v)is int and v>0:writers[(cell,v)].append(e)
        for e in commits:
            receipt=e['receipt']
            for key,d in [('reads',0),('writes',1)]:
                for cell,v in receipt.get(key,{}).get('versions',{}).items():
                    if type(v)is not int or v-d<=0:continue # initial version0, not an observed commit
                    xs=writers.get((cell,v-d),[])
                    if len(xs)==1 and xs[0]['seq']<e['seq']:
                        self.edge(xs[0],e,'transaction_read_from' if key=='reads'else 'transaction_write_successor',
                                  cell=cell,base_version=v-d,observed_version=v,store_scope='one actual scheduler CellStore in this run')
                    else:self.note(e,'cell_version_origin_unknown','no unique earlier actual commit producing this base version',xs)
        for key,rows in attempts.items():
            verdicts=[e for e in rows if e['kind']=='constraint_verdict'];ends=[e for e in rows if e['kind']in ('atomic_commit','atomic_conflict','atomic_reject')]
            ds=[e for e in rows if e['kind']=='constraint_attempt_disposition']
            if len(ends)>1 or len(ds)>1:
                self.note(rows[-1],'attempt_ambiguous','multiple terminal records for one exact attempt',ends+ds);continue
            end=ends[0]if ends else None;disposition=ds[0]if ds else None
            if end:
                if end['kind']=='atomic_commit'and any(v.get('status')!='passed'for v in verdicts):
                    self.note(end,'guard_commit_contradiction','observed non-passing predicate for same actual published attempt',verdicts);continue
                for v in verdicts:self.edge(v,end,'attempt_verdict_before_resolution',attempt=key[-1],atomic_begin_step=key[-2],verdict=v.get('status'),actual_resolution=end['kind'])
                if disposition:
                    expected={'atomic_commit':'committed','atomic_conflict':'conflict','atomic_reject':'rejected'}[end['kind']]
                    if disposition.get('disposition')==expected:self.edge(end,disposition,'attempt_resolution_disposition',attempt=key[-1],disposition=expected,atomic_begin_step=key[-2])
                    else:self.note(disposition,'attempt_disposition_mismatch','actual terminal record does not match guard disposition',[end])
                if end['kind']=='atomic_conflict':
                    self.note(end,'conflict_writer_unknown','generic version-or-lock conflict; no specific invalidated CellID/version/lock occurrence recorded')
                    later=attempts.get((*key[:-1],key[-1]+1),[])
                    if later:self.edge(end,later[0],'transaction_retry',atomic_begin_step=key[-2],previous_attempt=key[-1],next_attempt=key[-1]+1)
            elif disposition and disposition.get('disposition')=='aborted':
                for v in verdicts:self.edge(v,disposition,'attempt_aborted',attempt=key[-1],atomic_begin_step=key[-2],verdict=v.get('status'))
            elif verdicts:self.note(verdicts[-1],'attempt_resolution_unknown','provisional verdict without observed actual resolution')
    def report(self):
        self.local();self.pauses();self.events_transfer();self.transactions()
        fields=('kind','seq','definition','pc','path','context','root_context','task_context','tree_context','program_revision','step','virtual_time','status','disposition','event_id')
        nodes=[{'id':self.occurrence(e),**{k:e[k]for k in fields if k in e},**({k:e[k] for k in ('target_context','event','event_kind','due','generation','delivery','buffered') if k in e} if 'event_id' in e else {})}for e in self.events]
        return {'schema':'bind.actual-causal-evidence-v1','scope':'observed_happens_before_only_no_total_order_or_independence_inference',
                'run_id':self.run,'occurrence_identity_scope':'content_addressed_trace_artifact_not_global_physical_execution_id',
                'journal_raw_sha256':self.raw_sha,'source_lock':self.lock,'actual_mode':self.mode,
                'trace_event_stream_complete':self.t['event_stream_complete'],'trace_total_events':self.t['total_events'],'omitted_events':self.t['omitted_events'],
                'observed_contiguous_prefix':self.prefix,'occurrences':nodes,'edges':self.edges,'unknown_links':self.unknown,
                'unlisted_unknown_links':self.unlisted_unknown,'provenance':'derivation from caller-pinned existing local actual trace artifact, not a runtime signature or live authority',
                'negative_scope':'no path in either direction means unknown; never proves independent, unordered, absent or impossible'}
def reach(graph,from_seq,to_seq):
    nodes={n['id']:n for n in graph['occurrences']};by={n['seq']:n['id']for n in nodes.values()}
    if from_seq not in by or to_seq not in by:
        return {'status':'unknown','from':by.get(from_seq),'to':by.get(to_seq),'from_seq':from_seq,'to_seq':to_seq,
                'reason':'one or both requested occurrences not retained; no causal or absence inference'}
    a,b=by[from_seq],by[to_seq];adj=defaultdict(list)
    for edge in graph['edges']:
        need(edge['from']in nodes and edge['to']in nodes and nodes[edge['from']]['seq']<nodes[edge['to']]['seq'],'invalid causal DAG edge')
        adj[edge['from']].append(edge)
    def path(x,y):
        todo=deque([x]);prev={x:None}
        while todo:
            node=todo.popleft()
            if node==y:
                out=[]
                while prev[node]:
                    e=prev[node];out.append(e);node=e['from']
                return list(reversed(out))
            for e in adj[node]:
                if e['to']not in prev:prev[e['to']]=e;todo.append(e['to'])
        return None
    if a==b:return {'status':'same_occurrence','from':a,'to':b}
    p=path(a,b)
    if p is not None:return {'status':'observed_happens_before','from':a,'to':b,'witness':p}
    p=path(b,a)
    if p is not None:return {'status':'observed_reverse','from':a,'to':b,'witness':p}
    return {'status':'unknown','from':a,'to':b,'reason':'no justified path either direction; not proof of independence'}
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    d=sub.add_parser('derive');d.add_argument('--journal',required=True);d.add_argument('--journal-sha256',required=True);d.add_argument('--core-sha256',required=True);d.add_argument('--output',required=True)
    q=sub.add_parser('query');q.add_argument('--evidence',required=True);q.add_argument('--evidence-sha256',required=True);q.add_argument('--from-seq',required=True,type=int);q.add_argument('--to-seq',required=True,type=int)
    a=p.parse_args()
    try:
        if a.cmd=='derive':
            graph=Evidence(read_checked(a.journal,a.journal_sha256),a.journal_sha256,a.core_sha256).report();write(a.output,graph)
            print(json.dumps({'ok':True,'occurrences':len(graph['occurrences']),'edges':len(graph['edges']),'explicit_unknown_links':len(graph['unknown_links']),'output':a.output}))
        else:
            g=read_checked(a.evidence,a.evidence_sha256);need(g['schema']=='bind.actual-causal-evidence-v1','wrong evidence schema')
            print(json.dumps(reach(g,a.from_seq,a.to_seq),ensure_ascii=False))
        return 0
    except (KeyError,ValueError,TypeError,OSError)as e:print(json.dumps({'ok':False,'code':'E_CAUSAL_EVIDENCE','message':str(e)}));return 1
if __name__=='__main__':sys.exit(main())
