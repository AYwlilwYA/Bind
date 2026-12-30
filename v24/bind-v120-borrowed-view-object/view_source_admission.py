"""Pin exact current Bind standard source and checked IR, derive explicit ABI
metadata without executing host memory or emitting an object.
"""
import pathlib,sys,subprocess,json,hashlib,tempfile
from view_admission import need,admit,independent,canon,sha,SPAN,VIEW,MAX_LENGTH,CORE
DIRECT='1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769'
def prepare(root,cli,source,expected):
 root=root.resolve();cli=cli.resolve();source=source.resolve()
 need(cli.is_file()and cli.parent.parent==root and cli.name=='bind','actual current kit CLI')
 raw=source.read_bytes();g=json.loads(raw);need(sha(canon(g))==expected and g.get('schema')=='bind-standard-bundle-v0.1'and g.get('port_encoding')=='direct-static-v1','exact current standard source')
 dpath=cli.parent/'direct_translation_candidate.py';need(sha(dpath.read_bytes())==DIRECT,'exact direct source constructor')
 sys.path[:0]=[str(cli.parent),str(root/'bind-object-model-v30-next'),str(root/'bind-object-model-unify')]
 import direct_translation_candidate as d
 need(pathlib.Path(d.__file__).resolve()==dpath.resolve(),'exact helper path')
 pre=subprocess.run([cli,'check','--standard','bind-0.1','--source',source],capture_output=True,timeout=60);r=json.loads(pre.stdout)
 need(pre.returncode==0 and r.get('ok') and r.get('status')=='standard_source_checked_not_business_accepted'and r.get('program',{}).get('source_sha256')==expected and r.get('core',{}).get('independent_transport_verified')and r.get('business_accepted')is False and r.get('workspace_created')is False,'actual standard preflight')
 wire=canon(d.checked_transport_for_target(g));need(sha(wire)==r['transport_source_sha256'],'actual current exact transport')
 co=root/'bind-v37-flow-fix/bind-core-flow-fix';need(sha(co.read_bytes())==CORE,'exact original independent checker')
 with tempfile.TemporaryDirectory(prefix='bind-borrowed-source-admission-')as td:
  w=pathlib.Path(td)/'wire.json';w.write_bytes(wire);z=subprocess.run([co,'translate',w,'--expect-source-sha',sha(wire)],capture_output=True,timeout=60);x=json.loads(z.stdout)
  need(z.returncode==0 and x.get('ok')and x.get('independent_transport_verified'),'actual original core translate')
  checked=canon(x['ir']);need(sha(checked)==x['checked_ir_sha256']==r['core']['checked_ir_sha256'],'actual original independent IR exact')
  independent(root,checked);p,st,peak,frame=admit(root,checked)
 # Stable PortID -> current exact checked carrier name, type and slot bijection.
 e=g['entry'];pname=e['package']+'@'+e['version'];fid=pname+'::'+e['def']
 f=p['functions'][0];need(f['id']==fid,'actual entry identity')
 sd=next(q for q in g['packages']if q['id']==e['package']and q['version']==e['version'])['defs'][e['def']]
 byname={v['abi_name']:(k,v['type'])for k,v in sd['ports'].items()}
 need(len(byname)==len(sd['ports'])==len(f['ports']) and f['returns']==sd['returns'],'exact stable checked port bijection')
 ports=[]
 for z in f['ports']:
  need(z['id']in byname and byname[z['id']][1]==z['type'],'exact checked carrier type')
  k,t=byname[z['id']];need(k.startswith('port:') and k[5:].isdigit() and str(int(k[5:]))==k[5:]and int(k[5:])>0,'canonical stable PortID')
  ports.append({'port_id':k,'checked_slot':z['slot'],'abi_name':z['id'],'type':t,'external_carriers':['const uint8_t*','uint64_t length']if t==SPAN else['uint64_t']})
 ports.sort(key=lambda y:int(y['port_id'][5:]))
 base=[z for z in ports if z['type']==SPAN];need(len(base)==1 and sd['returns']==VIEW,'exact sole borrowed input and terminal view type')
 need(source.read_bytes()==raw,'source changed')
 return checked,{'ok':True,'source_sha256':expected,'checked_ir_sha256':sha(checked),'function_id':fid,'ports_by_stable_id':ports,'view_base_port_id':base[0]['port_id'],'view_layout':{'size':16,'alignment':8,'fields':[{'name':'data','type':'const uint8_t*','offset':0},{'name':'length','type':'uint64_t','offset':8}],'graph_fields':['length','offset']},'max_bytes_per_borrowed_span':MAX_LENGTH,'current_preflight_business_accepted':False,'bound_frame_bytes':frame,'operand_peak':peak,'native_artifact_created':False,'abi_status_codes':{'value':0,'overflow':1,'budget':2,'bad_argument':3,'divide_zero':4,'bounds':5},'one_read_only_span_only':True,'returned_view_borrows_same_input_storage':True,'caller_must_provide_valid_stable_memory':True}
if __name__=='__main__':
 try:
  root,cli,source=map(pathlib.Path,sys.argv[1:4]);_,r=prepare(root,cli,source,sys.argv[4]);print(canon(r).decode())
 except Exception as e:print(canon({'ok':False,'error':str(e),'native_artifact_created':False}).decode());raise SystemExit(1)
