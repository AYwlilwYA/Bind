"""Read-only structural inspection of actual compiler graph. No lowering.
The map is derived from the same editable source objects, not a manually
maintained call graph; it is evidence of navigability, not proof of correctness.
"""
import argparse,collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"stage2-evidence"
def inspect(path):
    g=json.loads(path.read_text());defs=g["defs"];callers=collections.defaultdict(set)
    rows=[]
    def walk(x,p,row):
        if isinstance(x,dict):
            op=x.get("op")
            if isinstance(op,str):row["op_counts"][op]+=1
            if op=="prim":row["primitives"][x["name"]]+=1
            if op=="call":
                target=x.get("target");row["calls"].append({"path":p,"target":target,"stable_ports":[x.get("port") for x in x.get("args",[])]})
                if isinstance(target,str):callers[target].add(row["id"])
            for k,v in x.items():walk(v,p+[k],row)
        elif isinstance(x,list):
            for i,v in enumerate(x):walk(v,p+[i],row)
    for ident,f in sorted(defs.items()):
        row={"id":ident,"params":f.get("params"),"type_params":f.get("type_params",[]),"returns":f.get("returns"),"exit_labels":f.get("exits",["value"]),
             "body_nodes":len(f.get("body",[])),"op_counts":collections.Counter(),"primitives":collections.Counter(),"calls":[]}
        walk(f.get("body",[]),["defs",ident,"body"],row);rows.append(row)
    for row in rows:row["callers"]=sorted(callers[row["id"]])
    visited=set();todo=[g["entry"]]
    while todo:
        ident=todo.pop()
        if ident in visited or ident not in defs:continue
        visited.add(ident)
        todo.extend(x["target"] for r in rows if r["id"]==ident for x in r["calls"] if isinstance(x["target"],str))
    return {"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size,
            "entry":g["entry"],"definitions":len(defs),"reachable_static_definitions":len(visited),"definitions_detail":rows,
            "missing_static_targets":sorted({x["target"] for r in rows for x in r["calls"] if isinstance(x["target"],str) and x["target"] not in defs})}
def main():
    p=argparse.ArgumentParser();p.add_argument("files",nargs="*",type=pathlib.Path,default=[]);a=p.parse_args()
    paths=a.files or sorted((ROOT/"compiler").glob("*.json"))
    result=[inspect(x) for x in paths if isinstance(json.loads(x.read_text()).get("defs"),dict)]
    (OUT/"contract-compiler-structure.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    for x in result:print(f"{x['file']}: {x['definitions']} defs ({x['reachable_static_definitions']} static reachable), {x['bytes']} bytes, missing={x['missing_static_targets']}")
if __name__=="__main__":main()
