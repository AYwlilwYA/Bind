"""Derived human projection, not another editable source or semantic catalog.
Canonical bilingual display metadata sourced from the static semantic team's
machine-readable projection; source graph supplies every actual operand,
stable slot/port, call edge, branch, loop and return order.
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PRIMS=json.loads((ROOT/"display/intrinsic-display-map.json").read_text())
CONTROL=json.loads((ROOT/"display/control-display.json").read_text())
def primitive_meta(name):
    canonical=PRIMS["aliases"].get(name,name)
    return PRIMS["canonical"].get(canonical,{}).get("display",{}).get("zh",{})
def control_meta(name):return CONTROL["source"].get(name,{}).get("zh",{})
def label(name):return control_meta(name).get("label",name)
def lit(value,limit=100):
    s=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return s if len(s)<=limit else s[:limit-1]+"…"
def edges(xs,depth):
    if not isinstance(xs,list):return "（无有效实参表）"
    return "，".join(str(x.get("port","?"))+" ← "+expr(x.get("value"),depth-1) for x in xs if isinstance(x,dict))
def expr(node,depth=6):
    if depth<0:return "…（展开源对象）"
    if not isinstance(node,dict):return lit(node)
    op=node.get("op")
    if op=="const":return lit(node.get("value"))
    if op=="ref":return str(node.get("id","?"))
    if op=="prim":
        name=node.get("name","?");m=primitive_meta(name)
        inputs=m.get("inputs",[])
        args=node.get("args",[])
        values=[]
        for i,x in enumerate(args):
            value=expr(x,depth-1)
            # Actual argument order remains source order; the catalog provides
            # static human-readable descriptions, not authored argument values.
            # Compact expression is easy to compare with conventional formula.
            values.append(value)
        return m.get("label",name)+"（"+"，".join(values)+"）"
    if op=="call":
        target=node.get("target","?");return label("call")+"「"+(target if isinstance(target,str) else lit(target))+"」（"+edges(node.get("args"),depth)+"）"
    if op=="invoke":return label("invoke")+"「"+expr(node.get("value"),depth-1)+"」（"+edges(node.get("args"),depth)+"）"
    if op=="closure":
        target=node.get("target","?");return label("closure")+"「"+(target if isinstance(target,str) else lit(target))+"」（"+edges(node.get("captures"),depth)+"）"
    if op=="list":return "［"+"，".join(expr(x,depth-1) for x in node.get("items",[]))+"］"
    if op=="record":return "｛"+"，".join(str(k)+" ← "+expr(v,depth-1) for k,v in node.get("fields",{}).items())+"｝"
    return label(str(op))+"（"+lit(node)+"）"
def detail_expr(node):
    if not isinstance(node,dict):return {"label":"数据","expression":lit(node)}
    if node.get("op")=="prim":
        name=node.get("name","?");m=primitive_meta(name);params=m.get("inputs",[]);args=node.get("args",[])
        return {"label":m.get("label",name),"stable_primitive":name,
          "inputs":[{"label":params[i] if i<len(params) else "输入 "+str(i+1),"expression":expr(x)} for i,x in enumerate(args)],
          "output":m.get("output","结果"),"meaning":m.get("meaning",""),"constraints":m.get("constraints",[]),"expression":expr(node)}
    return {"label":label(str(node.get("op"))),"expression":expr(node)}
def stmt(node):
    if not isinstance(node,dict):return {"line":"未知语句："+lit(node)}
    op=node.get("op")
    if op=="bind":
        if node.get("value") is None:return {"line":label(op)+"：解除 "+str(node.get("target"))+" 的绑定"}
        return {"line":expr(node.get("value"))+"  →  "+str(node.get("target")),"control":label(op)}
    if op=="end":
        reason=node.get("reason")
        return {"line":expr(node.get("value"))+"  →  返回值"+(f"（{reason}）" if reason else ""),"control":label(op)}
    if op=="activate":
        mode=node.get("mode");name="activate."+str(mode)
        return {"line":label(name)+"："+expr(node.get("cond")),"condition":detail_expr(node.get("cond")),
                "control":label(name),"body":[stmt(x) for x in node.get("body",[])],
                "alternative":[stmt(x) for x in node.get("else",[])],
                "alternative_label":"否则" if mode=="once" else "结束分支（若声明）"}
    if op=="atomic":return {"line":label(op),"body":[stmt(x) for x in node.get("body",[])]}
    if op=="spawn":return {"line":label(op)+"「"+str(node.get("target"))+"」（"+edges(node.get("args"),6)+"） → "+str(node.get("bind","任务票据"))}
    if op=="wait":return {"line":label(op)+"「"+str(node.get("event"))+"」"+("，等待期限 "+expr(node["timeout"]) if "timeout" in node else "")+" → "+str(node.get("target"))}
    if op=="join":return {"line":label(op)+"："+expr(node.get("group"))+" → "+str(node.get("target"))}
    if op=="emit":return {"line":label(op)+"「"+str(node.get("event"))+"」 ← "+expr(node.get("value"))}
    return {"line":label(str(op))+"："+lit(node)}
def flow(definition):
    def with_paths(nodes,prefix):
        result=[]
        for i,node in enumerate(nodes):
            path=prefix+[i];item=stmt(node);item["path"]=path
            if "body" in item:item["body"]=with_paths(node.get("body",[]),path+["body"])
            if "alternative" in item:item["alternative"]=with_paths(node.get("else",[]),path+["else"])
            result.append(item)
        return result
    return {"inputs":[{"port":k,"type":v} for k,v in definition.get("params",{}).items()],
       "returns":definition.get("returns"),"steps":with_paths(definition.get("body",[]),["body"])}
