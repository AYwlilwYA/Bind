#!/usr/bin/env python3
"""Local JSONL context session, same CLI query and authority read each time.

Fixed source/workspace and optional exact pin; no writes, execution, or deltas.
Each line is an ordinary query request object. Diagnostics stay on stderr.
"""
import argparse,importlib.machinery,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
loader=importlib.machinery.SourceFileLoader('bind_context_cli',str(HERE/'bind'))
spec=importlib.util.spec_from_loader(loader.name,loader)
cli=importlib.util.module_from_spec(spec)
loader.exec_module(cli)
import reference_index

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--source',type=Path);g.add_argument('--workspace',type=Path)
    p.add_argument('--pin',type=Path)
    p.add_argument('--historical',action='store_true')
    p.add_argument('--stats',action='store_true',help='stderr only: derived cache statistics')
    a=p.parse_args()
    common=['--source',str(a.source)] if a.source else ['--workspace',str(a.workspace)]
    if a.pin:common+=['--pin',str(a.pin)]
    if a.historical:common+=['--historical']
    if a.historical and not a.pin:p.error('--historical requires an explicit pin')
    old=sys.argv
    try:
        for line in sys.stdin:
            try:
                r=json.loads(line)
                cli.need(isinstance(r,dict) and r.get('relation')=='context' and 'select'in r and 'delta'not in r,'E_SCOPE','read-only selected context queries only')
                cli.need(isinstance(r.get('expected_source_sha256'),str),'E_PIN','session needs exact expected source SHA each line')
                sys.argv=[str(HERE/'bind'),'query',*common,'--request',cli.canon(r).decode()]
                value,rc=cli.main()
            except (cli.Error,OSError,ValueError,KeyError,TypeError,RuntimeError) as e:
                value={'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)}
            except Exception as e:
                if not hasattr(e,'code'):raise
                value={'ok':False,'code':e.code,'error':str(e)}
            print(cli.canon(value).decode(),flush=True)
            if a.stats:print(json.dumps(reference_index.stats(),sort_keys=True),file=sys.stderr,flush=True)
    finally:sys.argv=old

if __name__=='__main__':main()
