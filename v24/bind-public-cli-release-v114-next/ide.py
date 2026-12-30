#!/usr/bin/env python3
"""Local Bind IDE shell: registered projects, direct object inspection/run and Studio preview.
Catalog is local user-authored configuration, never editable through web requests.
"""
from __future__ import annotations
import argparse, json, sys, threading, webbrowser
from pathlib import Path
import studio

class IDE:
    def __init__(self,catalog:Path,out=print):
        self.out=out
        self.catalog=catalog.resolve()
        doc=studio.read_json(self.catalog, 64*1024)
        studio._require(isinstance(doc,dict) and set(doc)=={'schema','projects'} and doc['schema']=='bind-ide-catalog-v1','项目目录 schema 无效')
        projects=doc['projects']
        studio._require(isinstance(projects,list) and 1<=len(projects)<=32,'项目目录须包含1至32个项目')
        self.specs={};self.servers={};self.current=None;self.session=None
        for p in projects:
            studio._require(isinstance(p,dict) and set(p)=={'id','label','kind','path','allow_run','allow_commit'},'项目字段无效')
            pid=p['id']
            studio._require(isinstance(pid,str) and 1<=len(pid)<=64 and pid.isascii() and all(c.isalnum() or c in '_-' for c in pid) and pid not in self.specs,'项目ID无效或重复')
            studio._require(isinstance(p['label'],str) and 1<=len(p['label'])<=128 and all(c.isprintable() for c in p['label']),'项目名无效')
            studio._require(p['kind'] in ('workspace','source') and isinstance(p['path'],str) and 1<=len(p['path'])<=4096,'项目路径或类型无效')
            studio._require(type(p['allow_run'])is bool and type(p['allow_commit'])is bool,'授权必须明确为布尔值')
            studio._require(not p['allow_commit'] or p['kind']=='workspace','普通源对象不可直接发布','E_READONLY')
            path=(self.catalog.parent/p['path']).resolve()
            studio._require(path.is_file(),'项目源或工作区配置不存在')
            self.specs[pid]={**p,'path':path}
    def projects(self):
        return [{'id':p['id'],'label':p['label'],'kind':p['kind'],'allow_run':p['allow_run'],'allow_commit':p['allow_commit'],'selected':p['id']==self.current}for p in self.specs.values()]
    def ensure(self,pid):
        studio._require(pid in self.specs,'没有此注册项目','E_SCOPE')
        if pid not in self.servers:
            p=self.specs[pid];args=['--'+p['kind'],str(p['path'])]
            if p['allow_run']:args+=['--allow-run']
            if p['allow_commit']:args+=['--allow-commit']
            s=studio.make_server(studio.parser().parse_args(args))
            # Each registered project gets an isolated loopback origin and
            # independent Studio token. Never route requests by a browser path.
            t=threading.Thread(target=s.serve_forever,daemon=True)
            t.start();self.servers[pid]=(s,t)
        return self.servers[pid][0]
    def _server(self):
        studio._require(self.current is not None,'先 open 一个注册项目','E_SCOPE')
        return self.ensure(self.current)
    def open(self,pid):
        s=self.ensure(pid)
        with s.studio.lock:session=s.studio.session()
        # Do not switch selection if the actual workspace failed to load.
        self.current=pid;self.session=session
        return self.status()
    def status(self):
        studio._require(self.current is not None and self.session is not None,'没有已打开项目','E_SCOPE')
        return {'project':self.current,'label':self.specs[self.current]['label'],'pin':self.session['program'],'entry':self.session['entry'],'definitions_total':self.session['navigation']['total'],'allow_run':self.session['allow_run'],'allow_commit':self.session['allow_commit'],'web_url':self._server().origin}
    def refresh(self):
        return self.open(self.current)
    def functions(self,offset=0):
        studio._require(type(offset)is int and offset>=0,'分页偏移无效')
        s=self._server();pin=self.session['program']
        with s.studio.lock:x=s.studio.navigation(pin,offset)
        groups={}
        for r in x['rows']:
            o=r.get('origin',{});key='/'.join(str(k) for k in (o.get('package'),o.get('version'),o.get('module'))if k is not None) or '普通程序'
            groups.setdefault(key,[]).append({'id':r['id'],'kind':r.get('kind')})
        return {'pin':x['program'],'groups':groups,'next_offset':x['next_offset'],'total':x['total']}
    def definition(self,fid):
        s=self._server();pin=self.session['program']
        with s.studio.lock:x=s.studio.definition(pin,fid)
        # Display is a read-only projection from original source identity.
        # Return real ports, source locator and display blocks, never reconstruct code.
        return {'pin':x['program'],'definition':x['definition'],'display':x['display'],'constraints':x['constraints'],'notes':x['notes'],'references':x.get('outgoing')}
    def references(self,fid,relation,offset=0):
        s=self._server();pin=self.session['program']
        with s.studio.lock:return s.studio.references(pin,{'pin':pin,'select':fid,'relation':relation,'offset':offset})
    def run(self,args_json,budget=50000):
        s=self._server();pin=self.session['program']
        with s.studio.lock:
            return s.studio.run_current(pin,{'pin':pin,'args_json':args_json,'budget':None if self.session['run_fixed_budget'] else budget})
    def web(self,launch=False):
        url=self._server().origin
        # This local command is explicitly requested; normal web prints address.
        opened=webbrowser.open(url,new=2) if launch else False
        return {'url':url,'browser_launch_requested':launch,'browser_launch_result':opened}
    def close(self):
        for s,t in self.servers.values():
            s.shutdown();s.server_close();t.join(timeout=3)
        self.servers.clear()
    def command(self,line):
        cmd,_,rest=line.strip().partition(' ');rest=rest.strip()
        if cmd=='projects':return self.projects()
        if cmd=='open':return self.open(rest)
        if cmd=='status':return self.status()
        if cmd=='refresh':return self.refresh()
        if cmd=='functions':return self.functions(int(rest)if rest else 0)
        if cmd=='show':return self.definition(rest)
        if cmd in ('incoming','outgoing'):
            fid,_,offset=rest.partition(' ')
            return self.references(fid,cmd,int(offset)if offset else 0)
        if cmd=='run':return self.run(rest or '{}')
        if cmd=='run-budget':
            b,_,raw=rest.partition(' ');return self.run(raw or '{}',int(b))
        if cmd=='web':
            studio._require(rest in ('','open'),'web 参数无效')
            return self.web(rest=='open')
        if cmd=='help':return {'commands':['projects','open <项目ID>','status','refresh','functions [分页偏移]','show <DefID>','incoming <DefID> [偏移]','outgoing <DefID> [偏移]','run <JSON>','run-budget <步数> <JSON>','web [open]','quit']}
        studio._require(False,'未知 IDE 指令','E_INPUT')
def human(x):
    """Human presentation of same returned objects; full exact replies in --script."""
    if isinstance(x,list):
        return '\n'.join(('* ' if p['selected'] else '  ')+p['id']+' · '+p['label']+' · '+p['kind'] for p in x)
    if not isinstance(x,dict):return studio.safe_text(x)
    if x.get('ok') is False and 'result_json'not in x:return '错误 '+str(x.get('code',''))+': '+str(x.get('message',''))
    if 'web_url'in x and 'project'in x:
        return f"{x['label']} [{x['project']}] | 版本 {x['pin']['revision']} | 入口 {x['entry']} | {x['definitions_total']} 个对象\n网页工作台: {x['web_url']} | 运行 {'允许'if x['allow_run']else '禁止'} | 发布 {'允许'if x['allow_commit']else '禁止'}"
    if 'groups'in x:
        lines=[]
        for group,rows in x['groups'].items():
            lines.append(group)
            lines.extend('  · '+r['id']+('（外部能力）'if r['kind']=='import'else '')for r in rows)
        if x['next_offset']is not None:lines.append('更多对象：functions '+str(x['next_offset']))
        return '\n'.join(lines)
    if 'definition'in x and 'display'in x:
        d=x['definition'];view=x['display'];lines=[d['id']+' · '+d['kind']]
        if view is None:return lines[0]+'（没有本地函数体）'
        lines.append('输入: '+', '.join(p['id']+': '+str(p['type'])for p in view['ports']))
        lines.append('输出: '+str(view['returns']))
        def display_blocks(blocks,level=0):
            for block in blocks:
                pad='  '*level
                lines.append(pad+str(block.get('title','操作'))+' · '+str(block.get('description','')))
                for call in block.get('calls',[]):
                    lines.append(pad+'  '+str(call.get('label','调用'))+' ('+', '.join(str(s['port'])+':'+str(s['value'])for s in call.get('slots',[]))+')')
                groups=block.get('groups',[])
                for group in groups:
                    if isinstance(group,dict):
                        lines.append(pad+'  '+str(group.get('label','分组')))
                        children=group.get('blocks',[])
                        if isinstance(children,list):display_blocks(children,level+2)
        display_blocks(view['blocks'])
        if not view['blocks']:lines.append('未显示完整函数体，请通过网页工作台查看精确语义位置。')
        return '\n'.join(lines)
    if 'result_json'in x:
        if not x['ok']:return '运行失败：'+x['result_json']
        return f"返回值: {x['value_json']}\n实际步数: {x['steps']} | 版本: {x['program']['revision']} | 运行成功不等于业务批准"
    return studio.safe_text(x)

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0]=='--welcome':
        from ide_welcome import main as welcome_main
        return welcome_main(argv[1:])
    p=argparse.ArgumentParser(description=__doc__,epilog='Beginner local first-screen: ide.py --welcome --parent-directory EXISTING_DIR [--allow-create] [--allow-run] [--allow-compile]');p.add_argument('--catalog',type=Path,required=True);p.add_argument('--project',help='registered project ID to open initially');p.add_argument('--script',type=Path,help='local newline-separated IDE commands (noninteractive, exact JSON replies)')
    a=p.parse_args(argv);ide=None
    try:
        ide=IDE(a.catalog)
        if a.project:
            opened=ide.open(a.project);print(studio.safe_text(opened)if a.script else human(opened),flush=True)
        if a.script:lines=a.script.read_text().splitlines()
        else:
            print('Bind IDE | help 查看指令，projects 查看已注册项目',flush=True)
            def prompt():
                while True:
                    try:yield input(f'bind:{ide.current or "-"}> ')
                    except EOFError:return
            lines=prompt()
        for line in lines:
            if not line.strip():continue
            if line.strip()=='quit':break
            try:x=ide.command(line)
            except (studio.LanguageError,ValueError,OSError)as e:x={'ok':False,'code':getattr(e,'code','E_INPUT'),'message':str(e)}
            print(studio.safe_text(x)if a.script else human(x),flush=True)
        return 0
    except (studio.LanguageError,OSError,ValueError)as e:
        print(studio.safe_text({'ok':False,'code':getattr(e,'code','E_INPUT'),'message':str(e)}),file=sys.stderr);return 1
    except KeyboardInterrupt:return 0
    finally:
        if ide is not None:ide.close()
if __name__=='__main__':raise SystemExit(main())
