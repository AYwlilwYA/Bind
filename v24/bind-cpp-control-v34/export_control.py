#!/usr/bin/env python3
"""Exact V34 control projection, using actual GCC reimport and V33 identity projector."""
from __future__ import annotations
import argparse,json,os,pathlib,sys,tempfile,subprocess
HERE=pathlib.Path(__file__).resolve().parent
BASE_SHA='3ae9c43658bcb175d26a450b10dadebdd8cbfa69f628fac507fd7015789c29b9'
for p in (HERE/'export_cpp.py',HERE.parent/'bind-cpp-roundtrip-v33/export_cpp.py'):
    if p.is_file():sys.path.insert(0,str(p.parent));break
import export_cpp as old
from export_cpp import Reject,need,can,sha,read,fields,ctype,btype,same_width_cast,CORE_SHA
need(sha(pathlib.Path(old.__file__).read_bytes())==BASE_SHA,'E_PIN','exact V33 base projector')
import translate_control as control
need(sha(pathlib.Path(control.__file__).read_bytes())=='ca7ec9655a33a94760a096c088080319c72cc847c2cbe240b05fb3d64a8ee3ca','E_PIN','exact V34 control importer required')
class ControlProjector(old.Projector):
    def __init__(self,g,base,m):
        super().__init__(g,base,m)
        need(m.get('admission_profile')==control.PROFILE or 'local_bindings'not in m,'E_SCOPE','unknown control origin profile')
        self.priorlocals=m.get('local_bindings',{k:[]for k in self.ds})
        need(set(self.priorlocals)==set(self.ds),'E_IDENTITY','local identity map not complete')
        self.localtypes={};self.seen={};self.active={};self.frames={}
        for k,ls in self.priorlocals.items():
            out={}
            for i,a in enumerate(ls):
                need(a['position']==i and a['LocalID']==k+'/local/'+str(i),'E_IDENTITY','prior local ordinal identity differs')
                out[a['LocalID']]=('l'+str(i),ctype(a['type']))
            self.localtypes[k]=out;self.seen[k]=[];self.active[k]=set();self.frames[k]=[]
    def expr(self,k,x,want=None,depth=0):
        op=x.get('op')
        if op=='ref' and x['id']in self.localtypes[k]:
            fields(x,('op','id'));need(x['id']in self.active[k],'E_SCOPE','local before initialization/outside emitted scope')
            n,t=self.localtypes[k][x['id']]
            return (same_width_cast(n,t,want),want)if want else (n,t)
        if op=='prim' and x.get('name')in ('eq','ne'):
            fields(x,('op','name','args'));need(len(x['args'])==2,'E_TYPE','Boolean equality arity')
            a,at=self.expr(k,x['args'][0],'bool',depth+1);b,bt=self.expr(k,x['args'][1],'bool',depth+1)
            need(at==bt=='bool'and want in (None,'bool'),'E_TYPE','Boolean equality type')
            return '('+a+(' == 'if x['name']=='eq'else ' != ')+b+')','bool'
        return super().expr(k,x,want,depth)
    def block(self,k,body,level=1):
        need(isinstance(body,list)and level<=96,'E_UNSUPPORTED','bounded statement block')
        out=[];ind='  '*level;frame=[];self.frames[k].append(frame)
        for s in body:
            op=s.get('op')
            if op=='bind':
                fields(s,('op','target','value'));p=s['target'];params,_=self.sig[k]
                if p in params:
                    n,t=params[p];text,_=self.expr(k,s['value'],t);out.append(ind+n+' = '+text+';')
                else:
                    need(p in self.localtypes[k],'E_SCOPE','new/unmapped local variable; explicit local mapping required')
                    n,t=self.localtypes[k][p];text,_=self.expr(k,s['value'],t)
                    if p not in self.seen[k]:
                        need(p==k+'/local/'+str(len(self.seen[k])),'E_ORDER','local declaration ordinal changed')
                        self.seen[k].append(p);self.active[k].add(p);frame.append(p);out.append(ind+t+' '+n+' = '+text+';')
                    else:
                        need(p in self.active[k],'E_SCOPE','local assignment outside emitted lexical scope');out.append(ind+n+' = '+text+';')
            elif op=='activate'and s.get('mode')=='keep':
                fields(s,('op','mode','cond','body'));text,_=self.expr(k,s['cond'],'bool')
                out.append(ind+'while ('+text+') {');out.extend(self.block(k,s['body'],level+1));out.append(ind+'}')
            else:out.extend(super().block(k,[s],level))
        self.frames[k].pop();self.active[k].difference_update(frame);return out
    def gen(self):
        cpp=super().gen()
        for k,v in self.localtypes.items():need(set(self.seen[k])==set(v),'E_SCOPE','prior local declaration removed')
        return cpp
def execute(source,base_source,mapfile,core,core_sha,expect=None):
    g,raw=read(source);base,br=read(base_source);m,mr=read(mapfile)
    need(expect is None or sha(can(g))==expect,'E_PIN','current Bind source differs')
    need(core_sha==CORE_SHA and core.is_file() and sha(core.read_bytes())==core_sha,'E_PIN','exact core required')
    p=ControlProjector(g,base,m);cpp=p.gen()
    with tempfile.TemporaryDirectory(prefix='bind-cpp-control-roundtrip-')as td:
        f=pathlib.Path(td)/'projected.cpp';f.write_bytes(cpp);entry=p.ds[g['entry']]['definition_evidence']['compiler_mangled_symbol']
        try:gg,mm,ir,dumps=control.execute(f,p.ns,entry,core,core_sha)
        except control.Refusal as e:raise Reject(e.code,'actual GCC control reimport refused: '+str(e))from e
    need(can(gg)==can(g),'E_ROUNDTRIP','actual GCC control reimport differs')
    got={x['DefID']:x['definition_evidence']['compiler_mangled_symbol']for x in [*mm['descriptor']['functions'].values(),*mm['descriptor']['template_instances'].values()]}
    need(got=={v:k for k,v in p.symbols.items()},'E_IDENTITY','actual concrete GCC symbols differ')
    def norm(ls):return {k:[{a:v for a,v in x.items()if a!='display_name'}for x in y]for k,y in ls.items()}
    need(norm(mm['local_bindings'])==norm(p.priorlocals),'E_IDENTITY','actual ordered local identity/type differs')
    if 'compiler_abi_argument_types'in m:need(mm['compiler_abi_argument_types']==m['compiler_abi_argument_types'],'E_IDENTITY','actual compiler Bool ABI argument types differ')
    def edges(a):return sorted((x['caller_DefID'],x['callee_DefID'])for x in a)
    real=[{'caller_DefID':p.symbols[c['caller_symbol']],'callee_DefID':c['callee_DefID']}for c in mm['actual_calls']]
    need(edges(real)==edges(p.calls),'E_IDENTITY','actual edited call graph differs')
    need(source.read_bytes()==raw and base_source.read_bytes()==br and mapfile.read_bytes()==mr and sha(core.read_bytes())==core_sha,'E_PIN','source/map/core changed')
    r={'schema':'bind-cpp-control-roundtrip-v2','publication':'derived_projection_not_second_authority','current_source_sha256':sha(can(g)),'base_source_sha256':sha(can(base)),'prior_map_sha256':sha(can(m)),
       'cpp_sha256':sha(cpp),'checked_core_sha256':core_sha,'actual_reimport_source_sha256':mm['program_source_sha256'],'actual_reimport_ir_sha256':ir['checked_ir_sha256'],'canonical_graph_byte_identical':True,'definition_symbol_map':got,
       'actual_call_edges':real,'actual_local_identity_unchanged':True,'semantic_edit_definitions':sorted(k for k in g['defs']if g['defs'][k]!=base['defs'][k]),'template_scope':'finite concrete shells only',
       'loop_scope':'GCC canonical pre-test while/for maps to ordered Bind activate keep, exported as while; scalar locals only; no original syntactic for spelling, general jumps, early exits or termination claim',
       'execution_contract':{'compiler':'G++14.2 x86_64-linux-gnu','required_flags':['-std=c++20','-O0','-fsanitize=undefined','-fno-sanitize-recover=all'],'defined_values':'exact admitted ordinary graph for terminating execution within available resources','undefined_domain':'represented signed errors require stipulated sanitizer execution; C++ unchecked not equivalent; no complete UB proof','resource_budget':'native C++ does not mirror VM instruction budget'}}
    return cpp,mm,ir,r,dumps
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--base-source',type=pathlib.Path);a.add_argument('--identity-map',required=True,type=pathlib.Path);a.add_argument('--core',required=True,type=pathlib.Path);a.add_argument('--core-sha256',required=True);a.add_argument('--expect-source-sha256');a.add_argument('--output',required=True,type=pathlib.Path);p=a.parse_args()
    need(not os.path.lexists(p.output)and p.output.parent.is_dir(),'E_OUTPUT','new output directory only')
    cpp,m,ir,r,d=execute(p.source,p.base_source or p.source,p.identity_map,p.core,p.core_sha256,p.expect_source_sha256);p.output.mkdir()
    for n,b in [('program.cpp',cpp),('map.json',can(m)+b'\n'),('checked-ir.json',can(ir['ir'])),('receipt.json',can(r)+b'\n')]: (p.output/n).write_bytes(b)
    for n,b in d.items():(p.output/(n+'.txt')).write_bytes(b)
    print(json.dumps({'ok':True,'current_source_sha256':r['current_source_sha256'],'cpp_sha256':r['cpp_sha256'],'reimport_exact':True,'local_identity_unchanged':True,'semantic_edit_definitions':r['semantic_edit_definitions']}))
if __name__=='__main__':
    try:main()
    except Reject as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
    except (ValueError,OSError,KeyError,IndexError,TypeError,RecursionError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'code':'E_INPUT','error':str(e)}));sys.exit(1)
