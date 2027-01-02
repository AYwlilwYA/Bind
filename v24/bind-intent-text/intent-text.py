#!/usr/bin/env python3
"""Compile explicit human-authored independent workflow/search intent; no guessing."""
import argparse, hashlib, itertools, json, os, re, shlex, stat, sys
from pathlib import Path
def need(x,msg):
    if not x:raise ValueError(msg)
def bounded(p):
    need(p.is_absolute() and p.resolve(strict=True)==p,"exact absolute non-symlink input")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=65536,"bounded single regular input")
        with os.fdopen(os.dup(fd),"rb")as f:raw=f.read(65537)
        sig=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns)
        need(len(raw)==st.st_size and sig(st)==sig(os.fstat(fd))==sig(p.lstat()) and p.resolve()==p,"input identity changed")
        return raw
    finally:os.close(fd)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def name(x):return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,79}",x)is not None
def definition(x):return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*@[A-Za-z0-9_.-]+::[A-Za-z_][A-Za-z0-9_.-]*",x)is not None
def integer(x):
    need(re.fullmatch(r"-?(0|[1-9][0-9]{0,18})",x)is not None,"exact signed integer")
    v=int(x);need(-(1<<63)<=v<(1<<63),"signed-i64 range");return v
def value(t,x):
    if t=="i64":return integer(x)
    if t=="bool":need(x in ("true","false"),"bool true or false");return x=="true"
    need(t=="text" and len(x.encode())<=256,"bounded text");return x
def assignment(tokens,types,defaults=None):
    out={} if defaults is None else dict(defaults)
    seen=set()
    for token in tokens:
        k,sep,v=token.partition("=");need(sep and k in types and k not in seen,"unique known named argument");seen.add(k);out[k]=value(types[k],v)
    need(set(out)==set(types),"all non-fixed arguments explicitly supplied")
    return out
def edge(t):
    need(len(t)==6 and t[2]=="->" and name(t[0]) and definition(t[1]) and name(t[3]) and definition(t[4]) and t[5]in("APP","LOCKED_LIBRARY"),"module DefinitionID -> module DefinitionID APP|LOCKED_LIBRARY")
    return {"caller":t[1],"callee":t[4],"caller_module":t[0],"callee_module":t[3],"boundary":t[5]}
def parse_flow(lines):
    intent=None;roles={};static=[];cases={};cur=None
    for ln,t in lines:
        try:
            op,*a=t
            if op=="goal":need(cur is None and intent is None and len(a)==1 and a[0],"one quoted independent goal");intent=a[0]
            elif op=="role":need(cur is None and len(a)==7 and name(a[0]) and a[0]not in roles,"unique role");roles[a[0]]=edge(a[1:])
            elif op in ("requires","forbids"):need(cur is None,"static edge outside case");static.append({"edge":edge(a),"present":op=="requires"})
            elif op=="case":
                need(cur is None and 1<=len(a)<=8 and len(set(a))==len(a) and all(name(k)and k not in cases for k in a),"unique case names");cur={"counts":{},"relations":[]}
                for cid in a:cases[cid]=cur
            elif op in ("once","never"):
                need(cur is not None and a and all(x in roles and x not in cur["counts"]for x in a)and len(a)==len(set(a)),"each role count explicit once");cur["counts"].update({x:int(op=="once")for x in a})
            elif op=="count":
                need(cur is not None and len(a)==2 and a[0]in roles and a[0]not in cur["counts"],"explicit unique count");n=integer(a[1]);need(0<=n<=1024,"bounded count");cur["counts"][a[0]]=n
            elif op=="before":
                need(cur is not None and 2<=len(a)<=32 and all(x in roles for x in a),"explicit ordered role chain");cur["relations"].extend([list(p)for p in zip(a,a[1:])])
            elif op=="end":
                need(not a and cur is not None and set(cur["counts"])==set(roles),"every role count explicit; never is not inferred")
                need(all(cur["counts"][u]==cur["counts"][v]==1 and roles[u]["caller"]==roles[v]["caller"] and u!=v for u,v in cur["relations"]),"order only singleton sibling calls")
                need(len({tuple(p)for p in cur["relations"]})==len(cur["relations"]),"duplicate order relation")
                cur=None
            else:raise ValueError("unknown flow statement")
        except ValueError as e:raise ValueError(f"line {ln}: {e}")from None
    need(cur is None and intent and 1<=len(roles)<=32 and 1<=len(cases)<=8 and 1<=len(static)<=32,"complete explicit bounded flow")
    need(all(set(c["counts"])==set(roles)for c in cases.values()),"all cases must cover every declared role")
    return {"schema":"bind-independent-fulfillment-intent-v1","intent":intent,"roles":roles,"static_edges":static,"cases":cases}
def parse_search(lines):
    note=selected=branch=branchport=None;roots={};locals_={};rt={};lt={};mapping={};priority=None;prior=[];rows=[];cur=None
    for ln,t in lines:
        try:
            op,*a=t
            if op=="goal":need(cur is None and note is None and len(a)==1 and a[0],"one explicit goal");note=a[0]
            elif op=="select":need(cur is None and selected is None and len(a)==1 and definition(a[0]),"exact selected definition");selected=a[0]
            elif op=="branch":need(cur is None and branch is None and len(a)==1 and a[0].startswith("$/defs/"),"exact branch source path");branch=a[0]
            elif op=="branch-port":need(cur is None and branchport is None and len(a)==1 and a[0]in lt and lt[a[0]]=="bool","explicit local Bool branch port");branchport=a[0]
            elif op in ("root","local"):
                ds,ts=(roots,rt)if op=="root"else(locals_,lt)
                need(cur is None and not rows and len(a)>=3 and name(a[0]) and a[0]not in ts and a[1]in ("i64","bool","text")and (op!="local"or a[1]!="text"),"unique typed domain axis")
                vs=[value(a[1],x)for x in a[2:]];need(1<=len(vs)<=16 and len({canonical(x)for x in vs})==len(vs),"explicit distinct domain values");ds[a[0]]=vs;ts[a[0]]=a[1]
            elif op=="map":need(cur is None and len(a)==2 and a[0]in lt and a[1]in rt and lt[a[0]]==rt[a[1]] and a[0]not in mapping,"exact typed mapping hypothesis");mapping[a[0]]=a[1]
            elif op=="priority":need(cur is None and priority is None and 1<=len(a)<=4 and all(x in rt for x in a)and len(a)==len(set(a)),"explicit root context ports");priority=a
            elif op=="prior":need(cur is None,"prior observation reference outside case");prior.append(assignment(a,lt))
            elif op=="case":
                need(cur is None and len(a)>=1 and name(a[0])and all(z["case_id"]!=a[0]for z in rows),"unique root case")
                defaults={k:v[0]for k,v in roots.items()if len(v)==1};cur={"case_id":a[0],"root_args":assignment(a[1:],rt,defaults),"expected_local":{}};rows.append(cur)
            elif op=="expect-root":need(cur is not None and len(a)==1 and "expected_root_return"not in cur,"explicit root expected value");cur["expected_root_return"]=integer(a[0])
            elif op=="expect-local":need(cur is not None and "args"not in cur["expected_local"],"explicit local args");cur["expected_local"]["args"]=assignment(a,lt)
            elif op=="expect-branch":need(cur is not None and len(a)==1 and "expected_branch"not in cur["expected_local"],"explicit local branch");cur["expected_local"]["expected_branch"]=value("bool",a[0])
            elif op=="expect-callee":need(cur is not None and len(a)==1 and definition(a[0])and "expected_direct_callee"not in cur["expected_local"],"explicit direct callee");cur["expected_local"]["expected_direct_callee"]=a[0]
            elif op=="expect-return":need(cur is not None and len(a)==1 and "expected_return"not in cur["expected_local"],"explicit local scalar result");cur["expected_local"]["expected_return"]=integer(a[0])
            elif op=="end":
                need(not a and cur is not None and "expected_root_return"in cur and set(cur["expected_local"])=={"args","expected_branch","expected_direct_callee","expected_return"},"complete independent root/local reference")
                cur=None
            else:raise ValueError("unknown search statement")
        except ValueError as e:raise ValueError(f"line {ln}: {e}")from None
    need(cur is None and note and selected and branch and branchport and priority and 1<=len(roots)<=8 and 1<=len(locals_)<=8 and set(mapping)==set(locals_)and prior,"complete independent root/local search goal")
    def domain(ds,limit):
        n=1
        for v in ds.values():n*=len(v)
        need(1<=n<=limit,"domain limit")
        return {canonical(dict(zip(ds,z)))for z in itertools.product(*ds.values())}
    rr=domain(roots,8);ll=domain(locals_,256)
    need(len(rows)==len(rr) and {canonical(z["root_args"])for z in rows}==rr,"one explicit case per root candidate")
    need(len({canonical(z)for z in prior})==len(prior)and all(canonical(z)in ll for z in prior)and all(canonical(z["expected_local"]["args"])in ll for z in rows),"all local references inside declared domain")
    goal={"schema":"bind-independent-root-witness-v1","selected_definition":selected,"branch_source_path":branch,"reference":note,"root_domain":roots,"local_domain":locals_,"previous_local_observed":prior,"cases":rows}
    return {"schema":"bind-finite-root-path-search-intent-v1","goal":goal,"root_to_local_hypothesis":mapping,"priority_root_ports":priority,"branch_port":branchport,"selection":"prefer unseen context/branch combination then unseen local tuple then predicted source conflict; one actual test only"}
def parse_cause(lines):
    # Explicit nested parser cause hypothesis, not a program-derived target.
    note=prior=callee=match=control=None;types={};axes={};cases=[];cur=None
    causes=("MissingDigits","InvalidDigit","Overflow")
    for ln,t in lines:
        try:
            op,*a=t
            if op=="goal":need(cur is None and note is None and len(a)==1 and a[0],"one independent causal goal");note=a[0]
            elif op=="prior":need(cur is None and prior is None and len(a)==1 and name(a[0]),"exact prior observed case");prior=a[0]
            elif op=="callee":need(cur is None and callee is None and len(a)==1 and definition(a[0]),"exact cause source definition");callee=a[0]
            elif op=="root-match":need(cur is None and match is None and len(a)==1 and a[0].startswith("$/defs/"),"exact checked root match path");match=a[0]
            elif op=="control-cause":need(cur is None and control is None and len(a)==1 and a[0]in causes,"explicit different nested cause control");control=a[0]
            elif op=="root":
                need(cur is None and not cases and len(a)>=3 and name(a[0])and a[0]not in types and a[1]in("i64","bool","text"),"unique typed root axis")
                v=[value(a[1],z)for z in a[2:]];need(1<=len(v)<=16 and len({canonical(z)for z in v})==len(v),"distinct explicit domain values");types[a[0]]=a[1];axes[a[0]]=v
            elif op=="case":
                need(cur is None and a and name(a[0])and all(c["case_id"]!=a[0]for c in cases),"unique causal root case")
                fixed={k:v[0]for k,v in axes.items()if len(v)==1};cur={"case_id":a[0],"args":assignment(a[1:],types,fixed)};cases.append(cur)
            elif op=="expect-root":need(cur is not None and len(a)==1 and "expected_root"not in cur,"explicit root expected result");cur["expected_root"]=integer(a[0])
            elif op=="expect-cause":need(cur is not None and len(a)==1 and a[0]in causes and "expected_cause"not in cur,"explicit nested cause MissingDigits, InvalidDigit, or Overflow");cur["expected_cause"]=a[0]
            elif op=="end":need(not a and cur is not None and set(cur)=={"case_id","args","expected_root","expected_cause"},"complete explicit causal case");cur=None
            else:raise ValueError("unknown causal statement")
        except ValueError as e:raise ValueError(f"line {ln}: {e}")from None
    need(cur is None and note and prior and callee and match and control and 1<=len(axes)<=8 and 1<=len(cases)<=8,"complete causal intent")
    count=1
    for v in axes.values():count*=len(v)
    need(count<=8 and count==len(cases) and {canonical(dict(zip(axes,z)))for z in itertools.product(*axes.values())}=={canonical(c["args"])for c in cases},"one explicit causal reference per finite root candidate")
    return {"schema":"bind-nested-cause-witness-intent-v1","reference":note,"prior_case":prior,"root_args_candidates":cases,"selected_callee":callee,"expected_root_match_path":match,"control_expected_cause":control}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        raw=bounded(a.input);lines=[]
        for i,line in enumerate(raw.decode("utf-8").splitlines(),1):
            try:t=shlex.split(line,comments=True,posix=True)
            except ValueError as e:raise ValueError(f"line {i}: {e}")from None
            if t:need(len(t)<=128,"bounded line");lines.append((i,t))
        need(lines and len(lines)<=512 and lines[0][1]in (["flow"],["search"],["cause"]),"first line flow, search or cause")
        d={"flow":parse_flow,"search":parse_search,"cause":parse_cause}[lines[0][1][0]](lines[1:])
        out=a.output;need(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out),"new exact output path")
        need(bounded(a.input)==raw,"input changed")
        with out.open("x",encoding="utf-8")as f:f.write(canonical(d)+"\n")
        print(canonical({"ok":True,"schema":d["schema"],"input_sha256":hashlib.sha256(raw).hexdigest(),"output":str(out),"approval_granted":False,"execution_performed":False}))
    except (ValueError,OSError,UnicodeError,TypeError)as e:
        print(canonical({"ok":False,"code":"E_INTENT_TEXT","reason":str(e),"approval_granted":False}));return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
