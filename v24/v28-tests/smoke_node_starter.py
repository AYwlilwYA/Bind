#!/usr/bin/env python3
"""Fresh synthetic V28 starter verification; no existing project is modified."""
import hashlib,json,os,sqlite3,subprocess,sys,tempfile
from pathlib import Path
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def rows(db):
    with sqlite3.connect(db) as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall() for t in ('head','history','approved')}
def main():
    root=Path(sys.argv[1]).resolve()
    cli=root/'bind-public-cli-release-v28-next/bind'
    if not cli.is_file():cli=root/'bind-public-cli-release-v24-next/bind'
    assert cli.is_file(), 'expected an installed V28 or source preview with exact stable default core'
    def go(*args,fail=None):
        r=subprocess.run([str(cli),*map(str,args)],text=True,capture_output=True,timeout=120)
        assert r.stdout,(r.returncode,r.stderr)
        x=json.loads(r.stdout)
        if fail:assert r.returncode and not x['ok'] and x['code']==fail,x
        else:assert r.returncode==0 and x['ok'],x
        return x
    with tempfile.TemporaryDirectory(prefix='bind-v28-new-starter-') as temp:
        d=Path(temp);hello=d/'hello';add=d/'add'
        go('new-project','--template','hello','--directory',hello)
        assert go('run','--source',hello/'main.bind.json')['core']['value']=='hello bind'
        go('new-project','--template','add','--describe','--edit-profile','node-edit-v1')
        go('new-project','--template','add','--directory',add,'--edit-profile','node-edit-v1',fail='E_POLICY')
        assert not add.exists()
        new=go('new-project','--template','add','--directory',add,'--edit-profile','node-edit-v1','--demo-policy','add-three-cases-v1')
        assert len(new['initial_gate']['passed_case_ids'])==3 and not new['user_real_business_approval']
        w=add/'workspace.json';pin=add/'program-pin.json';db=add/'project.sqlite'
        r=go('run','--workspace',w,'--args','{"a":2,"b":3}')
        assert r['core']['value']==5
        # Node evidence receipt written from actual query; no guessed ID.
        x=go('query','--workspace',w,'--pin',pin,'--request',canon({'relation':'node-list','definition_id':'add','max_bytes':4096}))
        original=rows(db)
        st=next(n for n in x['nodes'] if n['kind']=='stmt')
        def node(i,p=pin,fail=None):
            return go('query','--workspace',w,'--pin',p,'--request',canon({'relation':'node','node_id':i,'max_bytes':4096}),fail=fail)
        def edit(req,p,fail=None):
            cmd=['--workspace',w,'--pin',p,'--request',canon(req)]
            preview=go('preview',*cmd)['preview']
            return go('commit',*cmd,'--preview-token',preview['preview_token'],fail=fail)
        v=node(st['node_id'])['node']
        ins={'op':'insert_before','node_id':v['node_id'],'old_node_sha':v['node_sha'],'block_id':v['block_id'],'value':{'op':'bind','target':'audit','value':{'op':'const','value':0}}}
        a=edit(ins,pin);p2=add/'pin2.json';p2.write_text(canon(a['program']))
        shifted=node(v['node_id'],p2)['node'];assert shifted['path']==['body',1] and shifted['node_sha']==v['node_sha']
        audit=node(shifted['previous_node_id'],p2)['node']
        b=rows(db)
        wrong={'op':'replace_node','node_id':shifted['node_id'],'old_node_sha':shifted['node_sha'],'value':{'op':'end','value':{'op':'const','value':999}}}
        edit(wrong,p2,fail='E_VALIDATOR');assert rows(db)==b
        expr=shifted['value']['value'];expr['args'].reverse()
        good={**wrong,'value':{'op':'end','value':expr}}
        y=edit(good,p2);p3=add/'pin3.json';p3.write_text(canon(y['program']))
        audit=node(audit['node_id'],p3)['node']
        delete={'op':'delete_node','node_id':audit['node_id'],'old_node_sha':audit['node_sha'],'block_id':audit['block_id']}
        z=edit(delete,p3);p4=add/'pin4.json';p4.write_text(canon(z['program']))
        node(audit['node_id'],p4,fail='E_ID_RETIRED')
        assert rows(db)['approved']==original['approved'] and len(rows(db)['history'])==len(original['history'])+3
        assert go('run','--workspace',w,'--pin',p4,'--args','{"a":2,"b":3}')['core']['value']==5
        print(json.dumps({'ok':True,'starter_created':True,'hello':'hello bind','add_result':5,'node_stable_after_insert':True,'bad_business':'E_VALIDATOR','retired':'E_ID_RETIRED','final_revision':z['program']['revision'],'approved_unchanged':True,'scope':'actual public CLI with original limited synthetic practice policy'},ensure_ascii=False))
if __name__=='__main__':main()
