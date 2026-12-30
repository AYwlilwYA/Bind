"""Finite strict ordinary source position grammar; existing operand-free break/continue. Not execution semantics."""
from flat_profile import need
RULES={
    'definition':{'params':'type_map','returns':'type','body':'block'},
    'type':{'list':'type','cell':'type','map':'type','record':'type_map','sum':'type_map','closure':'closure_type'},
    'match_arm':{'body':'block'},
    'closure_type':{'params':'type_map','returns':'type'},
    'edge':{'value':'expr'},
}
EXPR={
    'const':{},'ref':{},'call':{'args':'edges'},'closure':{'captures':'edges'},
    'invoke':{'value':'expr','args':'edges'},'record':{'fields':'expr_map','type':'type'},
    'variant':{'type':'type','value':'expr'},'attempt':{'value':'expr'},
    'list':{'items':'expr_list'},'prim':{'args':'expr_list'},
    'const_int':{'type':'type'},
    'int_binary':{'args':'expr_list'},'bit_binary':{'args':'expr_list'},
    'bit_unary':{'args':'expr_list'},'shift':{'args':'expr_list'},
    'int_compare':{'args':'expr_list'},'cast_int':{'value':'expr','to':'type'},
    'const_float':{'type':'type'},'float_binary':{'args':'expr_list'},
    'float_unary':{'args':'expr_list'},'float_compare':{'args':'expr_list'},'cast_numeric':{'value':'expr','to':'type'},
}
STMT={
    'break':{},'continue':{},
    'bind':{'value':'expr'},'end':{'value':'expr'},'emit':{'value':'expr','target':'expr'},
    'activate':{'cond':'expr','body':'block','else':'block'},'atomic':{'body':'block'},
    'match':{'value':'expr','cases':'match_arms'},
    'wait':{'timeout':'expr'},'join':{'group':'expr'},'spawn':{'group':'expr','args':'edges'},
}
# Exact ordinary grammar metadata. This is a source projection, not type checking.
# In strict reads, unknown semantic fields fail closed instead of reporting a
# complete scan while skipping a future operation-bearing field.
EXPR_META={
    'const':({'value'},set()),'ref':({'id'},set()),'call':({'target','args'},set()),
    'closure':({'target','captures'},set()),'invoke':({'value','args'},set()),
    'record':({'fields'},{'type'}),'list':({'items'},set()),'prim':({'name','args'},set()),
    'variant':({'type','case','value'},set()),'attempt':({'value'},set()),
    'const_int':({'type','bits_hex'},set()),'const_float':({'type','bits_hex'},set()),
    'int_binary':({'operator','overflow','args'},set()),'bit_binary':({'operator','args'},set()),
    'bit_unary':({'operator','args'},set()),'shift':({'operator','count_policy','args'},set()),
    'int_compare':({'operator','args'},set()),'cast_int':({'value','to','mode'},set()),
    'float_binary':({'operator','args'},set()),'float_unary':({'operator','args'},set()),
    'float_compare':({'operator','args'},set()),'cast_numeric':({'value','to','mode'},set()),
}
STMT_META={
    'break':(set(),set()),'continue':(set(),set()),
    'bind':({'target','value'},set()),'end':({'value'},{'reason','target'}),
    'emit':({'event','value'},{'target'}),'activate':({'mode','cond','body'},{'else'}),
    'atomic':({'body'},{'id'}),'match':({'value','cases'},set()),
    'wait':({'event','target'},{'timeout'}),'join':({'group','target'},set()),
    'spawn':({'group','target','args'},{'bind'}),
}
def exact_fields(node,required,optional,path):
    need(required<=set(node)<=required|optional,'E_SCOPE','unsupported/missing semantic fields at '+str(path))

def semantic_nodes(node,path=(),kind='definition',*,strict=False):
    if kind in ('block','expr_list','edges'):
        if strict:need(isinstance(node,list),'E_SCHEMA','expected ordered '+kind+' at '+str(path))
        if isinstance(node,list):
            for i,v in enumerate(node):yield from semantic_nodes(v,path+(i,),{'block':'stmt','expr_list':'expr','edges':'edge'}[kind],strict=strict)
        return
    if kind in ('expr_map','type_map','match_arms'):
        if strict:need(isinstance(node,dict),'E_SCHEMA','expected map '+kind+' at '+str(path))
        if isinstance(node,dict):
            for k,v in sorted(node.items()):yield from semantic_nodes(v,path+(k,),{'expr_map':'expr','type_map':'type','match_arms':'match_arm'}[kind],strict=strict)
        return
    if not isinstance(node,dict):
        if strict:need(kind=='type' and isinstance(node,str),'E_SCHEMA','expected semantic '+kind+' object at '+str(path))
        return
    yield path,kind,node
    if kind in ('stmt','expr'):
        table=EXPR if kind=='expr' else STMT;op=node.get('op')
        need(isinstance(op,str) and op in table,'E_SCOPE','unsupported semantic op for exact source traversal: '+str(op))
        rule=table[op]
        if strict:
            required,optional=(EXPR_META if kind=='expr' else STMT_META)[op]
            exact_fields(node,required|{'op'},optional,path)
    else:
        rule=RULES[kind]
        if strict:
            if kind=='definition' and 'body'in node:exact_fields(node,{'params','returns','body'},{'exits','type_params'},path)
            elif kind=='edge':exact_fields(node,{'port','value'},set(),path)
            elif kind=='match_arm':exact_fields(node,{'body'},{'bind'},path)
            elif kind=='closure_type':exact_fields(node,{'params','returns'},{'target','type_params'},path)
            elif kind=='type':
                keys=set(node)
                structural=(len(keys)==1 and keys<=set(rule))
                atom=((keys in ({'kind','bits','signed'},{'kind','bits'},{'kind'}) and isinstance(node['kind'],str)) or (keys in ({'resource'},{'alias'}) and isinstance(next(iter(node.values())),str)))
                need(structural or atom,'E_SCOPE','unsupported type projection at '+str(path))

    for k,t in rule.items():
        if k in node:
            if strict and kind=='stmt' and node.get('op')=='bind' and k=='value' and node[k] is None:continue
            yield from semantic_nodes(node[k],path+(k,),t,strict=strict)

