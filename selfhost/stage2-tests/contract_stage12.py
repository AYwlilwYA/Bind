"""Independent artifact-only selfhost gate. Run only after candidate freeze.
Does not invoke Stage0 lower, check, or source-to-code generators. The supplied
builder must be the generic generated-source linking tool, separately audited.
"""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,tempfile,time
from copy import deepcopy
from contract_fixtures import *
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/"stage2-evidence"
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canonical(x));return p
def main():
    p=argparse.ArgumentParser();p.add_argument("--stage1",required=True,type=pathlib.Path);p.add_argument("--stage2",required=True,type=pathlib.Path)
    p.add_argument("--compiler-source",required=True,type=pathlib.Path);p.add_argument("--builder",required=True,type=pathlib.Path)
    p.add_argument("--builder-flag",action="append",default=[]);p.add_argument("--budget",type=int,default=500_000_000)
    p.add_argument("--compiler-flag",action="append",default=[]);p.add_argument("--target-flag",action="append",default=[])
    p.add_argument("--runtime",type=pathlib.Path,help="trusted run-ir transport only if compiler returns IR, not descriptor")
    p.add_argument("--mutation-path",type=json.loads,help="exact compiler-source path to existing diagnostic string")
    p.add_argument("--mutation-input",type=pathlib.Path,help="graph that exercises changed compiler rule")
    p.add_argument("--mutation-value",default="E_INDEPENDENT_RULE_MUTATION")
    a=p.parse_args();log=[];summary={"kind":"artifact-only Stage1/Stage2 independent gate","passed":False,"source_sha256":digest(a.compiler_source)}
    def run(label,argv,cwd,expected=0,isolate=False):
        environment={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
        if isolate:
            environment["PATH"]="/nonexistent";environment.pop("LD_PRELOAD",None);environment.pop("PYTHONPATH",None)
        start=time.monotonic();r=subprocess.run(list(map(str,argv)),cwd=cwd,text=True,capture_output=True,timeout=240,env=environment)
        log.append({"label":label,"cwd":str(cwd),"argv":list(map(str,argv)),"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr,"seconds":round(time.monotonic()-start,6)})
        if r.returncode!=expected:raise AssertionError(f"{label}: exit {r.returncode}; {r.stdout[:1200]} {r.stderr[:1200]}")
        return json.loads(r.stdout)
    def audit_elf(path):
        assert path.read_bytes()[:4]==b"\x7fELF",path
        symbols=subprocess.check_output(["nm","-C",str(path)],text=True)
        banned=[x for x in ("bind::lower(","bind::link_bundle(","bind::compile_aot(","bind::VM::call(") if x in symbols]
        assert not banned,(path,banned)
        assert "bind_selfhost_fn_" in symbols or "bind_aot_fn_" in symbols,(path,"no generated native function evidence")
        dynamic=subprocess.check_output(["nm","-D",str(path)],text=True)
        dangerous=[line for line in dynamic.splitlines() if any(k in line for k in (" U execve@", " U execv@", " U execvp@", " U system@", " U popen@", " U posix_spawn@", " U fork@"))]
        assert not dangerous,(path,dangerous)
        return {"sha256":digest(path),"bytes":path.stat().st_size,"banned_symbols":banned,"process_launch_imports":dangerous}
    def compile_by(compiler,source,work,label):
        inp=save(work/(label+"-input.json"),{"source":source})
        data=run(label,[compiler,"--args-file",inp,"--budget",str(a.budget),*a.compiler_flag],work,isolate=True)
        return data["value"]
    def build(product,path,work,label):
        if product.get("ok") is False:raise AssertionError(f"{label}: compiler diagnostic {product}")
        desc=save(work/(label+"-product.json"),product)
        if product.get("kind")=="cpp":
            # Generic builder receives descriptor only, not source graph. No
            # Stage0 frontend or generator invocation is permitted.
            run(label+" build",["python3",a.builder.resolve(),desc,path,*a.builder_flag],work)
            return path,audit_elf(path)
        if product.get("schema")==1 and "functions" in product:
            # Transport-only execution does not prove generated CPU code.
            assert a.runtime,"IR returned but no transport runtime was specified"
            return desc,{"kind":"IR_ONLY","sha256":digest(desc)}
        raise AssertionError("unrecognized compiler product shape")
    def execute_target(target,args,work,label,expected=0):
        inp=save(work/(label+"-args.json"),args)
        if target.suffix==".json":
            return run(label,[a.runtime.resolve(),"run-ir",target,"--args-file",inp,*a.target_flag],work,expected)
        return run(label,[target,"--args-file",inp,*a.target_flag],work,expected,isolate=True)
    try:
        with tempfile.TemporaryDirectory(prefix="bind-independent-stage12-") as tmp:
            root=pathlib.Path(tmp);dirs=[root/"one",root/"two"]
            for d in dirs:d.mkdir();assert not list(d.iterdir())
            compiler=[]
            for artifact,d in zip((a.stage1,a.stage2),dirs):
                dest=d/"compiler";shutil.copy2(artifact.resolve(),dest);compiler.append(dest)
                assert [x.name for x in d.iterdir()]==["compiler"]
            summary["compilers"]=[audit_elf(x) for x in compiler]
            summary["isolation"]={"fresh_cwd":True,"PATH_empty":True,"no_old_lower_call_symbols":True,"ptrace_available":False,"note":"sandbox denies ptrace; static ELF audit and empty working directories are not malicious-native-code confinement"}
            source=json.loads(a.compiler_source.read_text())
            # Same actual compiler source compiled twice, independently.
            products=[compile_by(x,source,d,"self") for x,d in zip(compiler,dirs)]
            assert canonical(products[0])==canonical(products[1]),"Stage1->Stage2 and Stage2->Stage3 products not equal"
            summary["self_product_sha256"]=hashlib.sha256(canonical(products[0])).hexdigest()
            summary["fixed_point_product_equal"]=True
            cases=list(heldout_inputs());h=heldout();prods=[compile_by(x,h,d,"heldout") for x,d in zip(compiler,dirs)]
            assert canonical(prods[0])==canonical(prods[1]),"held-out artifact mismatch"
            summary["heldout_product_sha256"]=hashlib.sha256(canonical(prods[0])).hexdigest()
            targets=[build(prod,d/"heldout",d,"heldout") for prod,d in zip(prods,dirs)]
            for index,((target,evidence),d) in enumerate(zip(targets,dirs)):
                for i,inputs in enumerate(cases):
                    r=execute_target(target,inputs,d,f"heldout-{i}")
                    assert r["value"]==heldout_oracle(inputs),(index,i,r)
            summary["heldout"]={"cases_per_compiler":len(cases),"targets":[x[1] for x in targets]}
            recursive=heldout_recursive()
            rp=[compile_by(x,recursive,d,"recursive") for x,d in zip(compiler,dirs)]
            assert canonical(rp[0])==canonical(rp[1]),"recursive product mismatch"
            if rp[0].get("ok") is False:
                assert rp[0].get("code")=="E_UNSUPPORTED",rp[0]
                summary["recursive_multi_exit"]={"status":"declared_unsupported","diagnostic":rp[0]}
            else:
                for artifact,d,product in zip(compiler,dirs,rp):
                    target,_=build(product,d/"recursive",d,"recursive")
                    for i,inputs in enumerate(recursive_inputs()):
                        r=execute_target(target,inputs,d,f"recursive-{i}");assert r["value"]==recursive_oracle(inputs),r
                summary["recursive_multi_exit"]={"status":"passed","cases_per_compiler":len(recursive_inputs())}
            # Actual compiler rejection without seed checker.
            invalid=deepcopy(h);invalid["defs"]["audit.batch"]["body"][4]["body"][1]["value"]["args"].pop()
            for artifact,d in zip(compiler,dirs):
                diag=compile_by(artifact,invalid,d,"invalid")
                assert diag.get("ok") is False and diag.get("code")=="E_PORT",diag
            summary["missing_stable_port_rejected"]=True
            # Route each independent error through an ordinary input branch
            # of one extra definition, keeping a genuine compiled artifact
            # without requiring eight redundant C++ toolchain links.
            traps=(("audit.bounds","E_BOUNDS"),("audit.divide","E_DIV_ZERO"),("audit.order","E_BOUNDS"),("audit.overflow","E_OVERFLOW"))
            h2=deepcopy(h);h2["entry"]="audit.trap_dispatch"
            h2["defs"]["audit.trap_dispatch"]=FN({"mode":"text"},"any",
               [IF(eq(R("mode"),C(entry)),[E(Call(entry))]) for entry,_ in traps]+[E(C(None))])
            trap_products=[compile_by(x,h2,d,"trap-dispatch") for x,d in zip(compiler,dirs)]
            assert canonical(trap_products[0])==canonical(trap_products[1]),"trap product mismatch"
            for product,d in zip(trap_products,dirs):
                target,_=build(product,d/"trap-dispatch",d,"trap-dispatch")
                for entry,code in traps:
                    label=entry.replace(".","-");r=execute_target(target,{"mode":entry},d,label+"-trap",expected=1)
                    assert r["code"]==code,r
            summary["trap_cases_per_compiler"]=4
            # Compiler-rule mutation is separate from editing a user program.
            # The mutation path is chosen from the actual frozen source graph;
            # it alters a diagnostic rule and exercises it via changed compiler
            # machine code. Recompile changed compiler source until fixed point.
            if a.mutation_path is not None:
                assert a.mutation_input and products[0].get("kind")=="cpp"
                changed=deepcopy(source);node=changed
                for key in a.mutation_path[:-1]:node=node[key]
                previous=node[a.mutation_path[-1]]
                assert isinstance(previous,str) and previous!=a.mutation_value
                node[a.mutation_path[-1]]=a.mutation_value
                inputs=json.loads(a.mutation_input.read_text())
                original=compile_by(compiler[1],inputs,dirs[1],"rule-original")
                prod=compile_by(compiler[1],changed,dirs[1],"rule-mutated")
                assert canonical(prod)!=canonical(products[0]),"source mutation did not change compiler product"
                mutated,ev=build(prod,dirs[1]/"mutated-compiler",dirs[1],"rule-mutated")
                observed=compile_by(mutated,inputs,dirs[1],"rule-observed")
                assert observed!=original and a.mutation_value in canonical(observed).decode(),(original,observed)
                again=compile_by(mutated,changed,dirs[1],"rule-fixedpoint")
                assert canonical(again)==canonical(prod),"mutated compiler not at new fixed point"
                summary["compiler_rule_mutation"]={"old_diagnostic":original,"new_diagnostic":observed,"artifact":ev,"new_fixed_point":True}
            else:summary["compiler_rule_mutation"]="UNVERIFIED: provide exact frozen compiler path and exercising input"
            summary["passed_wave1"]=True
            summary["passed_full_gate"]=(summary["recursive_multi_exit"]["status"]=="passed" and isinstance(summary["compiler_rule_mutation"],dict))
            summary["passed"]=summary["passed_full_gate"]
    finally:
        (OUT/"contract-stage12-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
        (OUT/"contract-stage12-raw.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in log))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
