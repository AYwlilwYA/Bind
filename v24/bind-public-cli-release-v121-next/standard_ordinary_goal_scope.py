"""Exact ordinary graph authorities admitted for read-only goal tooling.

No subclass wildcard, capability grant, history rewrite, or repair authorization.
Original engine verifies the accepted canonical source, derived IR and Gate pins.
"""
import importlib
from experiments.object_view import need
from standard_goal_workflow import prior,raw
CONTROL='standard-0.1-workbench-direct-control-clipboard'
GRAPH='standard-0.1-workbench-direct-graph-move'
PINS={'standard_graph_move': '78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433', 'standard_signature_lifecycle': '5052a1b241ab12e7d79e1f3c8acd749f17c0dd2cc264cd88a33bbbf4e64fb5c2', 'standard_control_clipboard_project': '2b19ae194a1acba0bdc0da963832dd9e3a95c2fd89babba6c2d441f800f5e07e', 'standard_existing_definition_project': '26be3628ef4d4e17d7311b7969b20c13dd8e6d4bb8b445e182cfeb4dbd9a5dcc', 'standard_statement_project': '91582ac7dba4257077942bce860122c33b7c15f4b56914a10ce7a1406d4778ba', 'standard_definition_project': '36953f3c615b35971af3a9a5e9c60b2ee1561d8710e8f51fcb21d033b46d5a88', 'standard_direct_large': '2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08', 'standard_large_project': '8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae'}
def allowed(cfg):
 need(cfg['kind']=='flat'and cfg.get('edit_profile')in (CONTROL,GRAPH),'E_SCOPE','explicit exact ordinary control clipboard or graph move authority required')
 return cfg['edit_profile']

def verify(ws,snap):
 name=allowed(ws.c)
 profile=ws.impl.profile
 module='standard_graph_move'if name==GRAPH else 'standard_control_clipboard_project'
 selected=importlib.import_module(module)
 needed=set(PINS) if name==GRAPH else set(PINS)-{'standard_graph_move','standard_signature_lifecycle'}
 need(all(raw(importlib.import_module(m).__file__)==PINS[m]for m in needed),'E_ENGINE','exact existing ordinary authority component changed')
 need(type(profile)is selected.Profile and type(profile.engine)is selected.Engine,'E_ENGINE','exact paired ordinary profile and engine required')
 need(snap['relation_report']['editor_profile']==name and snap['source']['types']=={}and snap['source']['role_scope']==[]and getattr(ws.impl.policy,'execution',None)is None,'E_SCOPE','pure role-free exact accepted ordinary project only')
 engine=profile.engine
 need(raw(engine.core)==engine.core_sha==prior.FIXED and snap['gate']['pins']==engine.pins and snap['gate']['spec_sha']==ws.impl.policy.hash==snap['approved_spec_sha'],'E_PIN','accepted authority and actual engine/Gate/approval differ')
 engine.verify_pins();profile.verify_snapshot(snap)
 return {'editor_profile':name,'authority_module_sha256':PINS[module],'core_sha256':engine.core_sha,'scope':'read-only observation and existing independent GoalStore draft only; no program or approval mutations'}
