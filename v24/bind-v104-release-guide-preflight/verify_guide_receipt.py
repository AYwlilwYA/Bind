#!/usr/bin/env python3
"""Release-engineering preflight: check the installed, pinned guide projection.
This does not issue approvals, re-run business cases, or change the program.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def selected_fields(module, schema, receipt, require_groups=()):
    # A declared group may be historical and absent from this release's receipt.
    # If present, no wrong typed or misspelled field may be silently hidden.
    checked={}
    for group in require_groups:
        if group not in schema['sections'] or group not in receipt:
            raise ValueError(f'required current fact group absent: {group}')
    for group, declaration in schema['sections'].items():
        if group not in receipt:
            continue
        actual=receipt[group]
        if not isinstance(actual,dict):
            raise ValueError(f'invalid receipt group: {group}')
        for field, kind in declaration.items():
            if field in actual and not module.fact_value(actual[field],kind):
                raise ValueError(f'invalid receipt fact type: {group}.{field}')
        if group in require_groups and set(actual)!=set(declaration):
            raise ValueError(f'current fact group fields not exact: {group}')
        checked[group]={field:actual[field] for field in declaration if field in actual}
    for topic, names in schema['topics'].items():
        expected={g:checked[g] for g in names if g in checked and checked[g]}
        if module.project_receipt_facts(receipt,schema,topic)!=expected:
            raise ValueError(f'guide projection mismatch: {topic}')
    return checked

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kit',type=Path)
    p.add_argument('--release',required=True)
    p.add_argument('--require-group',action='append',default=[])
    a=p.parse_args(); root=a.kit.resolve(strict=True)
    if not a.release.isdecimal():raise ValueError('numeric implementation version required')
    entry=root/f'bind-public-cli-release-v{a.release}-next'/'bind'
    sys.path.insert(0,str(entry.parent));import project_workflow_guide as g
    sc=root/'SCOPED-MANIFEST.json'; fm=entry.parent/'PACK-MANIFEST.json'; rp=root/'SCOPED-RECEIPT.json'
    scope=json.loads(sc.read_bytes());formal=json.loads(fm.read_bytes());receipt=json.loads(rp.read_bytes(),object_pairs_hook=g.distinct_pairs,parse_constant=g.invalid_constant)
    if scope['original_manifest_sha256']!=digest(fm) or receipt['fixed_scope_manifest_sha256']!=digest(sc) or receipt['original_manifest_sha256']!=digest(fm) or receipt['active_cli_sha256']!=digest(entry):
        raise ValueError('installed scope/receipt identity mismatch')
    schema,schema_sha=g.read_fact_schema(root,entry,formal['files'],scope['files'])
    if schema is None:raise ValueError('exact selected guide fact schema missing or rejected by actual parser')
    checked=selected_fields(g,schema,receipt,a.require_group)
    print(json.dumps({'ok':True,'release':a.release,'schema_sha256':schema_sha,'declared_groups':len(schema['sections']),'present_groups':len(checked),'required_groups':a.require_group,'topics_checked':len(schema['topics']),'scope':'release guide projection only; not authority, original business approval, or execution'},sort_keys=True))
if __name__=='__main__':main()
