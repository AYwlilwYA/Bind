"""Exact standard pure transport admission; retained independent old engine and Gate."""
from typed_bundle_profile import BundleEngine,eligibility,sha,need
from pathlib import Path
from flat_profile import file_sha
class PureEngine(BundleEngine):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);p=Path(__file__).resolve();self.components["standard_pure_transport"]=p;self.pins["standard_pure_transport"]=file_sha(p);self.verify_pins()
    def prepare(self,source,revision):
        root,origins=eligibility(source);ck=self.call(source,revision,'check');tr=self.call(source,revision,'translate');ir=tr['ir'];ih=ck['checked_ir_sha256']
        need(type(ir.get('schema'))is int and ir['schema'] in (1,4,5),'E_PIN','exact admitted checked IR schema')
        fields={'entry','functions','imports','schema'}
        if ir['schema']==5:fields|={'constraints','atomic_regions','source_schema'}
        need(set(ir)==fields and (ir['schema']!=5 or (ir['constraints']==[] and ir['atomic_regions']==[] and type(ir['source_schema'])is int and ir['source_schema']in (1,2))),'E_PIN','exact pure IR wire fields')
        need(sha(ir)==ih==tr['checked_ir_sha256'] and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and isinstance(ir.get('functions'),list)and ir.get('imports')==[],'E_PIN','actual independent pure checked IR transport differs')
        need(all(f['id']in origins and f['effect_mask']==0 and f['requires_atomic']is False and f['may_pause']is False for f in ir['functions']),'E_SCOPE','reachable checked functions must be pure ordinary bundle definitions')
        proj={'source_sha256':sha(source),'engine_sha256':self.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':ih,'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(v['section']=='defs'for v in origins.values()),'checked_function_count':len(ir['functions'])}
        return {'check':ck,'projection':proj,'impact':self.policy.impact(proj),'revision':revision,'source_sha256':sha(source)}
