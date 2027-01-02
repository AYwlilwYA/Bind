"""Research inverse from actual editable accepted standard snapshot to checked C value CLI.
No original C source input/replay, raw pointer ABI, registration, or arbitrary graph import.
"""
import pathlib,sys,json,hashlib,os,subprocess,tempfile,types
P=pathlib.Path; D=P(__file__).resolve().parent
from hosted_leaf import pinned,safe_output
CAN=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
os.environ['PYTHONDONTWRITEBYTECODE']='1'
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def need(x,m):
    if not x:raise ValueError(m)
def run(c,args,cwd=None):
    p=subprocess.run([str(c),*map(str,args)],cwd=cwd,capture_output=True,timeout=90,env=ENV)
    z=json.loads(p.stdout);need(p.returncode==0 and z.get('ok')is True and not p.stderr,str(z));return z
def load_emitter(kit):
    p=kit/'bind-c-gcc14-byte-memory/memory_c.py'
    pinned(p,'7319b965a6cce3de9f2cc0a90a9771f68b0aecdafb4c9c792855ee351b8cdb40')
    sys.path.insert(0,str(p.parent));import memory_c as old
    t=p.read_text()
    def edit(a,b):
        nonlocal t
        need(t.count(a)==1,'exact original emitter source anchor differs');t=t.replace(a,b)
    # Preserve ORIGINAL scalar-root generator code. New branch only for exact
    # list<u8>, list<bool> value interface and scalar result. No C pointer input.
    edit("e=self.g['entry'];p,t=self.sigs[e];need(t in NUM and all(v in NUM for v in p.values()),'scalar root ABI only')",
         "e=self.g['entry'];p,t=self.sigs[e]\n  if t in NUM and len(p)==2 and set(p.values())=={('list','u8'),('list','bool')}:return emit_span_cli(self,code,p,t,e)\n  need(t in NUM and all(v in NUM for v in p.values()),'scalar root ABI only')")
    edit("p,t=self.sigs[k];return self.ctype(t)+' '+self.fns[k]","p,t=self.sigs[k];root_p,root_t=self.sigs[self.g['entry']];span=(root_t in NUM and len(root_p)==2 and set(root_p.values())=={('list','u8'),('list','bool')});return ('static 'if span else'')+self.ctype(t)+' '+self.fns[k]")
    def emit_span_cli(self,code,p,t,e):
        # Existing typed value representation of original emitter, not raw external addresses.
        bu=('list','u8');bi=('list','bool');module_name=self.__class__.__module__
        module=sys.modules[module_name];ncap=module.LISTCAP[bu];icap=module.LISTCAP[bi]
        need(ncap==icap and 1<=ncap<=1024,'exact bounded value representation')
        bt=self.ctype(bu);it=self.ctype(bi)
        code+=['','/* Research executable CLI: argv contains value text, not a graph pointer or C ABI. */',
          'static unsigned bm_hex_nibble(char c) {',
          "    if(c>='0'&&c<='9')return (unsigned)(c-'0');",
          "    if(c>='a'&&c<='f')return 10u+(unsigned)(c-'a');",
          "    if(c>='A'&&c<='F')return 10u+(unsigned)(c-'A');",
          '    bw_trap("E_TYPE"); return 0;',
          '}',
          'int main(int argc,char **argv) {',
          '    if(argc!=3)bw_trap("E_PORT");',
          '    size_t h=strlen(argv[1]), ni=strlen(argv[2]);',
          '    if(h%2u)bw_trap("E_TYPE");',
          f'    if(h/2u>{ncap}u||ni>{icap}u)bw_trap("E_BOUNDS");',
          f'    {bt} bytes={{0}};',
          f'    {it} initialized={{0}};',
          '    bytes.len=(int64_t)(h/2u); initialized.len=(int64_t)ni;',
          '    for(size_t i=0;i<h/2u;i++)bytes.data[i]=(uint8_t)((bm_hex_nibble(argv[1][2u*i])<<4)|bm_hex_nibble(argv[1][2u*i+1u]));',
          "    for(size_t i=0;i<ni;i++){if(argv[2][i]!='0'&&argv[2][i]!='1')bw_trap(\"E_TYPE\");initialized.data[i]=argv[2][i]=='1';}",
          '    '+self.ctype(t)+' result='+self.fns[e]+'('+', '.join('bytes' if k==bu else 'initialized'for k in p.values())+');',
          '    printf("%" PRI'+('u'if t.startswith('u')else'd')+'64 "\\n", ('+('uint64_t'if t.startswith('u')else'int64_t')+')result);',
          '    return 0;','}','']
        return '\n'.join(code),{'entry':e,'argument_order':list(p),'functions':self.mapping,'bounded_list_caps':{'byte':ncap,'init':icap,'regions':module.MAX_REGIONS},'boundary':'CLI hex bytes and initialization bits copied into bounded value lists; not an external C ABI'}
    m=types.ModuleType('_bind_span_emitter_research');m.__file__=str(p);m.emit_span_cli=emit_span_cli;sys.modules[m.__name__]=m;exec(compile(t,str(p)+':research-span-root','exec'),m.__dict__)
    return old,m
def inverse(kit,work,pin,out):
    kit=kit.resolve();work=work.resolve();pin=pin.resolve();need(work.is_dir()and pin==work/'pin.json' and pin.is_file()and not pin.is_symlink(),'explicit exact current local workspace pin.json required')
    out=safe_output(work/'workspace.json',kit,out)
    cli=kit/'bind-public-cli-release-v186-next';core=kit/'bind-v37-flow-fix/bind-core-flow-fix'
    pinned(cli/'bind','8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f')
    pinned(core,'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8')
    pinned(cli/'direct_translation_candidate.py','1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769')
    pinned(kit/'bind-c-gcc14-byte-memory/memory_projection.py','39d10d52e66e5fc31697fcb278d5488baac3f836b7f6b4091631096996e64360')
    before={n:H((work/n).read_bytes())for n in ('program.sqlite','pin.json','workspace.json')}
    with tempfile.TemporaryDirectory(prefix='bind-span-inverse-',dir='/tmp')as temp:
        v=P(temp);s=v/'accepted.json'
        snap=run(cli/'bind',['project','snapshot-source','--pin',pin,'--output',s],work);cur=json.loads(s.read_text())
        source_sha=H(CAN(cur));need(snap['program_scope']=='selected_current_at_verified_observation' and snap['head_program']==snap['base_program']==snap['selected_program'] and snap['head_program']['source_sha256']==source_sha==snap['source_sha256'],'exact current accepted source pin mismatch')
        check=run(cli/'bind',['check','--standard','bind-0.1','--source',s]);need(check['core']['effect_mask']==0,'effectful graph not admitted')
        sys.path.insert(0,str(cli));import direct_translation_candidate as direct
        wire=direct.checked_transport_for_target(cur);need(H(CAN(wire))==check['transport_source_sha256'],'exact standard wire projection')
        qual,aliases=direct.qualify_target_transport(wire);q=v/'qualified.json';q.write_bytes(CAN(qual))
        tr=run(core,['translate',q,'--expect-source-sha',H(CAN(qual))]);need(tr['checked_ir_sha256']==check['core']['checked_ir_sha256'],'qualified graph IR differs')
        old,M=load_emitter(kit);import memory_projection
        flat=v/'flat.json';proof=memory_projection.project(q,flat,core,kit)
        need(proof['checked_ir_sha256']==tr['checked_ir_sha256'] and proof['exact_independently_checked_ir_equal'],'flat current checked graph IR mismatch')
        g=json.loads(flat.read_text())
        try:old.Gen(g).generate();raise ValueError('expected old unsupported list root')
        except old.Refuse as e:need(str(e)=='scalar root ABI only','earlier original emitter refusal differs')
        code,mapping=M.Gen(g).generate()
        # Check original emitter scalar path behavior in separate local regression (not this authority).
        header=kit/'bind-c-width-bidir-next/bind_checked_width.h';hs=header.read_bytes()
        # Existing original emitter pins same checked-width header. No original C body accessed.
        # Verify using the exact pin from original emitter source (for preservation).
        import re
        raw=(kit/'bind-c-gcc14-byte-memory/memory_c.py').read_text()
        # Exact original branch checks header pin at end; extract unique anchored literal.
        match=re.search(r"sha\(header\.read_bytes\(\)\)==\s*'([0-9a-f]{64})'",raw)
        need(match and H(hs)==match.group(1),'exact original checked-width header hash differs')
        need(before=={n:H((work/n).read_bytes())for n in before},'accepted graph authority changed')
        out.mkdir(mode=0o700)
        receipt={'scope':'actual accepted editable standard snapshot -> exact independent flat checked graph -> derived C value CLI, no raw C ABI or original source replay','actual_standard_source_sha256':source_sha,'actual_checked_ir_sha256':tr['checked_ir_sha256'],'projection':proof,'artifact_sha256':H(code.encode()),'mapping':mapping,'source_authority_unchanged':True,'original_emitter_refusal':'scalar root ABI only'}
        for name,blob in [('program.c',code.encode()),('bind_checked_width.h',hs),('receipt.json',CAN(receipt)),('flat.json',flat.read_bytes()),('accepted.json',CAN(cur))]:
            with (out/name).open('xb')as f:f.write(blob)
        print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
    try:need(len(sys.argv)==5,'usage: KIT ACCEPTED_WORKSPACE PIN NEW_EXTERNAL_OUTPUT');inverse(*map(P,sys.argv[1:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'error':str(e),'published':False}));sys.exit(1)
