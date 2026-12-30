"""Future test-only transport. Never imported by lower.py; expected model input is used ONLY for later comparison, not graph generation. This file has not been executed in source-only phase."""
import json,pathlib,hashlib,sys
P=pathlib.Path
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def tv(bits,x,signed=False):
 assert type(x)is int and (-(1<<(bits-1))<=x<(1<<(bits-1)) if signed else 0<=x<(1<<bits))
 return {'type':{'kind':'int','bits':bits,'signed':signed},'bits_hex':format(x%(1<<bits),f'0{bits//4}x')}
def state(s):
 return {'n':tv(64,s['n']),'values':[{'tag':tv(8,x['tag']),'bits':tv(64,x['bits']),'bytes':x['bytes'],'size':tv(64,x['size'])}for x in s['values']]}
def arg(m,handle=False):
 d=bytes.fromhex(m['data_hex']);assert len(d)<=4096 and 0<=m['size']<=4096 and (not m['present']or len(d)==m['size'])
 return {'kind':tv(32,m['kind']),'present':m['present'],'size':tv(64,m['size']),'data':[tv(8,b)for b in d],'handle_present':handle}
def main():
 expected,proof,wire,out=map(P,sys.argv[1:])
 assert H(expected)=='28fcaeed33a4b2bd573ad902f3af70d0ce9c0e1993040ab2a6c1045982d91906' and H(wire)=='daa987943c303dfe242e7da765b2a8593cd79f0cf4ccb298b0122f35be3fd1a5'
 pr=json.loads(proof.read_bytes());roles=pr['formal_ports']['statement_args'];entry=pr['package']+'@1::'+pr['root']
 w=json.loads(wire.read_bytes()); pkg=w['packages'][0]; assert pkg['id']==pr['package']and w['entry']['def']==pr['root'] and set(roles.values())==set(pkg['defs'][pr['root']]['params'])
 assert roles=={n:'p_'+hashlib.sha256((pr['root']+'|port|'+n).encode()).hexdigest()[:32] for n in ('a','n','r','kind','p')}
 cs=json.loads(expected.read_bytes());assert len(cs)==165
 rows=[];c=[]
 for i,x in enumerate(cs):
  a=x['inputs'];r=a['result'];h=a['handle'];s=a['sql'];p=a['params'];k=i%11
  init={'n':(99+k*3)%257,'values':[{'tag':(31+j+k)%256,'bits':(0xA1B2C3D4E5F60708+j+257*k)%2**64,'bytes':{'region':0 if (j+k)%3==0 else 2,'offset':0 if (j+k)%3==0 else (j+k)%128},'size':900+j+k}for j in range(32)]}
  assert a['initial']==init
  port_values={'a':{'present':a['args_present'],'items':[arg({'kind':h['kind'],'present':False,'size':0,'data_hex':''},h['present']),arg(s),arg(p)]},'n':tv(64,a['n']),'r':{'present':a['result_present'],'kind':tv(32,r['kind']),'data_present':r['data_present'],'size':tv(64,r['size']),'handle_present':r['handle_present']},'kind':tv(32,a['expected_kind']),'p':state(init)}
  args={roles[n]:v for n,v in port_values.items()}
  rows.append({'id':x['id'],'entry':entry,'args':args,'expected':{'status':tv(32,x['expected']['status'],True),'state':state(x['expected']['state'])}})
  c.append(' '.join(map(str,[int(a['args_present']),a['n'],int(a['result_present']),a['expected_kind'],r['kind'],int(r['data_present']),r['size'],int(r['handle_present']),h['kind'],int(h['present']),s['kind'],int(s['present']),s['size'],s['data_hex']or'-',p['kind'],int(p['present']),p['size'],p['data_hex']or'-',k])))
 out.mkdir();(out/'inputs.txt').open('x').write('\n'.join(c)+'\n')
 (out/'cases.json').open('xb').write(can(rows))
if __name__=='__main__':main()
