"""Read-only public typed match observation: exact V39 actual source+IR."""
import argparse,hashlib,json,subprocess
from pathlib import Path
from typed_match_evidence import CORE,SCHEMA,canon,sha,need,jmake,Evidence
def raw(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canon(x))
def run(core,source,args,output,trace_limit=2048):
    need(1<=trace_limit<=16384 and isinstance(args,dict),'explicit bounded trace and argument object required')
    need(raw(core)==CORE,'wrong exact V39 typed trace core')
    need(not output.exists(),'new output directory required');output.mkdir(parents=True)
    doc=json.loads(source.read_bytes());s=sha(doc);sr=raw(source)
    def cmd(tag,*a):
        q=subprocess.run([str(core),*map(str,a)],capture_output=True,timeout=30)
        (output/(tag+'.stdout')).write_bytes(q.stdout);(output/(tag+'.stderr')).write_bytes(q.stderr)
        x=json.loads(q.stdout);need(q.returncode==0 and x.get('ok'),str(x.get('code'))+': '+str(x.get('message')));return x
    t=cmd('translate','translate',source,'--expect-source-sha',s);ir=t['ir'];h=sha(ir);ip=output/'checked-ir.json';save(ip,ir)
    need(t['independent_transport_verified']and h==t['checked_ir_sha256'],'source checked IR pin differs')
    c=cmd('check-ir','check-ir',ip,'--expect-ir-sha',h,'--revision','1');need(c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'independent IR pin differs')
    opts=['--args',canon(args).decode(),'--trace-limit',trace_limit,'--revision','1','--typed-match-flow-trace']
    a=cmd('actual-source','run',source,'--expect-source-sha',s,*opts);b=cmd('actual-ir','run-ir',ip,'--expect-ir-sha',h,*opts)
    need(a['value']==b['value'] and a['steps']==b['steps'] and a['trace']['events']==b['trace']['events'],'actual source/IR event divergence')
    graphs=[]
    for k,p,d,x in [('source',source,s,a),('checked-ir',ip,h,b)]:
        lock={'core_sha256':CORE,'kind':k,'canonical_sha256':d,'raw_sha256':raw(p),'revision':1}
        j=jmake(lock,doc['entry'],args,x,trace_limit);g=Evidence(j,ir).report();save(output/(k+'-journal.json'),j);save(output/(k+'-causal.json'),g);graphs.append(g)
    need(graphs[0]['edges']==graphs[1]['edges']and graphs[0]['status']==graphs[1]['status'],'actual source/IR causal mismatch')
    need(raw(source)==sr and raw(core)==CORE,'source/core changed while observing')
    g=graphs[0];r={'ok':True,'schema':'bind.typed-match-observation-v1','status':g['status'],'core_sha256':CORE,'source_sha256':s,'checked_ir_sha256':h,'actual_value':a['value'],'actual_steps':a['steps'],'actual_events':g['trace_total_events'],'causal_edges':len(g['edges']),'actual_selected_cases':[{'case':e['case'],'payload':e['payload'],'payload_complete':e['payload_complete'],'definition':e['definition'],'pc':e['pc'],'context':e['context'],'seq':e['seq']}for e in a['trace']['events']if e['kind']=='match'],'payload_port_edges':[e for e in g['edges']if e['kind']=='payload_port_consumption'],'unknown_links':g['unknown_links'],'source_ir_events_equal':True,'business_approval':'not inferred','output':str(output)}
    save(output/'result.json',r);return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--core',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--args',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--trace-limit',type=int,default=2048);a=p.parse_args();print(canon(run(a.core,a.source,json.loads(a.args),a.output,a.trace_limit)).decode())
