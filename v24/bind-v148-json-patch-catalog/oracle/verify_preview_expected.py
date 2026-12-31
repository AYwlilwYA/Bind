"""Independent fixture-only Python reference. Not Bind execution or an authority."""
import argparse,hashlib,importlib.util,json,pathlib,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def case(t,v):return {'case':t,'value':v}
def kind(v):
    return {type(None):'null',bool:'bool',int:'i64',str:'text',list:'array',dict:'object'}[type(v)]
def model_patch_validate(reference,a):
    result=reference.apply(a['target_text'],a['patch_text'])
    if 'Error' in result:return case('PatchError',result['Error'])
    candidate=result['Ok'];d=reference.parse(candidate['json']);rules=a['rules'];issues=[]
    # Only independently specified fixture subset: root keys, one required field,
    # i64 range, UTF8 text byte length, exact bool type. Not generic JSON Schema.
    for i,r in enumerate(rules):
        ch=r['check'];t=ch['case'];v=ch['value']
        if t in ('I64Range','TextBytes') and v['min']>v['max']:
            return case('ValidationError',case('Rule',{'reason':'reversed_bounds','rule':i,'step':-1}))
    for i,r in enumerate(rules):
        ch=r['check'];t=ch['case'];v=ch['value'];path=r['path']
        def issue(path,k,a,e):issues.append({'rule':i,'path':path,'kind':k,'actual':a,'expected':e,'detail':''})
        if t=='ObjectKeys':
            need(path==[] and type(d)is dict,'fixture root')
            for key in sorted(d):
                if key not in v:issue('/'+key.replace('~','~0').replace('/','~1'),'unknown_field',key,'allowed field')
            continue
        need(len(path)==1 and path[0]['case']=='Field'and r['required'] and type(d)is dict,'fixture path only')
        key=path[0]['value'];need(key in d,'fixture exercises existing fields only');a=d[key];ptr='/'+key
        if t=='I64Range':
            if type(a)is not int:issue(ptr,'type',kind(a),'i64')
            elif not v['min']<=a<=v['max']:issue(ptr,'range',str(a),str(v['min'])+'..'+str(v['max']))
        elif t=='TextBytes':
            need(type(a)is str and v['min']<=len(a.encode())<=v['max'],'fixtures valid name')
        elif t=='Type':need(v=='bool'and type(a)is bool,'fixtures valid enabled')
        else:raise ValueError('outside fixture reference scope')
    return case('Invalid',issues) if issues else case('Ready',candidate)
def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'isolated reference only')
    p=argparse.ArgumentParser();p.add_argument('--patch-reference',type=P,required=True);p.add_argument('--policy',type=P,required=True);a=p.parse_args()
    ref=a.patch_reference.resolve(strict=True);need(H(ref.read_bytes())=='0684aae74b93d3ca27e77a9693aef4d6d192af0a8338b4aff379facc058366ea','exact previously public independent patch reference')
    b=a.policy.read_bytes();need(H(b)=='8ebfdfad4d58dcc7ed126637053100b7d56513339e358eaf2c6197a334ec0438','exact independent synthetic draft')
    spec=importlib.util.spec_from_file_location('own_independent_patch',ref);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    q=json.loads(b);need(len(q['cases'])==8,'exact cases')
    for r in q['cases']:need(model_patch_validate(m,r['args'])==r['expected'],'independent mismatch: '+r['id'])
    print(json.dumps({'ok':True,'independent_cases':8,'bind_execution':False,'approval_granted':False},sort_keys=True))
if __name__=='__main__':main()
