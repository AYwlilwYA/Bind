"""Native desktop adapter for the original source-local text review routes.

This controller never publishes a graph, creates a Store, interprets text, or
changes a rule. The original source-local CLI remains the only authority.
"""
from __future__ import annotations
import hashlib,json,os,stat,subprocess,tempfile,uuid
from pathlib import Path

LOCAL='bind-local-source-development-locator-v1'
REVIEW='bind-local-source-text-edit-review-v1'
COMPACT='bind-text-edit-compact-receipt-v1'
MAX_VIEW=65536
MAX_RESPONSE=8*1024*1024
HEX='0123456789abcdef'

def rawsha(raw):return hashlib.sha256(raw).hexdigest()
def exact_json(x,y):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)==json.dumps(y,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

class LocalSourceController:
    def __init__(self,bind,api):
        self.a=api;self.bind=Path(bind).absolute()
        self.a.need(self.bind.resolve()==self.bind and self.bind.is_file() and os.access(self.bind,os.X_OK),'E_INSTALL','请选择精确本地源码 CLI')
        self.install=self.bind.parent.parent;self.cli_identity=self._cli_identity();self.cli_sha=self.cli_identity[-1];self.locator=None;self.pin_path=None;self.pin=None;self.functions=();self.definition=None;self.original=None;self.pending=None;self.last=None;self.stale=False;self.edit_enabled=False
    def _read_raw(self,path,cap):
        p=Path(path).absolute();self.a.need(p.resolve()==p,'E_OUTPUT','需要明确原普通文件，不接受符号链接')
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
        with os.fdopen(fd,'rb')as f:
            s=os.fstat(f.fileno());self.a.need(stat.S_ISREG(s.st_mode)and s.st_size<=cap,'E_RESOURCE','有界普通文件');raw=f.read(cap+1);t=os.fstat(f.fileno())
        ident=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
        self.a.need(len(raw)<=cap and ident(s)==ident(t)==ident(p.lstat()),'E_STALE','原文件变化');return raw
    def _cli_identity(self):
        # Bind the regular executable inode and every identity field, not
        # merely the SHA. Refuse same-byte inode/symlink swaps too.
        p=self.bind;self.a.need(p.resolve()==p and os.access(p,os.X_OK),'E_STALE','精确本机 CLI 路径改变')
        def identity(s):
            self.a.need(stat.S_ISREG(s.st_mode),'E_STALE','精确本机 CLI 不再是普通文件')
            return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        before=identity(p.lstat());raw=self._read_raw(p,MAX_RESPONSE);after=identity(p.lstat())
        self.a.need(before==after and p.resolve()==p,'E_STALE','精确本机 CLI 在读取时改变')
        return (*after,rawsha(raw))
    def _file_json(self,p,cap):
        raw=self._read_raw(p,cap)
        def pairs(items):
            x={}
            for k,v in items:self.a.need(k not in x,'E_INPUT','重复 JSON key');x[k]=v
            return x
        def constant(_):raise self.a.IDEError('E_INPUT','非有限 JSON 数字')
        return json.loads(raw.decode('utf8'),object_pairs_hook=pairs,parse_constant=constant),raw
    def clear_view(self):
        self.definition=None;self.original=None;self.edit_enabled=False;self.pending=None
    def _block(self):
        self.stale=True;self.clear_view()
    def _target(self,selected):
        self._active()
        if not (type(selected)is str and selected==self.definition and selected in self.functions and self.original is not None):
            self.clear_view()
            raise self.a.IDEError('E_STALE','列表选定函数不同于实际已读取函数；请先重新读取')
    def _require_cli(self):
        try:self.a.need(self._cli_identity()==self.cli_identity,'E_STALE','精确 CLI 路径/文件身份已变化')
        except (OSError,ValueError)as e:raise self.a.IDEError('E_STALE','原精确 CLI 无法核验，请重新启动桌面')from e
    def _call(self,args,*,compact=False,commit=False):
        self.last=None
        try:
            self._require_cli()
            r=subprocess.run([str(self.bind),'project','source-local',*map(str,args)],capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.a.need(len(r.stdout)<=(16384 if compact else MAX_RESPONSE),'E_RESOURCE','原回执超出该桌面入口界限')
            x=json.loads(r.stdout);self.a.need(type(x)is dict and type(x.get('ok'))is bool,'E_ENGINE','原 CLI 回执无效')
            self.last=x
            self._require_cli()
            self.a.need('pin_labels_status' not in x,'E_PIN','原回执 Pin 标签存在冲突；不得推断接受版本')
            if compact:self.a.need(x.get('schema')==COMPACT,'E_ENGINE','不是原精简文本回执')
        except (subprocess.TimeoutExpired,OSError,ValueError)as e:
            if commit or getattr(e,'code',None) in ('E_STALE','E_PIN'):self._block()
            raise self.a.IDEError(getattr(e,'code','E_UNCONFIRMED'if commit else'E_ENGINE'),('提交结果未确认；须核查明确版本，勿重复提交。'if commit else'原 CLI 未返回有效回执。')+str(e),self.last if commit else None)from e
        if r.returncode or x['ok']is not True:
            code=x.get('code','E_ENGINE')
            # A rejection from the original independent Gate is the one
            # explicit ordinary nonpublication path; all uncertain commit
            # outcomes block retries. Never treat an error as acceptance.
            safe_reject=(code=='E_VALIDATOR'and x.get('committed')is not True and x.get('head_program')is None)
            if (commit and not safe_reject) or code in ('E_STALE','E_PIN','E_LOCAL_COMMIT_UNCONFIRMED','E_PIN_PUBLISH_AFTER_COMMIT'):
                self._block()
            raise self.a.IDEError(code,str(x.get('error','原操作拒绝')),x)
        return x
    def _loc(self,loc=None,pin=None):
        return ['--locator',loc or self.locator,'--local-pin',pin or self.pin_path]
    def _active(self):
        self.a.need(self.locator is not None and self.pin is not None,'E_SCOPE','先打开本机源码接受工程')
        self.a.need(not self.stale,'E_STALE','版本未确认或失效；请明确重新打开，不自动选择当前版本')
    def _new(self,name):
        # Caller supplies fixed UI-generated role name only; no user path
        # interpolation, no guessing or replacing another accepted Pin.
        p=self.locator.parent/('desktop-local-'+uuid.uuid4().hex+'-'+name)
        self.a.need(not os.path.lexists(p),'E_OUTPUT','新输出路径已被占用');return p
    def _write_new(self,p,raw):
        self.a.need(len(raw)<=MAX_VIEW and p.parent==self.locator.parent and p.parent.resolve()==p.parent,'E_OUTPUT','只写项目内明确定界的新草稿文件')
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
        self.a.need(self._read_raw(p,MAX_VIEW)==raw,'E_OUTPUT','新草稿原字节不符')
    def _query(self,req,*,loc=None,pin_path=None,expected=None):
        with tempfile.TemporaryDirectory(prefix='bind-local-desktop-query-')as d:
            q=Path(d)/'request.json';q.write_bytes(self.a.canonical({**req,'max_bytes':65536}))
            x=self._call(['query',*self._loc(loc,pin_path),'--request-file',q])
        self.a.need(exact_json(x.get('program'),expected or self.pin),'E_PIN','原查询不是所选精确版本');return x
    def open_project(self,locator,pin_path):
        # Explicit reopen only. A failed selection cannot revive an older draft.
        self._block();loc=Path(locator).absolute();pp=Path(pin_path).absolute()
        self.a.need(loc.name=='locator.json'and loc.parent==pp.parent and loc!=pp and not loc.is_relative_to(self.install),'E_SCOPE','选择工具目录外的本机 locator.json 和同工程明确 Pin')
        d,_=self._file_json(loc,65536);p,_=self._file_json(pp,4096);p=self.a.safe_pin(p)
        self.a.need(d.get('schema')==LOCAL and d.get('official_workspace_compatible')is False and d.get('store_id')==p['store_id']and self.a.shahex(d.get('approved_spec_sha256')),'E_SCOPE','仅原本机源码接受工程，不是官方安装或历史恢复定位器')
        x=self._call(['read',*self._loc(loc,pp)])
        self.a.need(x.get('official_equivalence_claimed')is False and all(exact_json(x.get(k),p)for k in ('program','base_program','selected_program','head_program'))and x['gate']['spec_sha']==d['approved_spec_sha256']and x['gate']['program_sha']==p['source_sha256']and x['gate']['status']=='tested'and self.a.sha(x['source'])==p['source_sha256'],'E_PIN','原已接受源码/版本/独立规则未一致')
        q=self._query({'relation':'standard-project'},loc=loc,pin_path=pp,expected=p)
        lock=q['library_lock_provenance'];app=lock['app'];packages=[z for z in x['source']['packages']if z['id']==app['id']and z['version']==app['version']]
        self.a.need(len(packages)==1 and not any(z['id']==app['id']and z['version']==app['version']for z in lock['locked_dependencies']),'E_SCOPE','原自有应用与锁定库身份不符')
        app=packages[0];names=list(app.get('defs',{}))
        for mod in app.get('modules',{}).values():names.extend(mod.get('defs',{}))
        self.a.need(len(names)==len(set(names))and 0<len(names)<=4096 and all(type(n)is str for n in names),'E_RESOURCE','此入口只列有界真实自有函数')
        prefix=app['id']+'@'+app['version']+'::';fids=tuple(sorted(prefix+n for n in names))
        self.locator=loc;self.pin_path=pp;self.pin=p;self.functions=fids;self.policy=d['approved_spec_sha256'];self.definition=None;self.original=None;self.pending=None;self.stale=False;self.edit_enabled=False;self.last=x
        return {'program':p,'functions':fids,'gate_case_count':len(x['gate']['cases']),'scope':'actual_local_source_not_official'}
    def view(self,definition):
        self.clear_view();self._active();self.a.need(definition in self.functions,'E_SCOPE','仅选择原自有应用函数')
        with tempfile.TemporaryDirectory(prefix='bind-local-desktop-view-')as d:
            target=Path(d)/'view.bind';x=self._call(['text','view',*self._loc(),'--definition',definition,'--output',target,'--max-bytes',MAX_VIEW])
            raw=self._read_raw(target,MAX_VIEW);text=raw.decode('utf8')
        self.a.need(x.get('source_local_read_only')is True and x.get('definition_id')==definition and x.get('output')==str(target)and exact_json(x.get('program'),self.pin)and exact_json(x.get('base_program'),self.pin)and exact_json(x.get('selected_program'),self.pin)and x.get('head_program')is None and x.get('text')==text and x.get('view_sha256')==rawsha(raw),'E_PIN','原结构投影或所选版本不一致')
        self.definition=definition;self.original=raw;return {'text':text,'program':self.pin,'definition':definition,'view_sha256':rawsha(raw)}
    def enable_edit(self,confirmed,selected):
        self._target(selected);self.a.need(confirmed is True,'E_APPROVAL','明确开启本次文本编辑，尚未批准或提交');self.edit_enabled=True;self.pending=None
    def preview(self,edited,selected):
        self.pending=None;self._target(selected);self.a.need(self.edit_enabled and self.definition in self.functions and self.original is not None,'E_READONLY','先打开实际函数并明确开启编辑')
        self.a.need(type(edited)is str,'E_INPUT','需要文本草稿');raw=edited.encode('utf8');self.a.need(raw!=self.original and 0<len(raw)<=MAX_VIEW,'E_EDIT','请输入有界且不同的草稿')
        draft=self._new('draft.bind');review=self._new('review.json');next_pin=self._new('next-pin.json');self._write_new(draft,raw)
        x=self._call(['text','preview',*self._loc(),'--definition',self.definition,'--text-file',draft,'--review',review,'--next-pin',next_pin,'--receipt','compact'],compact=True)
        self.a.need(x.get('approval_granted')is False and x.get('committed')is False and exact_json(x.get('program'),self.pin)and exact_json(x.get('base_program'),self.pin)and exact_json(x.get('selected_program'),self.pin)and x.get('head_program')is None and x.get('preview_status')=='checked_candidate_execution_pending'and x.get('runtime_cases')=='not_run_in_preview'and self.a.shahex(x.get('review_sha256'))and self.a.shahex(x.get('original_preview_token'))and x.get('preview_token')==x.get('original_preview_token')and x['review_sha256']!=x['preview_token']and x.get('review_file')==str(review)and x.get('next_pin')==str(next_pin)and not os.path.lexists(next_pin)and x.get('approved_spec_sha256')==self.policy,'E_PIN','原静态预览、规则或输出身份不符')
        r,rraw=self._file_json(review,4*1024*1024);delta=r['text_delta'];req=r['request']
        self.a.need(rawsha(rraw)==x['review_sha256'] and r.get('schema')==REVIEW and r.get('approval_granted')is False and r.get('committed')is False and exact_json(r.get('program'),self.pin)and r.get('locator')==str(self.locator)and r.get('local_pin')==str(self.pin_path)and r.get('definition')==self.definition and r.get('text_file')==str(draft)and r.get('next_pin')==str(next_pin)and r.get('cli_sha256')==self.cli_sha and r.get('approved_spec_sha256')==self.policy and all(r.get(k)==x.get(k) for k in ('candidate_source_sha256','original_preview_token','checked_receipt_sha256','identity_registry_sha256','locked_provenance_sha256','engine_pins_sha256'))and self.a.shahex(r['candidate_source_sha256'])and delta.get('exact_other_text_unchanged')is True and delta.get('edited_draft_sha256')==rawsha(raw)and delta.get('original_view_sha256')==rawsha(self.original)and req.get('op')=='standard_replace_leaf_v1'and req.get('node_id')==delta.get('node_id')==x.get('text_delta',{}).get('node_id'),'E_PIN','原独立审阅内容或单节点范围不符')
        old=self._query({'relation':'node','node_id':req['node_id']})['node'];new=req['value']
        self.a.need(old.get('definition_id')==self.definition and old.get('node_id')==req['node_id']and old.get('node_sha')==req['old_node_sha']==self.a.sha(old['value'])and old['value'].get('op')==new.get('op')=='const' and type(old['value']['value'])is type(new['value'])and self.a.scalar_kind(new['value'])is not None,'E_TYPE','原实际同类型常量节点不符')
        self.pending={'draft':draft,'raw':raw,'review':review,'review_raw':rraw,'review_sha':x['review_sha256'],'next_pin':next_pin,'candidate_sha':r['candidate_source_sha256'],'node_id':req['node_id'],'old':old['value']['value'],'new':new['value'],'base':dict(self.pin),'definition':self.definition}
        self.last=x;return {'program':self.pin,'base_program':self.pin,'head_program':None,'definition':self.definition,'node_id':req['node_id'],'old':old['value']['value'],'new':new['value'],'candidate_source_sha256':r['candidate_source_sha256'],'review_file':str(review),'review_sha256':x['review_sha256'],'original_preview_token':x['original_preview_token'],'original_gate_pending':True}
    def commit(self,confirmed,displayed,selected):
        self._target(selected);self.a.need(confirmed is True and self.edit_enabled and self.pending is not None,'E_APPROVAL','先复核此精确预览并另行确认提交')
        p=self.pending;self.pending=None
        self.a.need(p['definition']==selected==self.definition and type(displayed)is str and displayed.encode('utf8')==p['raw'] and self._read_raw(p['draft'],MAX_VIEW)==p['raw'] and self._read_raw(p['review'],4*1024*1024)==p['review_raw'] and not os.path.lexists(p['next_pin']) and exact_json(self.pin,p['base']),'E_STALE','草稿/审阅/输出/版本已不同；重新原预览')
        x=self._call(['text','commit',*self._loc(),'--review',p['review'],'--review-sha256',p['review_sha'],'--receipt','compact'],compact=True,commit=True)
        # Actual acceptance may precede even a malformed return. Latch first,
        # then authenticate exact accepted receipt and exclusive Pin file.
        self._block()
        try:
            n=self.a.safe_pin(x['head_program']);g=x['gate'];old=p['base'];pin,_=self._file_json(p['next_pin'],4096)
            self.a.need(x.get('committed')is True and x.get('status')=='committed' and x.get('next_pin_written')is True and x.get('next_pin_file')==str(p['next_pin']) and x.get('review_sha256')==p['review_sha'] and x.get('text_delta',{}).get('node_id')==p['node_id']and exact_json(x.get('base_program'),old)and exact_json(x.get('previous_program'),old)and exact_json(x.get('program'),n)and exact_json(pin,n)and n['store_id']==old['store_id']and n['revision']==old['revision']+1 and n['source_sha256']==p['candidate_sha']and g.get('status')=='tested'and g.get('spec_sha')==self.policy and g.get('program_sha')==n['source_sha256']and type(g.get('actual_case_count'))is int and g['actual_case_count']>0 and self.a.shahex(g.get('sha256')),'E_PIN','真实提交已返回，但确切新 Pin/门禁身份未核对；不要重复提交')
            self.a.need(x.get('current_head_matches')is True and exact_json(x.get('actual_current_head'),n),'E_STALE','原接受版本已另存，但观察时当前 head 已不同；请明确打开，勿自动切换或重复提交')
        except (KeyError,TypeError,ValueError,OSError)as e:raise self.a.IDEError(getattr(e,'code','E_UNCONFIRMED'),str(e),x)from e
        self.pin=n;self.pin_path=p['next_pin'];self.original=None;self.definition=None;self.stale=False;self.edit_enabled=False;self.last=x
        return x

class LocalSourceWindow:
    """Plain native Tk text editing; no server, network or graph-paste authority."""
    def __init__(self,root,controller,api):
        import tkinter as tk
        from tkinter import ttk,filedialog,messagebox
        self.tk,self.ttk,self.files,self.msg=tk,ttk,filedialog,messagebox
        self.root,self.c,self.a=root,controller,api;self.worker=api.DesktopWorker();self.defs=[];self.buttons=[]
        root.title('Bind 0.1 · 本机源码桌面文本工作台');root.geometry('1050x720');root.minsize(760,480);root.protocol('WM_DELETE_WINDOW',self.close)
        bar=ttk.Frame(root,padding=8);bar.pack(fill='x')
        for label,fn in [('打开本机源码工程和 Pin',self.open),('读取所选函数',self.view),('明确开启编辑',self.enable),('预览单常量修改',self.preview),('确认原门禁提交',self.commit)]:
            b=ttk.Button(bar,text=label,command=lambda f=fn:self.perform(f));b.pack(side='left',padx=3);self.buttons.append(b)
        self.status=tk.StringVar(value='默认只读 · 本机源码已接受工程，不是官方安装；无编译/主机权限，无自动批准。')
        ttk.Label(root,textvariable=self.status,wraplength=980,padding=8).pack(fill='x')
        body=ttk.Panedwindow(root,orient='horizontal');body.pack(fill='both',expand=True,padx=10,pady=5)
        left=ttk.Frame(body);body.add(left,weight=1);ttk.Label(left,text='原应用自有函数（锁定库不列为可编辑）').pack(anchor='w')
        self.list=tk.Listbox(left,exportselection=False,width=38);self.list.pack(fill='both',expand=True)
        mid=ttk.Frame(body);body.add(mid,weight=3);ttk.Label(mid,text='原函数文本投影 / 草稿（普通 Ctrl+C/V；一次仅一个同类型常量）').pack(anchor='w')
        self.editor=tk.Text(mid,wrap='none',undo=True,state='disabled');sy=ttk.Scrollbar(mid,orient='vertical',command=self.editor.yview);sx=ttk.Scrollbar(mid,orient='horizontal',command=self.editor.xview);self.editor.configure(yscrollcommand=sy.set,xscrollcommand=sx.set);sy.pack(side='right',fill='y');sx.pack(side='bottom',fill='x');self.editor.pack(fill='both',expand=True)
        self.details=tk.Text(root,height=10,wrap='word',state='disabled');self.details.pack(fill='x',padx=10,pady=5)
        self.list.bind('<<ListboxSelect>>',self.selection_changed);self.refresh_controls()
    def selection(self):
        x=self.list.curselection()
        return self.defs[x[0]] if len(x)==1 and 0<=x[0]<len(self.defs) else None
    def refresh_controls(self):
        selected=self.selection();active=not self.worker.busy and self.c.locator is not None and not self.c.stale
        loaded=active and selected is not None and selected==self.c.definition and self.c.original is not None
        edit=loaded and self.c.edit_enabled
        states=(not self.worker.busy,active and selected in self.c.functions,loaded,edit,edit and self.c.pending is not None and self.c.pending.get('definition')==selected)
        for b,on in zip(self.buttons,states):b.configure(state='normal'if on else'disabled')
        self.editor.configure(state='normal'if edit else'disabled')
    def selection_changed(self,event=None):
        if self.worker.busy:return
        if self.selection()!=self.c.definition:
            self.c.clear_view();self.fill('');self.show('尚未读取所选函数；没有可编辑的实际视图或待确认原预览。')
            self.status.set('已选择函数；请先读取其真实文本。')
        self.refresh_controls()
    def close(self):
        if self.worker.busy:self.msg.showinfo('请等待','原操作尚未返回；不能关闭并假定原提交取消。',parent=self.root);return
        self.root.destroy()
    def show(self,text):
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('end',text);self.details.configure(state='disabled')
    def fill(self,text):
        self.editor.configure(state='normal');self.editor.delete('1.0','end');self.editor.insert('1.0',text);self.editor.edit_reset();self.editor.configure(state='normal'if self.c.edit_enabled and not self.c.stale else'disabled')
    def receipt_text(self,r):
        if type(r)is not dict:return '没有新的实际回执；不要推断当前版本。'
        if 'pin_labels_status'in r:return '原回执 Pin 标签冲突；不能确认接受版本，勿重复提交。'
        lines=[]
        for k,label in [('selected_program','选定版本'),('base_program','基础版本'),('head_program','接受回执中的新版本/已核验当前版本'),('actual_current_head','实际观察的当前版本')]:
            if k in r:
                p=r[k];lines.append(label+'：'+('未核验/未接受'if p is None else ('r'+str(p['revision'])+' / '+p['snapshot_sha256'] if type(p)is dict and type(p.get('revision'))is int and self.a.shahex(p.get('snapshot_sha256'))else'未核验')))
        if r.get('code'):lines.append(str(r['code'])+' · '+str(r.get('error','原操作拒绝')))
        if r.get('committed')is True:lines.append('原提交已接受；不要重复提交。')
        if r.get('recovery_locator'):lines.append('原恢复记录：'+str(r['recovery_locator']))
        if r.get('next_pin_file'):lines.append('原实际新 Pin：'+str(r['next_pin_file']))
        return '\n'.join(lines)
    def show_error(self,e):
        r=getattr(e,'receipt',None);self.status.set(str(getattr(e,'code','E_INPUT'))+' · '+str(e))
        self.show(str(e)+'\n'+self.receipt_text(r)+('\n版本已停止自动操作；明确重新打开或使用原恢复记录。' if self.c.stale else ''))
        if self.c.original is None:self.fill('')
        self.refresh_controls()
        self.msg.showerror('原操作未完成 / 请核回执',str(e),parent=self.root)
    def perform(self,op):
        if self.worker.busy:self.status.set('原操作尚未返回；勿重复执行');return
        try:op()
        except (OSError,ValueError,KeyError,TypeError)as e:self.show_error(e)
        finally:self.refresh_controls()
    def submit(self,label,op,finish):
        self.editor.configure(state='disabled');self.list.configure(state='disabled')
        for b in self.buttons:b.configure(state='disabled')
        try:self.worker.submit(op)
        except Exception:
            self.list.configure(state='normal')
            self.refresh_controls()
            raise
        self.status.set(label+' · 原 CLI 正在工作；无取消或重复提交。')
        def poll():
            result=self.worker.poll()
            if result is None:self.root.after(40,poll);return
            self.list.configure(state='normal')
            ok,x=result
            try:
                if ok:finish(x)
                else:self.show_error(x)
            except (OSError,ValueError,KeyError,TypeError)as e:self.show_error(e)
            self.refresh_controls()
        self.root.after(40,poll)
    def open(self):
        loc=self.files.askopenfilename(title='选原本机源码 locator.json（不是 workspace.json）',parent=self.root,filetypes=[('定位器','*.json')])
        if not loc:return
        pin=self.files.askopenfilename(title='明确选择已接受的 Pin 文件',initialdir=str(Path(loc).parent),parent=self.root,filetypes=[('Pin','*.json')])
        if not pin:return
        def finish(x):
            self.list.delete(0,'end');self.defs=list(x['functions'])
            for f in self.defs:self.list.insert('end',f)
            self.fill('');self.status.set('已打开原本机源码 r'+str(x['program']['revision'])+' · 默认只读')
            self.show(self.receipt_text(self.c.last)+'\n原独立案例：'+str(x['gate_case_count']))
        self.c.clear_view();self.fill('');self.submit('核验原定位器、Pin 与应用函数',lambda:self.c.open_project(loc,pin),finish)
    def view(self):
        f=self.selection();self.c.clear_view();self.fill('');self.a.need(f in self.c.functions,'E_INPUT','先选择实际自有函数')
        def finish(x):
            if not self.selection()==f==x['definition']==self.c.definition:
                self.c.clear_view();self.fill('');raise self.a.IDEError('E_STALE','返回函数与界面选择不同')
            self.fill(x['text']);self.status.set('已读原结构投影 · '+f+' · '+('已开启草稿编辑'if self.c.edit_enabled else'默认只读'))
            self.show(self.receipt_text(self.c.last))
        self.submit('读取实际函数文本',lambda:self.c.view(f),finish)
    def enable(self):
        if self.msg.askyesno('开启编辑','仅允许当前本机源码工程的单常量草稿；不批准、不提交。明确开启？',parent=self.root):
            self.c.enable_edit(True,self.selection())
            if self.c.original is not None:self.editor.configure(state='normal')
            self.status.set('已明确开启草稿编辑；仍需实际预览与另行确认原提交。')
    def preview(self):
        selected=self.selection();draft=self.editor.get('1.0','end-1c')
        self.c._target(selected)
        def finish(x):
            if not self.selection()==selected==x['definition']==self.c.definition:
                self.c.clear_view();self.fill('');raise self.a.IDEError('E_STALE','预览目标与选择不同')
            self.show('实际静态预览，不执行门禁：\n函数 '+x['definition']+'\n节点 '+x['node_id']+' · '+self.a.display_scalar(x['old'])+' → '+self.a.display_scalar(x['new'])+'\n原审阅文件：'+x['review_file']+'\n原审阅摘要：'+x['review_sha256']+'\n原预览令牌：'+x['original_preview_token']+'\n'+self.receipt_text(self.c.last))
            self.status.set('尚未接受新版本；实际原独立 Gate 等待另行确认。')
        self.submit('原单常量预览',lambda:self.c.preview(draft,selected),finish)
    def commit(self):
        selected=self.selection();self.c._target(selected);p=self.c.pending
        self.a.need(p is not None and p['definition']==selected,'E_APPROVAL','先阅读实际预览')
        draft=self.editor.get('1.0','end-1c')
        if not self.msg.askyesno('确认原门禁提交','函数：'+selected+'\n原节点：'+p['node_id']+'\n'+self.a.display_scalar(p['old'])+' → '+self.a.display_scalar(p['new'])+'\n仅接受刚才显示的原审阅；原独立 Gate 全部通过且真实 CAS 成功才更新。确认？',parent=self.root):return
        def finish(x):
            self.fill('');self.status.set('原提交已接受 r'+str(x['head_program']['revision'])+'；精确新 Pin 已保存，旧 Pin 保留。默认恢复只读。')
            self.show(self.receipt_text(x)+'\n原独立门禁实际通过 '+str(x['gate']['actual_case_count'])+' 项。')
        self.submit('原独立 Gate / CAS',lambda:self.c.commit(True,draft,selected),finish)
