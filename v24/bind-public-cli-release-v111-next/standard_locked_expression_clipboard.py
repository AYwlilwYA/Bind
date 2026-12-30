"""Derived clipboard for ordinary locked graph expressions, no new authority."""
import copy,hashlib
from pathlib import Path
from flat_profile import need, pin, sha, canon, at
import standard_locked_project as locked
_control=Path(__file__).resolve().parent/'standard_control_clipboard_project.py'
need(_control.is_file() and not _control.is_symlink() and hashlib.sha256(_control.read_bytes()).hexdigest()=='2b19ae194a1acba0bdc0da963832dd9e3a95c2fd89babba6c2d441f800f5e07e','E_ENGINE','exact existing control clipboard constructor differs')
import standard_control_clipboard_project as clip
import standard_direct_large as base

SCHEMA='bind-locked-expression-clipboard-v1'
MAX_BYTES=131072

def scope(ws,s):
    need(ws.c.get('edit_profile')==locked.PROFILE,'E_SCOPE','exact ordinary fixed-lock Project only')
    version=ws.c.get('definition_clone_editor_sha256')
    if version is None:need(type(ws.impl.profile) is locked.LockedDirectProfile,'E_SCOPE','exact original ordinary fixed-lock Project only')
    else:
        import standard_locked_definition_clone_project as lc
        if version=='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29':
            import standard_locked_definition_move_project as lm
            need(type(ws.impl.profile) is lm.Profile and ws.impl.engine.pins.get('locked_definition_move_editor')==version and ws.impl.engine.pins.get('locked_definition_clone_editor')==lm.PREVIOUS_SHA and ws.impl.engine.pins.get('definition_clone_editor')==lc.CLONE_SHA,'E_SCOPE','exact verified locked relocation editor only')
        else:need(type(ws.impl.profile) is lc.Profile and ws.impl.engine.pins.get('locked_definition_clone_editor')==version and ws.impl.engine.pins.get('definition_clone_editor')==lc.CLONE_SHA,'E_SCOPE','exact verified locked clone authoring version only')
    need(not s['source']['role_scope'] and not s['source']['types'],'E_SCOPE','ordinary role-free graph only')
    g=s['gate'];c=g['checked'];proof=s['relation_report']['library_lock_provenance']
    need(g['status']=='tested' and c.get('independent_transport_verified') is True and c.get('effect_mask')==0
         and c.get('may_pause') is False and c.get('requires_atomic') is False,'E_SCOPE','accepted independently checked pure graph only')
    return proof

def app_owner(proof,f):
    a=proof['app']
    need(f.split('::',1)[0]==a['id']+'@'+a['version'],'E_SCOPE','clipboard selection and destination must be in the application package')

def linked(ws,s,t,extra=()):
    engine=ws.impl.profile.engine
    tr=engine.call(engine.lower(s['source']),s['revision'],'translate')
    need(tr.get('checked_ir_sha256')==s['gate']['checked']['checked_ir_sha256'] and sha(tr['ir'])==tr['checked_ir_sha256'],
         'E_PIN','actual linked checked IR differs from original accepted Gate')
    defs={z['id']for z in tr['ir']['functions']}
    need({t['source_definition_id'],*(z['definition_id']for z in t['static_targets']),*extra}<=defs,
         'E_SCOPE','source, destination and exact static targets must really be linked in original checked graph')

def template(ws,s,node_id):
    proof=scope(ws,s)
    t=clip.copy_template(s,{'kind':'expression','node_id':node_id})
    app_owner(proof,t['source_definition_id'])
    need(not t['unknown_external'] and not t['local_bindings'],'E_PENDING','copy source has unresolved local binding; choose an explicitly connected expression')
    need(all(z['kind']=='expr'for z in t['nodes']),'E_SCOPE','ordinary expression subtree only')
    return t

def copy_expression(args,ws,s,p,renderer,publish_files):
    need(args.node_id is not None and args.node_path is None and not args.show_map and args.output is None,'E_INPUT','select one stable expression NodeID and new clipboard file')
    t=template(ws,s,args.node_id);f=t['source_definition_id']
    need(args.definition is None or args.definition==f,'E_NOT_FOUND','NodeID belongs to another definition')
    graph=t['graph'];need(args.expected_node_sha is None or args.expected_node_sha==sha(graph),'E_STALE','selected node fingerprint differs')
    linked(ws,s,t)
    result={'schema':SCHEMA,'template':t,'template_sha256':sha(t)}
    data=canon(result)+b'\n';need(len(data)<=MAX_BYTES,'E_RESOURCE','bounded derived expression clipboard')
    path=args.copy_template_output.absolute();publish_files([(path,data)])
    need(path.read_bytes()==data,'E_OUTPUT','clipboard file differs')
    return {'ok':True,'program':p,'node_id':args.node_id,'definition_id':f,'template_file':str(path),
            'template_sha256':result['template_sha256'],'node_count':len(t['nodes']),
            'external_values':t['external_values'],'static_targets':t['static_targets'],
            'publication':'none','scope':'derived graph template; no approval or permission copied'},0

def plan_paste(args,ws,s,f,old,row,scalar,read_text):
    proof=scope(ws,s);app_owner(proof,f)
    import json
    raw=read_text(args.paste_template,need)
    need(len(raw.encode('utf8'))<=MAX_BYTES,'E_RESOURCE','bounded derived expression clipboard')
    try:doc=json.loads(raw)
    except (ValueError,TypeError):need(False,'E_INPUT','valid clipboard JSON required')
    need(isinstance(doc,dict) and set(doc)=={'schema','template','template_sha256'} and doc['schema']==SCHEMA,
         'E_INPUT','exact derived locked expression clipboard format')
    t=doc['template'];digest=doc['template_sha256']
    need(isinstance(t,dict) and t.get('schema')==clip.SCHEMA and sha(t)==digest and t.get('kind')=='expression',
         'E_STALE','exact expression template required')
    srcpin=t.get('source_program');need(isinstance(srcpin,dict) and set(srcpin)==set(pin(s)) and srcpin.get('store_id')==s['store_id'] and type(srcpin.get('revision'))is int and 1<=srcpin['revision']<=s['revision'],'E_PIN','same exact historical StoreID and ProgramPin only')
    selection=t.get('selection');need(isinstance(selection,dict) and set(selection)=={'kind','node_id'} and selection.get('kind')=='expression' and isinstance(selection.get('node_id'),str),'E_INPUT','exact stable expression selection')
    # Prior template bytes must also be from an actual exact historical accepted snapshot.
    old_s=ws.read(srcpin,historical=True);scope(ws,old_s)
    expect=template(ws,old_s,selection['node_id'])
    need(canon(expect)==canon(t),'E_STALE','clipboard differs from exact historical accepted selection')
    now=clip.verified_template(s,t,digest)
    app_owner(proof,now['source_definition_id'])
    if now['source_definition_id']==f:
        srcpath=next(z['source_path']for z in now['nodes']if not z['relative_path'])
        need(not clip.prefix(srcpath,row['path']) and not clip.prefix(row['path'],srcpath),'E_SCOPE','paste cannot replace any part of original source slice')
    linked(ws,s,now,(f,))
    ds=base.canonical_defs(s);fn=ds[f]
    for a in now['static_targets']:
        dst=a['definition_id'];pkgid,member=dst.split('::',1)
        if pkgid!=f.split('::',1)[0]:
            pkg=next((v for v in s['source']['packages']if v['id']+'@'+v['version']==pkgid),None)
            need(pkg is not None and member in pkg['exports'],'E_SCOPE','original static target must be already exported from destination package')
    ext={z['source_port_id']:z for z in now['external_values']};provided={}
    for pid,kind,value in args.bind or []:
        need(pid in ext and pid not in provided,'E_BIND','bind each exact source external PortID once')
        if kind=='port':
            operand={'op':'ref','id':value}
        else:
            need(kind in ('i64','bool','text'),'E_INPUT','paste uses explicit scalar or destination formal PortID (not old)')
            operand=scalar(kind,value)
        clip.bound_value(fn,ext[pid]['type'],operand);provided[pid]=operand
    need(set(ext)==set(provided),'E_PENDING','explicit binding for every source external PortID')
    val=copy.deepcopy(now['graph'])
    for z in now['nodes']:
        if 'external_port_id' not in z:continue
        rp=z['relative_path'];operand=copy.deepcopy(provided[z['external_port_id']])
        if rp:at(val,rp[:-1])[rp[-1]]=operand
        else:val=operand
    need(len(canon(val))<=8192,'E_RESOURCE','pasted expression exceeds original replacement planner limit')
    return val,{'template_sha256':digest,'template_source_program':srcpin,'verified_source_program':pin(s),
                'source_definition_id':now['source_definition_id'],'source_nodes':now['nodes'],
                'explicit_bindings':[{'source_port_id':p,'value':v}for p,v in provided.items()],
                'static_targets':now['static_targets']}

def verify_preview(s,row,node_id,val,plan,prior):
    oldr=s['relation_report']['identity_registry'];newr=prior['identity_registry']
    need(all(newr['live'].get(i)==z for i,z in oldr['live'].items()) and newr['retired']==oldr['retired'],
         'E_DIFF','old stable NodeID registry changed unexpectedly')
    extra=set(newr['live'])-set(oldr['live'])
    need(extra==set(prior['change']['allocated_node_ids']) and node_id not in extra,'E_DIFF','original planner allocation differs')
    f=row['definition_id'];path=row['path']
    by={tuple(z['path']):i for i,z in newr['live'].items() if z['definition_id']==f and clip.prefix(path,z['path'])}
    mapping=[]
    for z in plan['source_nodes']:
        rp=z['relative_path'];i=by.get(tuple(path+rp));need(i is not None,'E_DIFF','new semantic subtree path missing')
        need((i==node_id and not rp) or (i in extra and rp),'E_DIFF','only selected root identity may be retained')
        mapping.append({'source_node_id':z['source_node_id'],'target_node_id':i,'relative_path':rp,
                        'target_node_sha256':sha(at(val,rp) if rp else val),'retained_destination_root':i==node_id})
    need({m['target_node_id']for m in mapping}==set(by.values())==extra|{node_id},'E_DIFF','exact copied semantic mapping differs')
    return {**plan,'node_mapping':mapping,'scope':'derived preview receipt only; accepted graph has actual new objects, not a second clipboard authority; original Gate and CAS still required'}
