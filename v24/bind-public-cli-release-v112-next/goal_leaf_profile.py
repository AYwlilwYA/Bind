"""Explicit independently approved runtime observation profile.
The unchanged GoalStore/HMAC/CAS validates and signs the exact extended
document. This adapter only admits additional observation locators and
strict causal-before requirements. No program or runtime grants approval.
"""
from __future__ import annotations
import copy
from experiments.object_view import Error,need

PROFILE='bind.runtime-leaf-selector-v1'
IDENTITY_PROFILE='bind.actual-causal-selector-v1'
IDENTITY_RELATIONS={'same_event','same_attempt'}
ENV_KEYS={'scheduler','cells','post','cancel','budget','quantum','max_frames','max_turns','until'}
def id_(x):return type(x)is str and 0<len(x.encode('utf8'))<=512 and '\0' not in x
def valid_path(p):
    return type(p)is list and len(p)<=16 and all(id_(x) or type(x)is int and 0<=x<1<<31 for x in p)

def selector(channel):
    s=channel.get('runtime_leaf')
    if s is None:return None
    need(type(s)is dict and s.get('schema') in (PROFILE,IDENTITY_PROFILE) and id_(s.get('def_id')),'E_SCHEMA','invalid explicit runtime leaf selector')
    k=s.get('kind')
    if s['schema']==IDENTITY_PROFILE:
        fields={'event_emit':{'event'},'event_receive':{'event','target_local_id'},
                'commit_verdict':{'atomic','constraint_id','constraint_revision'},
                'atomic_publication':{'atomic','constraint_id','constraint_revision'}}.get(k)
        need(fields is not None and set(s)=={'schema','kind','def_id'}|fields,'E_SCHEMA','invalid actual identity selector')
        need(channel.get('endpoint') is None and channel.get('path')==['runtime',channel['id']] and channel.get('cardinality') in ('one','sequence') and 'match_by' not in channel and not channel.get('open_channel',False),'E_SCHEMA','identity selector requires its own closed runtime channel')
        for f in fields:
            if f=='constraint_revision':need(type(s[f])is int and s[f]>0,'E_SCHEMA','invalid exact constraint revision')
            else:need(id_(s[f]),'E_SCHEMA','invalid stable selector field')
        return s
    base={'schema','kind','def_id','value_path'}
    extra={'port_id'}if k=='activation_input'else {'exit'}if k=='return_value'else {'source_path'}if k=='branch_condition'else None
    need(extra is not None and set(s)==base|extra and valid_path(s['value_path']),'E_SCHEMA','unsupported or malformed explicit leaf selector')
    need(channel.get('path')==['runtime',channel['id']] and channel.get('cardinality') in ('one','sequence'),
         'E_SCHEMA','runtime leaves occupy unique explicit channel namespace')
    # Ordinals are per selected trace channel only, never a guessed global
    # role. A different profile would be needed for identity-based repeated
    # stream matching.
    need('match_by' not in channel and not channel.get('open_channel',False),'E_SCHEMA','runtime leaf profile uses explicit finite ordered channel observations')
    if k=='activation_input':
        need(id_(s['port_id']) and channel.get('endpoint')=={'def_id':s['def_id'],'kind':'input_port','port_id':s['port_id']},'E_SCHEMA','input leaf must match exact stable endpoint')
    elif k=='return_value':
        need(id_(s['exit']) and channel.get('endpoint')=={'def_id':s['def_id'],'kind':'return','exit':s['exit']},'E_SCHEMA','return leaf must match exact declared exit')
    else:
        need(channel.get('endpoint') is None and id_(s['source_path']) and s['source_path'].startswith('$/defs/') and not s['value_path'],
             'E_SCHEMA','branch leaf uses explicit revision-relative checked source path and Bool, not guessed stable operation ID')
    return s

def has_profile(doc):
    return any('runtime_leaf'in ch for ch in doc.get('channels',[])) or any(e.get('kind')=='causal_before'for e in doc.get('edges',[]))or any(e.get('kind')=='causal_before'for case in doc.get('cases',[])for e in case.get('edges',[]))

def identity_profile(doc):
    return any((ch.get('runtime_leaf')or{}).get('schema')==IDENTITY_PROFILE for ch in doc.get('channels',[]))
def validate_environment(env):
    need(type(env)is dict and set(env)==ENV_KEYS and env['scheduler'] is True and type(env['cells'])is dict and type(env['post'])is list and type(env['cancel'])is list,'E_SCHEMA','exact virtual scheduler environment required')
    need(all(type(env[k])is int and 0<env[k]<=2**63-1 for k in ('budget','quantum','max_frames','max_turns')),'E_SCHEMA','invalid virtual scenario limits')
    need(env['until']is None or type(env['until'])is int and 0<=env['until']<=2**63-1,'E_SCHEMA','invalid virtual horizon')

def validate_common(doc):
    # Actual target/draft input remains exact bytes. Only a separate copy is
    # sanitized for original schema validator's non-semantic structural check.
    need(isinstance(doc,dict) and isinstance(doc.get('channels'),list) and isinstance(doc.get('cases'),list),'E_SCHEMA','runtime goal channel/case tables required')
    need(len(doc['channels'])<=128,'E_RESOURCE','runtime leaf-channel admission bound (128)')
    for ch in doc['channels']:
        need(isinstance(ch,dict),'E_SCHEMA','runtime channel object required')
        s=selector(ch)
        if not s:need(not(ch.get('path')or []) or ch['path'][0]!='runtime','E_SCHEMA','runtime namespace requires explicit approved runtime leaf selector')
    for case in doc['cases']:
        need(isinstance(case,dict) and isinstance(case.get('observations'),dict) and isinstance(case.get('edges'),list),'E_SCHEMA','runtime goal case observations/edges required')
        need(set(case['observations'])=={c['id']for c in doc['channels']},'E_SCHEMA','concrete runtime-goal case must specify every declared channel; role-only goal may have no cases')
        need(all(isinstance(xs,list)for xs in case['observations'].values()),'E_SCHEMA','runtime case occurrence lists required')
        need(sum(len(xs)for xs in case['observations'].values())<=4096 and len(case['edges'])<=1024,'E_RESOURCE','runtime target value/relation admission bound')
        extended=identity_profile(doc)
        if extended:validate_environment(case.get('virtual_environment'))
        else:need('virtual_environment' not in case,'E_SCHEMA','virtual environment requires explicit actual identity selector')
        channels={c['id']:selector(c) for c in doc['channels']}
        occ={o['id']:cid for cid,xs in case['observations'].items() for o in xs}
        for e in case['edges']:
            if e.get('kind') not in IDENTITY_RELATIONS:continue
            need(extended and e.get('from') in occ and e.get('to') in occ,'E_SCHEMA','identity relation needs actual occurrence selectors')
            a,b=channels[occ[e['from']]],channels[occ[e['to']]]
            need(a and b and a['schema']==b['schema']==IDENTITY_PROFILE,'E_SCHEMA','identity relation requires explicit actual identity selectors')
            if e['kind']=='same_event':need((a['kind'],b['kind'])==('event_emit','event_receive') and a['event']==b['event'],'E_SCHEMA','same_event requires matching declared emit/receive event roles')
            else:need((a['kind'],b['kind'])==('commit_verdict','atomic_publication') and all(a[k]==b[k]for k in ('def_id','atomic','constraint_id','constraint_revision')),'E_SCHEMA','same_attempt requires exact guard and publication of same checked region')
    return doc

def install(original_validate):
    def validate(doc):
        validate_common(doc)
        sanitized=copy.deepcopy(doc)
        for c in sanitized['channels']:c.pop('runtime_leaf',None)
        for e in sanitized['edges']:
            if e['kind']=='causal_before':e['kind']='observed_order'
        for case in sanitized['cases']:
            case.pop('virtual_environment',None)
            for e in case['edges']:
                if e['kind']=='causal_before' or e['kind'] in IDENTITY_RELATIONS:e['kind']='observed_order'
        original_validate(sanitized)
        # Original authority persists/approves ORIGINAL doc; strict causal
        # meaning is not converted. Only validation of shape uses the copy.
        return doc
    return validate


def display_view(doc):
    """Only human text/DOT projection. Underlying approved object never
    changes. Mark revision-relative branch selectors as explicit checked
    observation locations rather than falsely calling them external."""
    out=copy.deepcopy(doc)
    for c in out['channels']:
        s=c.get('runtime_leaf')
        if s and s['kind']=='branch_condition':
            c['endpoint']={'def_id':s['def_id'],'kind':'branch_condition','port_id':s['source_path']+' (revision-relative checked branch)'}
    return out
