"""Bounded immutable exact direct-source local incoming/outgoing postings.
No new semantic traversal, dynamic dispatch inference, graph authority or approval.
Existing original adapter renders identical public authority pages.
"""
from pathlib import Path
from types import MappingProxyType
import importlib,json,os
from standard_atomic_leaf_batch_session import need,canon,sha,file_guard
# Exact original projection and direct import closure used by the original
# adapter (plain locked branch only), plus its original object view error type.
COMPONENTS={
 'standard_context_adapter':('standard_context_adapter.py','1ac65d5fd71ce9ebc92b7d3b86b12c2d9c667d089b9a2dfbdee5c3d97dd99143'),
 'standard_special_metadata':('standard_special_metadata.py','30fb1b5c76a7b1f98f0f98cbc1b31da499ae5b06d10596567f22b7e17161a868'),
 'context_graph_runtime':('context_graph_runtime.py','57549bd6ad9967f118f30c71d155cd023d40b1039a26b39de7c9f4ab3edfe465'),
 'standard_lock_metadata':('standard_lock_metadata.py','175c44a50801d2f366db527d421df789dbb0e15fb283aee6756758556fc3a546'),
 'statement_history_index':('statement_history_index.py','b58c8b99535a66576a359b48662527e59fd35ef7d503882db5a3d1a525b82a50'),
 'definition_lifecycle_index':('definition_lifecycle_index.py','6e996418b97e0fbdcd08f3b6a097d17af03bbbadbaf021d86afecb6335a51f50'),
 'copy_provenance_index':('copy_provenance_index.py','b12d79878eba57882fedccdc4cda01239b3dcbdcfe543983f1868ada8dfcae98'),
 'cross_copy_provenance_index':('cross_copy_provenance_index.py','b7be71a1d6abc289e0913b2d16543498161853b3a06c0b07cc50899c8e66fdbd'),
 'static_signature_index':('static_signature_index.py','dfce6d62351a4f4724a509eec1c2edacc81b9bbc8cab8e876fed1f7960d5208a'),
 'graph_move_history_index':('graph_move_history_index.py','23a9051b128002103dae6a7038eb25bbd6050638ca1af43eab67ad4441189fa8'),
 'multi_entry_history_index':('multi_entry_history_index.py','1b7a4e5ec46dac1f9be7d7b856623b67c62dfc153b6532ff17521d9f26cdc4ac'),
 'query_object_view':('../bind-object-model-v30-next/query_object_view.py','9709ee35dbdf40c98eff0481c73d9d3cd27a6ec255b8e92c9c917fc127aa7681'),
 'experiments.object_view':('../bind-object-model-unify/experiments/object_view.py','9f1cbc7d029493edec53f93208052bc21d947b7399b9a1d794f3eea8f8881b4c'),
}
MAX_ROWS=4096
MAX_BYTES=4*1024*1024
RELATIONS=('incoming','outgoing')
def components(cli):
    root=Path(cli).parent
    paths={name:Path(os.path.normpath(root/path)).absolute()for name,(path,_)in COMPONENTS.items()}
    need(all(p==p.resolve()for p in paths.values()),'E_ENGINE','original reference module locators must be real exact paths')
    states={p:file_guard(p)for p in paths.values()}
    need(all(states[paths[n]][1]==v[1]for n,v in COMPONENTS.items()),'E_ENGINE','exact original reference projection components')
    for n,p in paths.items():
        m=importlib.import_module(n);need(Path(m.__file__).resolve()==p and file_guard(p)==states[p],'E_ENGINE','original reference component path/identity differs')
    return importlib.import_module('standard_context_adapter'),states

def validate_request(adapter,program,ids,req):
    need(type(req)is dict and req.get('relation')in RELATIONS,'E_QUERY','only explicit incoming/outgoing original reference pages')
    cap,limit,off=adapter.request(req)
    need('expected_index_context_sha256'not in req,'E_QUERY','use original authority context pin')
    need(req['select'] in ids,'E_REFERENCE','exact canonical original DefID absent')
    need(req.get('expected_source_sha256',program['source_sha256'])==program['source_sha256'],'E_STALE','exact canonical original source differs')
    return cap,limit,off

class Directory:
    def __init__(self,adapter,snapshot,program,ids,certificate):
        need(sha(snapshot)==program['snapshot_sha256'],'E_PIN','exact current original snapshot')
        obs=adapter.observe(snapshot['source'],snapshot,adapter.LOCKED)
        ev=obs['evidence'];cov=obs['coverage'];ds=frozenset(obs['origins'])
        need(ds==frozenset(ids) and ev['canonical_source_sha256']==program['source_sha256'] and ev['stored_gate_sha256']==certificate['stored_gate_sha256'] and ev['approved_spec_sha256']==certificate['approved_policy_sha256'] and ev['identity_registry_sha256']==certificate['identity_registry_sha256'] and ev['library_lock']['stored_lock_provenance_sha256']==certificate['library_lock_provenance_sha256']  ,'E_PIN','exact original reference authority evidence')
        need(len(obs['rows'])<=MAX_ROWS,'E_BUDGET','bounded original reference row directory')
        inc,out=adapter.adjacency(obs)
        postings={}
        for rel,table in [('incoming',inc),('outgoing',out)]:
            for f,rows in table.items():
                need(f in ds and all((e['owner']==f if rel=='outgoing' else e['target']==f and e['target_status']=='present_source')for e in rows),'E_PIN','exact original reference posting scope')
                postings[rel,f]=canon(rows)
        cb,eb=canon(cov),canon(ev)
        need(sum(map(len,postings.values()))+len(cb)+len(eb)<=MAX_BYTES,'E_BUDGET','bounded immutable original reference directory')
        self._adapter=adapter;self._program=canon(program);self._ids=ds;self._coverage=cb;self._evidence=eb;self._posts=MappingProxyType(postings)
    def page(self,program,req):
        need(canon(program)==self._program,'E_STALE','exact accepted reference directory Pin')
        cap,limit,off=validate_request(self._adapter,program,self._ids,req)
        rel=req['relation'];select=req['select'];cov=json.loads(self._coverage);ev=json.loads(self._evidence)
        rows=json.loads(self._posts.get((rel,select),b'[]'))
        rendered=self._adapter.render_rows(select,rel,None,rows if rel=='incoming'else [],rows if rel=='outgoing'else [])
        ctx=sha([program,rel,select,rendered,cov,None])
        need((off==0 or req.get('expected_context_sha256')==ctx)and req.get('expected_context_sha256',ctx)==ctx,'E_STALE','exact canonical authority context differs')
        q={'relation':rel,'selection':select,'context_sha256':ctx,'coverage':cov,'scope':'single_accepted_direct_standard_source_explicit_references_only','evidence':ev}
        return self._adapter.page({'ok':True,'program':program,'standard':'bind-0.1','query':q},rendered,cap,limit,off)
