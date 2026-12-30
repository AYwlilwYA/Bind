"""Create an exact local lock from declared semantic references; never fetch or grant."""
from collections import deque
import json, os, subprocess, sys, tempfile
from pathlib import Path
import library_lock as L
from experiments.object_view import EXPR, STMT, RULES

# Reuse the ordinary semantic vocabulary; extend it with the current admitted
# constructors. Literal constants and display names are not dependencies.
EX = {**EXPR, 'attempt': {'value':'expr'}, 'variant':{'type':'type','value':'expr'},
      'const_float':{'type':'type'}, 'float_binary':{'args':'expr_list'},
      'float_compare':{'args':'expr_list'}, 'cast_numeric':{'value':'expr','to':'type'}}
ST = {**STMT, 'match':{'value':'expr','cases':'case_map'}, 'break':{}, 'continue':{}}
RU = {**RULES, 'case':{'body':'block'},
      'type':{**RULES['type'],'map':'type','sum':'type_map'}}
MAX_DEPTH = 128
MAX_SITES = 10000

def need(ok, msg): L.need(ok, msg)
def sites(pkg):
    def walk(x, kind, path, depth=0):
        need(depth <= MAX_DEPTH, 'semantic reference depth exceeded')
        if kind in ('block','expr_list','edges'):
            need(isinstance(x,list),'expected semantic sequence at '+str(path))
            for i,y in enumerate(x):
                yield from walk(y,{'block':'stmt','expr_list':'expr','edges':'edge'}[kind],path+[i],depth+1)
            return
        if kind in ('expr_map','type_map','case_map'):
            need(isinstance(x,dict),'expected semantic map at '+str(path))
            for i,y in sorted(x.items()):
                yield from walk(y,{'expr_map':'expr','type_map':'type','case_map':'case'}[kind],path+[i],depth+1)
            return
        if kind=='type' and isinstance(x,str): return
        need(isinstance(x,dict),'expected semantic object at '+str(path))
        if kind in ('expr','stmt'):
            op=x.get('op')
            table=EX if kind=='expr' else ST
            need(op in table, 'unsupported dependency traversal operation '+str(op)+' at '+str(path))
            if kind=='stmt' and op in ('break','continue'):
                need(set(x)=={'op'}, 'invalid loop-control statement at '+str(path))
            rule=table[op]
        else:
            op=None;rule=RU[kind]
        if (kind=='expr' and op in ('call','closure')) or (kind=='stmt' and op=='spawn') or (kind=='closure_type' and 'target' in x):
            t=x.get('target')
            if not isinstance(t,str):
                need(isinstance(t,dict) and set(t)=={'package','version','def'} and isinstance(t['def'],str) and t['def'],
                     'invalid static reference at '+str(path))
                yield (L.coord(t['package'],t['version']),path+['target'],t['def'])
        for k,t in rule.items():
            if k in x and not (kind=='stmt' and op=='bind' and k=='value' and x[k] is None):
                yield from walk(x[k],t,path+[k],depth+1)
    def block(b,prefix):
        need(isinstance(b,dict),'invalid package or module')
        # The generator admits ordinary bundle sections; an unsupported
        # package section is explicitly rejected, not presumed dependency-free.
        allowed={'id','version','exports','defs','imports','modules'}
        need(set(b)<=allowed,'unsupported package section at '+str(prefix)+': '+str(sorted(set(b)-allowed)))
        for sec in ('defs','imports'):
            d=b.get(sec,{})
            need(isinstance(d,dict),'invalid definition section')
            for name,node in sorted(d.items()):
                yield from walk(node,'definition',prefix+[sec,name])
    yield from block(pkg,[])
    modules=pkg.get('modules',{})
    need(isinstance(modules,dict),'invalid modules')
    for module,b in sorted(modules.items()):
        yield from block(b,['modules',module])

def discover(app, root):
    appkey=L.package_coordinate(app)
    todo=deque([(appkey,app)])
    seen={appkey}; rows=[]; refs=[]; total=len(L.canonical(app))
    # The first path is a deterministic witness, not a dependency priority.
    parent={appkey:None}
    def chain(owner):
        result=[]
        while owner is not None:
            result.append('@'.join(owner));owner=parent[owner]
        return list(reversed(result))
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        while todo:
            owner,pkg=todo.popleft()
            for dest,path,definition in sites(pkg):
                need(len(refs)<MAX_SITES,'dependency reference limit exceeded')
                refs.append({'from':'@'.join(owner),'to':'@'.join(dest),'def':definition,'locator':path})
                if dest in seen: continue
                need(len(rows)<L.MAX_PACKAGES,'dependency package limit exceeded')
                try:
                    loaded=L.read_package(fd,*dest)
                except (OSError,ValueError) as e:
                    raise L.LibraryError('cannot resolve '+' -> '.join(chain(owner)+['@'.join(dest)])+
                                         ' at '+str(path)+': '+str(e)) from e
                total+=len(L.canonical(loaded));need(total<=L.MAX_BYTES,'combined package bytes exceed limit')
                rows.append({'id':dest[0],'version':dest[1],'sha256':L.digest(loaded)})
                seen.add(dest);parent[dest]=owner;todo.append((dest,loaded))
    finally:os.close(fd)
    rows.sort(key=lambda x:(x['id'],x['version']))
    lock={'schema':'bind-library-lock-v1','packages':rows}
    L.validate_lock(lock)
    return lock,refs

def register(subs):
    p=subs.add_parser('package-lock',help='derive exact local lock and check selected application entry')
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--package-entry',required=True)
    p.add_argument('--library-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--core',type=Path)
    p.add_argument('--core-sha256')

def invoke(a, read_json, cli):
    # No lock published on missing dependency, bad checked source, stale hash,
    # or attempted overwrite. Actual normal check uses the generated lock.
    need(not os.path.lexists(a.output),'output lock already exists')
    need(bool(a.core)==bool(a.core_sha256),'explicit alternate core requires its exact SHA')
    app=read_json(a.package)
    lock,refs=discover(app,a.library_dir)
    with tempfile.TemporaryDirectory(prefix='bind-lock-') as t:
        f=Path(t)/'derived.lock.json';f.write_bytes(L.canonical(lock)+b'\n')
        # Check snapshots the same app bytes, not a later reread of its path.
        appfile=Path(t)/'app.json';appfile.write_bytes(L.canonical(app)+b'\n')
        cmd=[sys.executable,str(cli),'check','--package',str(appfile),'--package-entry',a.package_entry,
             '--library-lock',str(f),'--library-dir',str(a.library_dir)]
        if a.core:cmd+=['--core',str(a.core),'--core-sha256',a.core_sha256]
        try:p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        except subprocess.TimeoutExpired as e:raise L.LibraryError('selected entry check timed out') from e
        try:r=L.parse(p.stdout)
        except ValueError:raise L.LibraryError('selected entry checker did not return JSON')
        if p.returncode or not r.get('ok'):
            error=L.LibraryError('selected entry check failed: '+str(r.get('error',r.get('code','unknown'))))
            error.evidence={'checker':r};raise error
        evidence=r.get('library_input',{})
        need(evidence.get('lock_sha256')==L.digest(lock) and evidence.get('application_sha256')==L.digest(app),
             'checked lock/application evidence differs')
    # Exclusive publication; no silent replacement or automatic upgrade.
    with a.output.open('xb') as f:f.write(L.canonical(lock)+b'\n')
    return {'ok':True,'schema':'bind-package-lock-result-v1','lock':lock,'reference_sites':refs,
            'application_sha256':L.digest(app),'lock_sha256':L.digest(lock),
            'checked_library_input':evidence,'selected_entry_checked':a.package_entry,
            'business_approval':False,'runtime_execution':False},0
