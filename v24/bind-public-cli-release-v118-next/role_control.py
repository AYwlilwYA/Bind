"""Explicit ordinary nominal-role/control composition on the frozen Bind 0.1.
No new core operation; the exact original role expression checker and tagged
Sum lowering are reused. ONLY automatic, lexically scoped i64/bool rebind
and existing once/keep control are additionally admitted by this adapter.
Old role checker and old workspaces remain separate and immutable.
"""
from __future__ import annotations
import copy
import composed_role_profile as cr
from role_workbench_profile import Projection
from flat_profile import need,Error,sha,canon
class RoleControlProjection(Projection):
    def block(self,f,body,env,path,depth=0):
        # Called by original Lower.lower once for each complete function.
        need(depth==0,'E_SCOPE','explicit top-level role-control lowering')
        declared=set(env)
        out,terminal=self.control_block(f,body,env,path,depth,declared,set(env))
        need(terminal,'E_SCOPE','every reachable function path must explicitly return')
        return out
    def control_block(self,f,body,env,path,depth,declared,immutable):
        need(depth<=32 and isinstance(body,list)and len(body)<=128,'E_RESOURCE','bounded role-control block')
        env=copy.deepcopy(env);immutable=set(immutable);out=[];terminal=False
        for j,st in enumerate(body):
            need(not terminal,'E_SCOPE','no statement after terminal exit');need(isinstance(st,dict),'E_SCHEMA','exact role-control statement')
            p=path+(j,);op=st.get('op')
            if op=='bind':
                cr.exact(st,('op','target','value'));n=st['target'];need(cr.label(n),'E_SCHEMA','exact local binding label')
                t,z=self.expr(f,st['value'],env,p+('value',))
                if n in env:
                    need(n not in immutable and env[n] in ('i64','bool') and t==env[n],'E_ROLE'if cr.role(env[n])or cr.role(t)else'E_TYPE','rebind only exact same-type automatic i64/bool local; parameters/role/container/binders immutable')
                else:
                    need(n not in declared,'E_SCOPE','no shadow or reused declaration across role-control lexical blocks')
                    declared.add(n);env[n]=t
                out.append({'op':'bind','target':n,'value':z})
            elif op=='end':
                cr.exact(st,('op','value'));t,z=self.expr(f,st['value'],env,p+('value',));need(t==self.defs[f]['returns'],'E_ROLE'if cr.role(t)or cr.role(self.defs[f]['returns'])else'E_TYPE','exact function return role/type differs')
                out.append({'op':'end','value':z});terminal=True
            elif op=='activate':
                cr.exact(st,('op','mode','cond','body','else'));need(st['mode']in ('once','keep'),'E_SCOPE','existing once/keep activation only')
                t,z=self.expr(f,st['cond'],env,p+('cond',));need(t=='bool','E_TYPE','activation condition is exact bool')
                need(isinstance(st['body'],list)and st['body'],'E_SCOPE','nonempty selected activation body')
                if st['mode']=='keep':
                    need(st['else']==[],'E_SCOPE','role-control keep has explicit empty else')
                    yes,_=self.control_block(f,st['body'],env,p+('body',),depth+1,declared,immutable)
                    no=[];terminal=False
                else:
                    yes,yt=self.control_block(f,st['body'],env,p+('body',),depth+1,declared,immutable)
                    no,nt=self.control_block(f,st['else'],env,p+('else',),depth+1,declared,immutable)
                    terminal=yt and nt
                out.append({'op':'activate','mode':st['mode'],'cond':z,'body':yes,'else':no})
            elif op=='match':
                cr.exact(st,('op','value','cases'));need(j==len(body)-1,'E_SCOPE','terminal exhaustive match only; no fallthrough match')
                t,z=self.expr(f,st['value'],env,p+('value',));need(cr.container(t,'sum')and isinstance(st['cases'],dict)and set(st['cases'])==set(t['sum']),'E_MATCH','exact declared ordinary sum, not untagged role')
                arms={}
                for tag,a in st['cases'].items():
                    cr.exact(a,('body',),('bind',));en=copy.deepcopy(env);protected=set(immutable);q=p+('cases',tag);arm={}
                    # Terminal disjoint match arms may bind the same payload
                    # name independently; no arm name is visible to another.
                    branch_declared=set(declared)
                    if 'bind'in a:
                        n=a['bind'];need(cr.label(n)and n not in en and n not in branch_declared,'E_SCOPE','unique lexical payload binder')
                        en[n]=t['sum'][tag];protected.add(n);branch_declared.add(n);arm['bind']=n
                    arm['body'],done=self.control_block(f,a['body'],en,q+('body',),depth+1,branch_declared,protected);need(done,'E_SCOPE','every match arm explicitly terminates');arms[tag]=arm
                out.append({'op':'match','value':z,'cases':arms});terminal=True
            else:raise Error('E_SCOPE','unsupported role-control statement: '+str(op))
        return out,terminal

def lower_role_control_wire(s):
    """New explicit scope, exact ordinary standard source with all defs declared
    as role-scope. No mixed-scope call bridge or old-source auto admission."""
    import standard_large_project as up
    orig,defs=up.views(s);need(isinstance(s['types'],dict)and bool(s['types'])and isinstance(s['role_scope'],list)and all(isinstance(v,str)for v in s['role_scope'])and set(s['role_scope'])==set(defs)and len(s['role_scope'])==len(defs),'E_SCOPE','explicit complete nominal-role subgraph; mixed role/ordinary scope not admitted')
    need(all(orig[f]['module']is None for f in defs),'E_SCOPE','package-level role-control definitions')
    src={'schema':cr.SCHEMA,'types':s['types'],'packages':s['packages'],'entry':s['entry']}
    l=RoleControlProjection(src);b=l.lower()
    return b,l
