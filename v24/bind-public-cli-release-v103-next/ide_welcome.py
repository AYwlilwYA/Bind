"""Local first-screen for the existing Bind IDE/DesktopController; no second authority."""
from __future__ import annotations
import argparse,hashlib,ipaddress,json,os,re,secrets,stat,threading,uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from desktop_ide import DesktopController,IDEError,need,canonical,TEMPLATES,read_json,safe_pin,GRAPH
import studio
from project_quickstart import save_exact_pin

HERE=Path(__file__).resolve().parent
MAX_BODY=32768

def safe_name(name):
    need(type(name)is str and 1<=len(name)<=64 and name not in ('.','..') and all(c.isprintable() and c not in '/\\\x00' for c in name) and name==name.strip(),'E_INPUT','只填写一个目录或文件名，不填写路径')
    return name

class Welcome:
    def __init__(self,args):
        self.c=DesktopController(args.bind);self.parent=args.parent_directory.resolve(strict=True)
        need(self.parent.is_dir()and not self.parent.is_relative_to(self.c.root),'E_SCOPE','请选择工具链之外的现有本机父目录')
        self.create=bool(args.allow_create);self.run=bool(args.allow_run);self.compile=bool(args.allow_compile)
        self.graph_edit=bool(args.allow_graph_edit);self.detached_review=None;self.detached_selected=None;self.review=None;self.selected=None;self.graph_server=None;self.graph_thread=None;self.graph_mode=None;self.receipt_path=None
    def child(self,name,fresh=False):
        p=self.parent/safe_name(name)
        need(self.parent.resolve(strict=True)==self.parent and not p.is_symlink(),'E_SCOPE','父目录或子目录不能经符号链接改变')
        if fresh:need(not os.path.lexists(p),'E_OUTPUT','请输入尚不存在的新项目名称，不覆盖')
        else:
            need(p.is_dir()and p.resolve()==p and all((p/k).is_file()and not (p/k).is_symlink()for k in ('workspace.json','pin.json')),'E_SCOPE','请选择已接受的本机项目子目录')
            cfg=read_json(p/'workspace.json',16384)
            for k in ('database','policy'):
                q=Path(cfg[k]);need(q.is_absolute()and q.resolve().is_relative_to(p)and q.is_file(),'E_SCOPE','仅打开此子目录内完整的原项目权威')
        return p
    def projects(self):
        rows=[]
        with os.scandir(self.parent)as it:
            for i,e in enumerate(it):
                need(i<512,'E_BUDGET','父目录中项目过多，请选择更小的父目录')
                if len(rows)>=32:break
                if not e.is_dir(follow_symlinks=False):continue
                try:self.child(e.name)
                except (IDEError,OSError,ValueError,KeyError,TypeError):continue
                rows.append(e.name)
        return sorted(rows)
    def versions(self,d):
        rows=[]
        with os.scandir(d)as it:
            for i,e in enumerate(it):
                need(i<512,'E_BUDGET','工程目录文件过多；只读目录预算')
                if e.name!='pin.json' and not re.fullmatch(r'pin-welcome-r[1-9][0-9]*-[0-9a-f]{32}\.json',e.name):continue
                if not e.is_file(follow_symlinks=False):continue
                p=d/e.name
                try:pin=safe_pin(read_json(p,4096))
                except (IDEError,OSError,ValueError,TypeError):continue
                ident=hashlib.sha256(canonical([e.name,pin])).hexdigest();rows.append((ident,p,pin))
                need(len(rows)<=64,'E_BUDGET','保存版本超出有界列表')
        return sorted(rows,key=lambda x:(x[2]['revision'],x[1].name))
    def pin_path_valid(self):
        p=self.c.pin_path
        return p is not None and p.parent==self.c.directory and not p.is_symlink() and p.is_file() and (p.name=='pin.json' or re.fullmatch(r'pin-welcome-r[1-9][0-9]*-[0-9a-f]{32}\.json',p.name)) and safe_pin(read_json(p))==self.c.pin
    def detached_child(self,name,verify=False):
        d=self.parent/safe_name(name)
        need(self.parent.resolve(strict=True)==self.parent and d.is_dir()and not d.is_symlink()and d.resolve()==d,'E_SCOPE','仅选择父目录内现存普通收货练习')
        need(not any(os.path.lexists(d/k)for k in ('workspace.json','pin.json','project.pin','program.sqlite','project.db','policy.json','accepted-workflow.json','accepted-init.json')),'E_SCOPE','已接受或独立规则工程不能进入未接受练习入口')
        marker=d/'receiving-practice.receipt.json'
        need(marker.is_file()and not marker.is_symlink()and marker.resolve()==marker,'E_SCOPE','不是本入口可识别的收货练习')
        r=read_json(marker,16384)
        need(r.get('kind')=='ordinary_detached_library_project'and r.get('template')=='receiving'and r.get('directory')==str(d)and r.get('files_created')is True and all(r.get(k)is False for k in ('accepted_workspace','editable_workspace','approval_granted','business_approval','host_granted','native_compiled')),'E_SCOPE','只识别原普通未接受收货练习；标记不代表执行或批准')
        if not verify:return d,r
        from project_receiving_template import reviewed
        src,lock,app=reviewed(self.c.root,str(self.c.bind))
        pairs={'app.json':'receiving.json','args.json':'examples/example.args.json','example-input.csv':'examples/example-input.csv','expected-report.csv':'examples/example-report.csv'}
        for name,original in pairs.items():
            p=d/name;q=src[original]
            need(p.is_file()and not p.is_symlink()and p.resolve()==p and p.stat().st_size==q.stat().st_size and p.read_bytes()==q.read_bytes(),'E_PIN','此界面只打开原精确练习源/输入/独立期望；自定义数据请使用生成的本机说明')
        for name in ('library.lock.json','workflow.json','report.csv'):
            p=d/name;need(p.is_file()and not p.is_symlink()and p.resolve()==p and p.stat().st_size<=16384,'E_SCOPE','原练习固定文件不完整或越界')
        need(read_json(d/'library.lock.json')==lock and r.get('expected_lock')==lock['packages'],'E_LIBRARY_LOCK','原练习锁不同')
        need(r.get('modules')==sorted(app['modules']) and r.get('app_definition_count')==sum(len(m.get('defs',{}))for m in app['modules'].values()) and r.get('locked_coordinates')==[z['id']+'@'+z['version']for z in lock['packages']],'E_PIN','原练习模块、函数或库目录不同')
        lib=d/'library';need(lib.is_dir()and not lib.is_symlink()and lib.resolve()==lib,'E_SCOPE','原库目录不完整或越界')
        expected={z['id']+'@'+z['version']+'.json':z['sha256']for z in lock['packages']}
        with os.scandir(lib)as it:
            found={}
            for e in it:
                need(len(found)<len(expected)and e.name in expected and e.is_file(follow_symlinks=False),'E_LIBRARY_LOCK','只允许本练习精确的6个库文件')
                q=lib/e.name;need(q.stat().st_size<=2*1024*1024,'E_BUDGET','库文件超过读取预算')
                found[e.name]=hashlib.sha256(canonical(read_json(q,2*1024*1024))).hexdigest()
        need(found==expected,'E_LIBRARY_LOCK','原已锁定库文件不同')
        meta=read_json(d/'workflow.json',16384)
        need(meta.get('detached_only')is True and meta.get('business_approval')is False and meta.get('entry')=='run'and meta.get('grant_source')=='none_from_library_lock'and meta.get('application_sha256')==hashlib.sha256(canonical(app)).hexdigest()and meta.get('lock_sha256')==hashlib.sha256(canonical(lock)).hexdigest()and meta.get('prepared_checked_ir_sha256')==r.get('checked_ir_sha256'),'E_PIN','原普通未接受运行定位不同')
        exp=src['examples/example-report.csv'].read_bytes()
        need((d/'report.csv').read_bytes()==exp and r.get('actual_report_sha256')==hashlib.sha256(exp).hexdigest()and r.get('actual_report_bytes')==len(exp),'E_PIN','已有报告与独立样例不同；不声明当前执行')
        return d,r
    def detached_projects(self):
        rows=[]
        with os.scandir(self.parent)as it:
            for i,e in enumerate(it):
                need(i<512,'E_BUDGET','父目录中过多项目')
                if len(rows)>=32:break
                if not e.is_dir(follow_symlinks=False):continue
                try:self.detached_child(e.name)
                except (IDEError,OSError,ValueError,KeyError,TypeError):continue
                rows.append(e.name)
        return sorted(rows)
    def detached_info(self,d,r,fresh=False):
        return {'ok':True,'kind':'ordinary_detached_library_project','name':d.name,'accepted_workspace':False,'approval_granted':False,'host_granted':False,'editable_workspace':False,'native_compiled':False,'current_execution_performed':fresh,'report_text':(d/'report.csv').read_bytes().decode('utf-8'),'report_sha256':r['actual_report_sha256'],'modules':r['modules'],'definition_count':r['app_definition_count'],'locked_coordinates':r['locked_coordinates'],'next_step':'本次仅普通未接受练习；要建立自己的已接受工程，按生成的 README 另行准备独立规则、确认原批准，再在新目录建立工程。不可把示例结果当作批准。'}
    def detached_cli(self,cwd,*args):
        try:return self.c._call(cwd,*args,allow_stale=False)
        except IDEError as e:raise IDEError(e.code,'原普通收货练习操作被拒；请检查本机目录、固定库和当前安装。不会自动创建或重试。')from e
    def detached_action(self,b,a):
        if a=='receiving-describe':
            self.exact(b,('name',));self.detached_review=None;d=self.child(b['name'],True)
            x=self.detached_cli(None,'project','new','--standard','bind-0.1','--template','receiving','--describe')
            need(x.get('kind')=='ordinary_detached_library_project'and x.get('files_created')is False and x.get('current_execution_performed')is False and all(x.get(k)is False for k in ('accepted_workspace','approval_granted','host_granted','native_compiled','editable_workspace')),'E_PIN','原普通练习说明不同')
            token=secrets.token_hex(32);self.detached_review={'token':token,'name':d.name,'descriptor':x};return {**x,'review_ticket':token}
        if a=='receiving-create':
            self.exact(b,('review_ticket','confirmed'));need(self.create and self.run,'E_READONLY','新建普通收货练习会实际运行；须本机明确允许创建和运行')
            r=self.detached_review;need(r is not None and type(b['review_ticket'])is str and secrets.compare_digest(r['token'],b['review_ticket']),'E_STALE','先阅读本次未接受练习说明')
            need(b['confirmed']is True,'E_APPROVAL','明确同意本次新建和运行合成练习（不是业务批准）')
            d=self.child(r['name'],True);x=self.detached_cli(None,'project','new','--standard','bind-0.1','--template','receiving','--describe');need(x==r['descriptor'],'E_STALE','原说明已变，请重新查看')
            self.detached_review=None;self.graph_close()
            out=self.detached_cli(None,'project','new','--standard','bind-0.1','--template','receiving','--directory',d)
            q,stored=self.detached_child(d.name,True)
            need(q==d and stored==out and out.get('current_execution_performed') is True and out.get('actual_vm_run') is True and out.get('independent_transport_verified') is True and out.get('independent_report_bytes_equal')is True,'E_PIN','原真实新建练习与输出回执不同')
            self.selected=None;self.detached_selected=d.name
            return {**self.state(),'detached':self.detached_info(q,stored,True)}
        if a=='receiving-open':
            self.exact(b,('name',));q,r=self.detached_child(b['name'],True);self.graph_close();self.selected=None;self.detached_selected=q.name;self.detached_review=None
            return {**self.state(),'detached':self.detached_info(q,r)}
        self.exact(b,('confirmed',));need(self.run,'E_READONLY','本机未开放运行');need(b['confirmed']is True,'E_APPROVAL','明确本次运行普通未接受练习')
        need(self.detached_selected is not None and self.selected is None,'E_SCOPE','先打开普通未接受收货练习')
        q,r=self.detached_child(self.detached_selected,True)
        out=self.detached_cli(q,'project','library','run','--directory',q)
        c=out['core'];report=bytes(c['value']['value']['csv'])
        need(c['value']['case']=='Ok'and c['effect_mask']==0 and c['independent_transport_verified']is True and c['checked_ir_sha256']==r['checked_ir_sha256']and out['library_input']['lock_sha256']==r['lock_sha256']and hashlib.sha256(report).hexdigest()==r['actual_report_sha256']and report==(q/'expected-report.csv').read_bytes(),'E_VALIDATOR','本次实际原普通运行或独立期望不同；未接受、未覆写')
        self.detached_child(q.name,True)
        z=self.detached_info(q,r,True);z.update(report_text=report.decode('utf-8'),steps=c['steps']);return z
    def state(self):
        x={'ok':True,'templates':[{'id':k,'label':v}for k,v in TEMPLATES.items()],'projects':self.projects(),'selected':self.selected,'detached_projects':self.detached_projects(),'detached_selected':self.detached_selected,'allow_create':self.create,'allow_run':self.run,'allow_compile':self.compile,'allow_graph_edit':self.graph_edit}
        if self.selected is not None:
            x.update(program=self.c.pin,entry=self.c.nav['entry'],definitions=self.c.nav['rows'],definition_total=self.c.nav['total'],scope='exact accepted local project; read-only graph')
        return x
    def exact(self,b,keys):
        need(type(b)is dict and set(b)==set(keys)|{'action'},'E_INPUT','请求字段不符')
    def graph_close(self,adopted=False,shutdown=False):
        if self.graph_server:
            if self.graph_mode=='edit' and not adopted and not shutdown:
                with self.graph_server.studio.lock:
                    gate=self.graph_server.studio.graph_commit
                    need(gate.welcome_receipt is None,'E_PENDING','已接受的新版本请先从首页接收原回执')
                    gate.optin=False;gate.clear()
            self.graph_server.shutdown();self.graph_server.server_close();self.graph_thread.join(timeout=3)
            self.graph_server=None;self.graph_thread=None;self.graph_mode=None;self.receipt_path=None
    def graph(self,edit=False):
        self.c._active()
        mode='edit' if edit else 'read'
        if self.graph_server and self.graph_mode!=mode:self.graph_close()
        if self.graph_server and self.graph_mode=='edit':
            with self.graph_server.studio.lock:need(self.graph_server.studio.graph_commit.welcome_receipt is None,'E_PENDING','原操作已接受，先从首页接收原回执')
        if self.graph_server is None:
            args=['--workspace',str(self.c.directory/'workspace.json')]
            if edit:
                need(self.graph_edit and self.c.is_pure_learning() and self.c.cap['engineering_scope']==GRAPH and self.c.features('leaf_edit'),'E_READONLY','仅明确开启当前普通Graph的原图编辑')
                args+=['--allow-graph-commit']
            else:args+=['--historical-pin',str(self.c.pin_path),'--navigation-only']
            s=studio.make_server(studio.parser().parse_args(args))
            try:
                x=s.studio.session();need(x['program']==self.c.pin and x.get('allow_run')is False and x.get('allow_commit')is False and bool(x.get('graph_commit_enabled'))==edit,'E_PIN','真实Studio不是所选精确版本或授权范围不符')
                if edit:
                    dest=self.c.directory;old=dict(self.c.pin)
                    def sink(receipt):
                        # Server-only callback of the original verified CAS result.
                        # Durable exact pin is saved BEFORE the user closes the page.
                        need(self.child(dest.name)==dest and receipt['previous_program']==old,'E_PIN','原接受回执不属于所选工程')
                        n=safe_pin(receipt['program']);need(n['store_id']==old['store_id']and n['revision']==old['revision']+1,'E_PIN','原接受版本不符')
                        p=dest/('pin-welcome-r'+str(n['revision'])+'-'+uuid.uuid4().hex+'.json')
                        save_exact_pin(p,n);need(safe_pin(read_json(p))==n,'E_PIN','原精确接受Pin保存不符');self.receipt_path=p
                    s.studio.graph_commit.bind_welcome_once(old,sink)
            except Exception:s.server_close();raise
            t=threading.Thread(target=s.serve_forever,daemon=True);t.start();self.graph_server=s;self.graph_thread=t;self.graph_mode=mode
        return {'ok':True,'program':self.c.pin,'graph_url':self.graph_server.origin,'view_only':not edit,'graph_commit_enabled':edit,'allow_commit':False,'allow_run':False}
    def adopt(self):
        need(self.graph_server is not None and self.graph_mode=='edit','E_PENDING','先在原真实图中接受小提交')
        with self.graph_server.studio.lock:
            gate=self.graph_server.studio.graph_commit;r=gate.welcome_receipt
            need(r is not None and r['previous_program']==self.c.pin,'E_PENDING','尚未收到此选定版本的实际原Gate/CAS接受回执')
            n=safe_pin(r['program'])
            if not gate.welcome_saved:
                # Original acceptance already occurred; retry saving exact receipt only.
                try:gate.welcome_sink(dict(r));gate.welcome_saved=True
                except (IDEError,OSError,ValueError)as e:raise IDEError('E_PIN_PUBLISH_AFTER_COMMIT','原门禁已接受，但精确版本记录仍未保存；请重试接收此原回执，不要再次提交。'+str(e),r)from e
            pp=self.receipt_path;need(pp is not None and pp.parent==self.c.directory and not pp.is_symlink() and safe_pin(read_json(pp))==n,'E_PIN','原已接受版本保存记录不同')
        try:self.c.open_project(self.c.directory,pp)
        except IDEError as e:raise IDEError(e.code,'原操作已接受且原精确新版本已另存；当前不能打开该版本，不会自动跳到其他版本。'+str(e),r)from e
        need(self.c.pin==n,'E_PIN','打开版本与原接受回执不同')
        self.graph_close(adopted=True);return {**self.state(),'accepted_case_count':r['gate_case_count'],'previous_program':r['previous_program'],'receipt_request_sha256':r['request_sha256']}

    def action(self,b):
        need(type(b)is dict and type(b.get('action'))is str,'E_INPUT','明确操作')
        a=b['action']
        if a in ('receiving-describe','receiving-create','receiving-open','receiving-run'):
            try:return self.detached_action(b,a)
            except IDEError:raise
            except (OSError,KeyError,ValueError,TypeError)as e:raise IDEError('E_INPUT','原普通收货练习的固定文件或回执不完整；不会读取任意路径。')from e
        if a=='describe':
            self.exact(b,('template','name'));self.review=None;dest=self.child(b['name'],True);d=self.c.describe_demo(b['template']);ticket=secrets.token_hex(32)
            self.review={'ticket':ticket,'template':b['template'],'name':dest.name,'descriptor':d}
            return {'ok':True,'review_ticket':ticket,'name':dest.name,'description':d['description'],'cases':d['independent_demo_cases'],'not_production_approval':True,'files_created':False,'approval_granted':False}
        if a=='create':
            self.exact(b,('review_ticket','confirmed'));need(self.create,'E_READONLY','本机未开放创建练习')
            r=self.review;need(r is not None and type(b['review_ticket'])is str and secrets.compare_digest(b['review_ticket'],r['ticket']),'E_STALE','先阅读当前独立规则')
            need(b['confirmed']is True,'E_APPROVAL','明确同意这份合成练习规则');self.review=None;dest=self.child(r['name'],True)
            self.graph_close();x=self.c.create_demo(r['template'],dest,r['descriptor'],True);self.selected=dest.name;self.detached_selected=None
            return {**self.state(),'accepted_case_count':x['gate_case_count'],'not_production_approval':True}
        if a=='versions':
            self.exact(b,('name',));dest=self.child(b['name']);return {'ok':True,'versions':[{'id':i,'revision':p['revision'],'initial':f.name=='pin.json'}for i,f,p in self.versions(dest)]}
        if a=='open':
            self.exact(b,('name','version_id') if 'version_id'in b else ('name',));self.review=None;dest=self.child(b['name']);self.graph_close()
            pp=None
            if 'version_id'in b:
                choices=[f for i,f,_ in self.versions(dest)if i==b['version_id']];need(len(choices)==1,'E_STALE','明确已保存版本记录变化；重新选择');pp=choices[0]
            self.c.open_project(dest,pp);self.selected=dest.name;self.detached_selected=None;return self.state()
        self.c._active();need(self.selected is not None,'E_SCOPE','先选择工程')
        need(self.child(self.selected)==self.c.directory and self.pin_path_valid(),'E_STALE','选定工程或实际版本文件已改变，请重新打开')
        if a=='fields':
            self.exact(b,());return {'ok':True,'fields':self.c.run_fields(),'program':self.c.pin}
        if a=='run':
            self.exact(b,('fields','confirmed'));need(self.run,'E_READONLY','本机未开放运行');need(b['confirmed']is True,'E_APPROVAL','本次明确运行当前入口')
            need(type(b['fields'])is dict and all(type(k)is str and type(v)is str for k,v in b['fields'].items()),'E_INPUT','请输入实际类型字段')
            x=self.c.run(b['fields'],True);return {'ok':True,'program':self.c.pin,'value_text':json.dumps(x['core']['value'],ensure_ascii=False),'steps':x['core']['steps'],'approval_granted':False}
        if a=='compile':
            self.exact(b,('name','confirmed'));need(self.compile,'E_READONLY','本机未开放编译');need(b['confirmed']is True,'E_APPROVAL','本次明确编译当前版本')
            path=self.c.directory/safe_name(b['name']);need(not os.path.lexists(path)and not os.path.lexists(str(path)+'.manifest.json'),'E_OUTPUT','输出或清单已存在，不覆盖')
            x=self.c.compile(path,True);return {'ok':True,'program':self.c.pin,'artifact_name':path.name,'artifact_sha256':x['artifact_sha256'],'native_case_count':x['native_case_count']}
        if a=='graph':
            self.exact(b,());return self.graph()
        if a=='graph-edit':
            self.exact(b,('confirmed',));need(self.graph_edit,'E_READONLY','本机未开放原图编辑');need(b['confirmed']is True,'E_APPROVAL','明确开启当前版本一次原图编辑');return self.graph(True)
        if a=='adopt-graph':
            self.exact(b,('confirmed',));need(self.graph_edit and b['confirmed']is True,'E_APPROVAL','明确接收此次原接受版本');return self.adopt()
        raise IDEError('E_INPUT','未知操作')

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0';server_version='BindWelcome';sys_version=''
    def setup(self):super().setup();self.connection.settimeout(15)
    def log_message(self,*_):pass
    def reply(self,status,x,mime='application/json; charset=utf-8'):
        raw=x if isinstance(x,bytes)else canonical(x);self.send_response(status)
        for k,v in [('Content-Type',mime),('Content-Length',str(len(raw))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Cross-Origin-Resource-Policy','same-origin'),('Referrer-Policy','no-referrer'),('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")]:self.send_header(k,v)
        self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError):pass
    def auth(self,post=False):
        h=self.headers;sv=self.server
        good=ipaddress.ip_address(self.client_address[0]).is_loopback and h.get_all('Host',[])==[sv.host] and h.get_all('Origin',[]) in ([],[sv.origin]) and h.get_all('Sec-Fetch-Site',[]) in ([],['same-origin'],['none'])
        if post:
            t=h.get_all('X-Welcome-Token',[]);good=good and h.get_all('Origin',[])==[sv.origin]and len(t)==1 and t[0].isascii()and secrets.compare_digest(t[0],sv.token)
        if not good:self.reply(403,{'ok':False,'code':'E_ORIGIN','message':'仅允许本机同源会话'})
        return good
    def do_GET(self):
        if not self.auth():return
        try:
            assets={'/':('ide_welcome.html','text/html; charset=utf-8'),'/welcome.js':('ide_welcome.js','text/javascript; charset=utf-8'),'/welcome.css':('ide_welcome.css','text/css; charset=utf-8')}
            if self.path in assets:
                n,m=assets[self.path];self.reply(200,(HERE/n).read_bytes(),m);return
            if self.path=='/api/welcome':
                with self.server.lock:x=self.server.app.state()
                self.reply(200,{**x,'token':self.server.token});return
            self.reply(404,{'ok':False,'code':'E_ROUTE','message':'未知路径'})
        except (IDEError,OSError,KeyError,ValueError,TypeError)as e:self.error(e)
    def error(self,e):
        code=getattr(e,'code','E_INPUT');status=403 if code in ('E_READONLY','E_SCOPE','E_APPROVAL') else 409 if code in ('E_STALE','E_PIN','E_OUTPUT') else 422
        self.reply(status,{'ok':False,'code':code,'message':str(e)})
    def do_POST(self):
        if not self.auth(True):return
        try:
            need(self.path=='/api/action','E_ROUTE','未知操作路径');need(self.headers.get_all('Content-Type',[])==['application/json'],'E_INPUT','需要JSON')
            ls=self.headers.get_all('Content-Length',[]);need(len(ls)==1 and ls[0].isdigit()and 0<int(ls[0])<=MAX_BODY,'E_INPUT','有界请求')
            def pairs(rows):
                x={}
                for k,v in rows:need(k not in x,'E_INPUT','重复字段');x[k]=v
                return x
            b=json.loads(self.rfile.read(int(ls[0])),object_pairs_hook=pairs)
            with self.server.lock:x=self.server.app.action(b)
            self.reply(200,x)
        except (IDEError,OSError,KeyError,ValueError,TypeError,RecursionError)as e:self.error(e)

def parser():
    p=argparse.ArgumentParser(description='Bind IDE first-screen: local-only practice and accepted project; no implicit permission.')
    p.add_argument('--parent-directory',type=Path,required=True);p.add_argument('--bind',type=Path,default=HERE/'bind')
    p.add_argument('--allow-create',action='store_true');p.add_argument('--allow-run',action='store_true');p.add_argument('--allow-compile',action='store_true');p.add_argument('--allow-graph-edit',action='store_true');p.add_argument('--port',type=int,default=0)
    return p
def make_server(args):
    need(0<=args.port<=65535,'E_INPUT','端口范围');app=Welcome(args);sv=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);sv.app=app;sv.lock=threading.Lock();sv.host='127.0.0.1:'+str(sv.server_port);sv.origin='http://'+sv.host;sv.token=secrets.token_hex(32);return sv
def main(argv=None):
    args=parser().parse_args(argv);sv=None
    try:
        sv=make_server(args);print(sv.origin,flush=True);sv.serve_forever()
    except KeyboardInterrupt:return 0
    except (IDEError,OSError,ValueError)as e:print(getattr(e,'code','E_INPUT')+': '+str(e));return 1
    finally:
        if sv:sv.app.graph_close(shutdown=True);sv.server_close()
    return 0
