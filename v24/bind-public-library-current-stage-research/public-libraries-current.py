#!/usr/bin/env python3
"""Optional current source-tool library staging (no approval, install or Store).
Use unchanged original public candidate verification, and actual 521/522 planners.
"""
import argparse,ast,hashlib,importlib.util,json,os,pathlib,re,subprocess,sys
P=pathlib.Path
CLI_SHA=frozenset({'0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd','a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'})
PREVIOUS_SHA='70b313f5994bca6ed2689a535b58dc9eff23193f82cf825f315a3ca87f986e13'
PREVIOUS_CATALOG_SHA='95aec5f8f893a936acd7c2822cb8b7d5c6048d8f0b813167aa1e1cba6bffda82'
NEW_COORD='Bind.Text.Literal@1'
NEW_MANIFEST_SHA='1ea04ec84df6831a8a8f991ca3d4acbc0ccba67df59c6c8b3ddab3117f0bcbe8'
FOUNDATION_MANIFEST_SHA='aac977f9e97a03f6c81a41d1eb4c035c6332af6a1ca3be3dbde18ec983edb831'
JSON_VALIDATION_MANIFEST_SHA='72636e05dc166154ab20517acc22d186ec977316892ad407d8e7ef4d0e547c24'
PURE_VALUES_MANIFEST_SHA='17e801209991ae2dba8a44b841d2a141534cc08403e02c716cfd9f391daf6829'
EXTENDED_VALUES_MANIFEST_SHA='5e86e5513796fe2eea128ef417deee81453a2e51d5246972b7515f6b21eceedc'
EXTENDED_UNICODE_MANIFEST_SHA='ba9d0d17df3b0f26a56432b772d031e7de74ad6025ce27e3d73b68da77006780'
EXTENDED_TEXT_MANIFEST_SHA='ea407a407c871524bd99c31ea32902a4f2879ca9431cb391febf7dfd739d7ff5'
EXTENDED_RADIX_MANIFEST_SHA='2a567a5fb4cb820f409bcee28fde64741d02ca328e5b1d0e042f065e94e575ca'
EXTENDED_RADIX26_MANIFEST_SHA='03dd4905556ac84589ee5a3f09e34a4ca3099175231c2cb690340efadf2b108d'
EXTENDED27_MANIFEST_SHA='eefec2d9dc653af036d4f7f38e78aa08701c26809431a84ca2c6af36f94b0205'
OPTIONAL_COORDS=frozenset({'Bind.Decimal.Fixed@3','Bind.JSON.MergePatch@2','Bind.JSON.Pointer@2','Bind.Std.Pure.Values@1',NEW_COORD,'Bind.Path.Portable@1','Bind.Time.Duration@1','Bind.Time.Offset@1','Bind.Time.UTC@1','Bind.JSON.Schema@1','Bind.JSON.Validate@1','Bind.Data.MapPatch@2','Bind.FloatBits@2','Bind.Date@1','Bind.Stats.Integer@1','Bind.Unicode.Scalar@2','Bind.Text.Delimiter@1','Bind.Text.Partition@1','Bind.Int.Radix@1','Bind.Int.ParseRadix@1','Bind.Sequence.UniqueI64@1'})
MAX_MODULES=16
NAME=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,127}\Z')
FILE=re.compile(r'[A-Za-z0-9_.-]{1,128}\.bind\Z')
H=lambda x:hashlib.sha256(x).hexdigest()

def original(repo):
    path=repo/'v24/bind-public-library-stage-research/public-libraries.py'
    if path.resolve()!=path or not path.is_file() or H(path.read_bytes())!=PREVIOUS_SHA:
        raise ValueError('exact unchanged public candidate validator required')
    # Fixed original shipped helper, never import a candidate package.
    # Compile only the already hashed immutable bytes; prevent .pyc creation.
    spec=importlib.util.spec_from_file_location('original_public_library_stage',path)
    m=importlib.util.module_from_spec(spec)
    raw=path.read_bytes()
    if H(raw)!=PREVIOUS_SHA:raise ValueError('original validator changed')
    exec(compile(raw,str(path),'exec'),m.__dict__)
    return m

def drafts(a,o):
    """Copy paths from the literal beginner manifest only, not semantic resolution."""
    source=o.path(a.module_manifest if a.module_manifest else a.text_source)
    rules=o.path(a.rules_text)
    sb=o.capture(source,o.MAX_TEXT); rb=o.capture(rules,o.MAX_TEXT)
    o.need(source!=rules,'E_INPUT','distinct source and rules required')
    if a.text_source:return 'main.bind','--text-source',{source:('main.bind',sb),rules:('rules.bind',rb)}
    tree=ast.parse(sb.decode('utf-8'),mode='exec')
    o.need(1<=len(tree.body)<=MAX_MODULES,'E_RESOURCE','bounded literal multi-module manifest required')
    files={source:('modules.bind',sb),rules:('rules.bind',rb)}
    names=set();basenames={'modules.bind','rules.bind'}
    for item in tree.body:
        o.need(isinstance(item,ast.Expr)and isinstance(item.value,ast.Call),'E_INPUT','literal module declaration required')
        x=item.value
        o.need(isinstance(x.func,ast.Name)and x.func.id=='module'and len(x.args)==2 and not x.keywords and all(isinstance(q,ast.Constant)and type(q.value)is str for q in x.args),'E_INPUT','module(name, local_file.bind) only')
        name,file=(v.value for v in x.args)
        o.need(NAME.fullmatch(name)and name not in names and FILE.fullmatch(file)and file not in basenames,'E_INPUT','distinct module names and ordinary local basenames only')
        p=o.path(source.parent/file)
        o.need(p not in files,'E_INPUT','module source cannot be manifest/rules alias')
        files[p]=(file,o.capture(p,o.MAX_TEXT));names.add(name);basenames.add(file)
    o.need(sum(len(b)for _,b in files.values())<=512*1024,'E_RESOURCE','bounded staged module source bytes')
    return 'modules.bind','--module-manifest',files

def prepare(a,o,repo,m,mb,d,src):
    cli=o.path(a.bind); att=o.path(a.attestation); out=o.path(a.output)
    cb=o.capture(cli,2*1024*1024); ab=o.capture(att,o.MAX_MANIFEST)
    o.need(H(cb) in CLI_SHA and os.access(cli,os.X_OK),'E_ENGINE','exact already prepared public 521 or 522 current external CLI required')
    o.need(o.SHA.fullmatch(a.attestation_sha256)and H(ab)==a.attestation_sha256 and att.name=='attestation.json','E_PIN','exact real local Core attestation')
    base,option,inputs=drafts(a,o)
    forbidden={repo,cli.parent.parent,att.parent.parent}
    for p in (cli,att):
        for parent in p.parents:
            if (parent/'learning.json').is_file()or(parent/'learning-current.json').is_file():forbidden.add(parent)
    o.need(not any(out.is_relative_to(x)for x in forbidden) and not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','fresh output outside repository/learning/Core')
    o.need(all(o.coord(x)for x in a.require_coordinate)and len(set(a.require_coordinate))==len(a.require_coordinate),'E_INPUT','unique exact required coordinates')
    # Every optional coordinate must be explicitly requested, including its declared dependencies.
    chosen={k:b for k,b in src.items()if k not in OPTIONAL_COORDS or k in a.require_coordinate}
    o.need(all(k in chosen for k in a.require_coordinate),'E_INPUT','required coordinate missing from explicit candidates')
    by={r['coordinate']:r for r in d['rows']}
    out.mkdir(mode=0o700);cand=out/'candidates';cand.mkdir()
    protected={m:mb,cli:cb,att:ab}
    for p,(name,b) in inputs.items():
        o.put(out/name,b);protected[p]=b;protected[out/name]=b
    for k,b in chosen.items():
        o.put(cand/(k+'.json'),b);protected[cand/(k+'.json')]=b
    def watch():
        o.need(all(o.capture(p,max(len(b),1))==b for p,b in protected.items()),'E_STALE','staged source or review input changed')
    def plan(tag,lib,lock=None):
        watch();dest=out/('candidate-not-accepted'if lock is None else 'accepted')
        rev=out/('discovery-review.json'if lock is None else 'review.json')
        argv=[str(cli),'project','source-local','plan',option,str(out/base),'--rules-text',str(out/'rules.bind'),'--library-dir',str(lib),'--attestation',str(att),'--attestation-sha256',a.attestation_sha256,'--review',str(rev),'--directory',str(dest),'--package',a.package,'--version',a.version,'--entry',a.entry]
        if lock is not None:argv+=['--library-lock',str(lock)]
        o.put(out/(tag+'.argv.json'),o.C(argv))
        z=subprocess.run(argv,cwd=out,capture_output=True,timeout=240,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        o.need(len(z.stdout)<=1024*1024 and len(z.stderr)<=65536,'E_RESOURCE','bounded actual planner receipt')
        o.put(out/(tag+'.stdout'),z.stdout);o.put(out/(tag+'.stderr'),z.stderr);o.put(out/(tag+'.rc'),str(z.returncode).encode())
        x=o.parse(z.stdout)
        if z.returncode or not x.get('ok'):
            raise o.Refusal(x.get('code','E_PLAN'),x.get('error','original plan refused'),phase=tag,original_code=x.get('code'),business_accepted=False,workspace_created=False)
        o.need(all(x[k]is False for k in ('approval_granted','business_accepted','workspace_created','official_equivalence_claimed','native_admitted')) and x.get('host_granted',False)is False and not dest.exists(),'E_PIN','actual original plan scope differs')
        o.need(H(o.capture(rev,1024*1024))==x['review_sha256'],'E_PIN','actual original review bytes differ')
        watch();return x,rev
    first,_=plan('discovery',cand)
    o.need(first['lock_source']=='generated_from_exact_local_use_closure','E_PIN','original no-lock discovery required')
    lock=first['complete_lock']
    o.need(type(lock)is dict and set(lock)=={'schema','packages'} and lock['schema']=='bind-library-lock-v1'and type(lock['packages'])is list,'E_PIN','actual original exact lock')
    selected=[]
    for z in lock['packages']:
        o.need(type(z)is dict and set(z)=={'id','version','sha256'},'E_PIN','actual lock row')
        key=z['id']+'@'+z['version']
        o.need(key in chosen and key not in selected and z['sha256']==by[key]['canonical_sha256'],'E_PIN','original selected dependency differs from explicit public candidates')
        selected.append(key)
    o.need(selected==sorted(selected)and all(k in selected for k in a.require_coordinate),'E_INPUT','required coordinate absent from actual lock')
    lib=out/'libraries';lib.mkdir()
    for k in selected:
        o.put(lib/(k+'.json'),chosen[k]);protected[lib/(k+'.json')]=chosen[k]
    lp=out/'lock.json';o.put(lp,o.C(lock));protected[lp]=o.C(lock)
    final,rev=plan('explicit',lib,lp)
    keys=('source_sha256','policy_sha256','entry','checked','policy','complete_lock','locked_provenance_sha256','engine_pins_sha256','local_core_sha256','attestation_sha256','cli_sha256','independent_rules_readable')
    if a.module_manifest:keys+=('module_mapping',)
    o.need(final['lock_source']=='explicit_existing'and all(final[k]==first[k]for k in keys),'E_PIN','actual explicit original plan differs from discovery')
    result={'ok':True,'schema':'bind-public-source-prepared-current-project-v1','source_commit':d['commit'],'manifest_sha256':H(mb),'cli_sha256':H(cb),'selected_coordinates':selected,'unused_candidates':sorted(set(chosen)-set(selected)),'excluded_optional_coordinates':sorted(set(src)-set(chosen)),'complete_lock':lock,'lock_raw_sha256':H(o.C(lock)),'library_dir':str(lib),'review_file':str(rev),'review_sha256':final['review_sha256'],'destination':str(out/'accepted'),'source_sha256':final['source_sha256'],'policy_sha256':final['policy_sha256'],'checked_ir_sha256':final['checked']['checked_ir_sha256'],'exact_plan_comparison_fields':list(keys),'business_accepted':False,'approval_granted':False,'workspace_created':False,'runtime_execution':False,'host_granted':False,'official_install':False,'module_manifest':bool(a.module_manifest),'note':'Review final original explicit review; no approval or automatic start.'}
    o.put(out/'prepared.json',o.C(result));return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=P,required=True);p.add_argument('--manifest',type=P,required=True);p.add_argument('--manifest-sha256',required=True)
    s=p.add_subparsers(dest='action',required=True);f=s.add_parser('find');f.add_argument('query')
    q=s.add_parser('prepare')
    for n in ('bind','attestation','rules-text','output'):q.add_argument('--'+n,type=P,required=True)
    g=q.add_mutually_exclusive_group(required=True);g.add_argument('--module-manifest',type=P);g.add_argument('--text-source',type=P)
    q.add_argument('--attestation-sha256',required=True);q.add_argument('--package',default='App.Local');q.add_argument('--version',default='1');q.add_argument('--entry',default='main');q.add_argument('--require-coordinate',action='append',default=[])
    a=p.parse_args()
    o=None
    try:
        repo=a.repo.absolute();o=original(repo)
        old_manifest=repo/'v24/bind-public-library-stage-research/catalog.json'
        mb=o.capture(old_manifest,o.MAX_MANIFEST)
        o.need(H(mb)==PREVIOUS_CATALOG_SHA,'E_PIN','unchanged original public catalogue required')
        old=o.parse(mb)
        repo,m,mb,d,src=o.catalog(a)
        o.need(H(mb) in (PREVIOUS_CATALOG_SHA,NEW_MANIFEST_SHA,FOUNDATION_MANIFEST_SHA,JSON_VALIDATION_MANIFEST_SHA,PURE_VALUES_MANIFEST_SHA,EXTENDED_VALUES_MANIFEST_SHA,EXTENDED_UNICODE_MANIFEST_SHA,EXTENDED_TEXT_MANIFEST_SHA,EXTENDED_RADIX_MANIFEST_SHA,EXTENDED_RADIX26_MANIFEST_SHA,EXTENDED27_MANIFEST_SHA),'E_PIN','exact original or reviewed additive public candidate manifest required')
        o.need([r for r in d['rows'] if r['coordinate'] not in OPTIONAL_COORDS]==old['rows'],'E_PIN','unchanged original six public library rows required')
        o.need(len([r for r in d['rows'] if r['coordinate'] in OPTIONAL_COORDS]) in (0,1,5,7,11,15,16,18,19,20,21),'E_PIN','bounded optional library extension')
        if a.action=='find':
            query=a.query.casefold();o.need(0<len(query)<=128,'E_INPUT','bounded query')
            result={'ok':True,'scope':'verified explicit public source metadata only; no installed catalogue or approval','matches':[r for r in d['rows']if query in ' '.join([r['coordinate'],*r['exports']]).casefold()],'approval_granted':False,'workspace_created':False}
        else:result=prepare(a,o,repo,m,mb,d,src)
        print(json.dumps(result,sort_keys=True,ensure_ascii=False));return 0
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError,RecursionError,SyntaxError) as e:
        detail=e.detail if o is not None and isinstance(e,o.Refusal)else {}
        code=e.code if o is not None and isinstance(e,o.Refusal)else 'E_INPUT'
        print(json.dumps({'ok':False,'code':code,'error':str(e),**detail},sort_keys=True,ensure_ascii=False));return 2
if __name__=='__main__':raise SystemExit(main())
