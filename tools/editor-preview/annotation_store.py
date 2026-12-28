"""Independent non-executable annotation store for flat native Bind graphs.
SQLite is the single project authority. Only exact program bytes reach native
compiler; notes/anchors are separate metadata, never a source extension.
"""
from __future__ import annotations
import argparse,contextlib,copy,hashlib,html,json,os,pathlib,sqlite3,subprocess,sys,tempfile,uuid
from dataclasses import dataclass
import presentation
MAX_BYTES=64*1024*1024
MAX_ENTITIES=100_000
MAX_TEXT=4096
POS_KINDS={"operation","call","condition","value","data_edge"}
NAT_KINDS={"application","module","definition","port","return","variable"}
class NoteError(Exception):
    def __init__(self,code,message):self.code=code;super().__init__(message)
def require(ok,code,message):
    if not ok:raise NoteError(code,message)
def SHA(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def digest(x):return SHA(canonical(x))
def compact(x):return canonical(x).decode("utf-8")
def identity():return str(uuid.uuid4())
def text_ok(s,bound=MAX_TEXT):
    return isinstance(s,str) and 0<len(s.encode("utf-8"))<=bound and "\x00" not in s
def strict_json(raw):
    require(isinstance(raw,bytes) and len(raw)<=MAX_BYTES,"E_RESOURCE","source bytes exceed bound")
    def pairs(ps):
        out={}
        for k,v in ps:
            require(k not in out,"E_SCHEMA","duplicate JSON key")
            out[k]=v
        return out
    def integer(s):
        v=int(s);require(-(2**63)<=v<2**63,"E_SCHEMA","integer outside i64");return v
    def invalid(s):raise NoteError("E_SCHEMA","non-integer numbers are not native source values")
    try:
        x=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_int=integer,parse_float=invalid,parse_constant=invalid)
        # Also reject unpaired surrogates accepted by Python JSON.
        canonical(x)
        return x
    except NoteError:raise
    except (UnicodeError,ValueError,RecursionError) as e:raise NoteError("E_SCHEMA",str(e)) from e
def selector_key(s):
    require(isinstance(s,dict) and type(s.get("kind")) is str,"E_TARGET","target selector object required")
    return compact(s)
def path_value(root,path):
    x=root
    for part in path:
        if type(part) is str and isinstance(x,dict) and part in x:x=x[part]
        elif type(part) is int and isinstance(x,list) and 0<=part<len(x):x=x[part]
        else:raise NoteError("E_TARGET","path not present in current source")
    return x
@dataclass(frozen=True)
class Entity:
    selector:dict
    evidence:str
    scope_hash:str|None
    label:str
    sample:object
    @property
    def key(self):return selector_key(self.selector)
    @property
    def defid(self):return self.selector.get("def")
    @property
    def kind(self):return self.selector["kind"]
def index_graph(source):
    """Actual semantic-position walker, never recurse into const data as code."""
    require(isinstance(source,dict) and source.get("schema")==1 and type(source.get("schema")) is int and isinstance(source.get("defs"),dict),
            "E_SCHEMA","first-wave notes require a flat native schema-1 program (not a bundle)")
    out={}
    def add(selector,obj,scope,label):
        e=Entity(selector,digest(obj),scope,label,obj)
        require(e.key not in out,"E_TARGET","entity selector collision")
        require(len(out)<MAX_ENTITIES,"E_RESOURCE","annotation entity count exceeds bound")
        out[e.key]=e
    for did,d in source["defs"].items():
        require(isinstance(d,dict) and isinstance(d.get("params"),dict) and isinstance(d.get("body"),list),"E_SCHEMA","invalid definition for annotation index")
        scope=digest(d["body"])
        add({"kind":"definition","def":did},d,scope,did)
        slots={}
        for name,typ in d["params"].items():
            add({"kind":"port","def":did,"port":name},typ,None,"input "+name)
            slots[name]={"role":"parameter","occurrences":[]}
        if "returns" in d:
            add({"kind":"return","def":did},d["returns"],None,"return")
        def slot(name,role,path):
            if type(name) is str and name:
                slots.setdefault(name,{"role":"local","occurrences":[]})["occurrences"].append({"kind":role,"path":path})
        def pos(kind,path,obj,label):
            add({"kind":kind,"def":did,"path":path},obj,scope,label)
        def edges(es,path):
            if not isinstance(es,list):return
            for i,edge in enumerate(es):
                if not isinstance(edge,dict) or "value" not in edge:continue
                ep=path+[i]
                pos("data_edge",ep,edge,"port "+str(edge.get("port","?")))
                expr(edge["value"],ep+["value"])
        def expr(node,path):
            if not isinstance(node,dict) or not isinstance(node.get("op"),str):return
            op=node["op"]
            # Every real expression is a value object. Literal payload itself
            # can also receive a note, but its JSON shape is never interpreted.
            pos("value",path,node,op)
            if op=="const":
                if "value" in node:pos("value",path+["value"],node["value"],"literal payload")
                return
            if op=="ref":slot(node.get("id"),"read",path);return
            if op in ("call","closure","invoke"):
                if op in ("call","invoke"):pos("call",path,node,str(node.get("target",op)))
                if op=="invoke":expr(node.get("value"),path+["value"])
                field="captures" if op=="closure" else "args"
                edges(node.get(field),path+[field])
                if op=="closure":
                    for i,edge in enumerate(node.get("captures",[])):
                        # Captures need not be ref expressions; source capture
                        # object is still a physical data-edge identity.
                        if isinstance(edge,dict) and "value" not in edge:
                            pos("data_edge",path+["captures",i],edge,"capture "+str(edge.get("port","?")))
                            slot(edge.get("ref"),"capture",path+["captures",i])
                return
            if op in ("prim","list"):
                field="args" if op=="prim" else "items"
                vals=node.get(field)
                if isinstance(vals,list):
                    for i,x in enumerate(vals):expr(x,path+[field,i])
                return
            if op=="record" and isinstance(node.get("fields"),dict):
                for name,v in node["fields"].items():
                    fp=path+["fields",name]
                    pos("data_edge",fp,{"field":name,"value":v},"record field "+name);expr(v,fp)
        def block(nodes,path):
            if not isinstance(nodes,list):return
            for i,node in enumerate(nodes):
                if not isinstance(node,dict) or not isinstance(node.get("op"),str):continue
                p=path+[i];op=node["op"]
                pos("operation",p,node,op)
                if op=="bind":
                    slot(node.get("target"),"unbind" if node.get("value") is None else "bind",p)
                    expr(node.get("value"),p+["value"])
                elif op in ("end","emit"):
                    expr(node.get("value"),p+["value"])
                    if op=="emit":expr(node.get("target"),p+["target"])
                elif op in ("activate","atomic"):
                    if isinstance(node.get("cond"),dict):
                        pos("condition",p+["cond"],node["cond"],"activation condition")
                        expr(node["cond"],p+["cond"])
                    for k in ("body","else"):block(node.get(k),p+[k])
                elif op=="spawn":
                    pos("call",p,node,str(node.get("target","spawn")))
                    slot(node.get("bind"),"spawn result",p);edges(node.get("args"),p+["args"])
                    expr(node.get("group"),p+["group"])
                elif op=="wait":
                    slot(node.get("target"),"wait result",p);expr(node.get("timeout"),p+["timeout"])
                elif op=="join":
                    slot(node.get("target"),"join result",p);expr(node.get("group"),p+["group"])
        block(d["body"],["body"])
        for name,info in slots.items():
            add({"kind":"variable","def":did,"slot":name},info,scope,name+" ("+info["role"]+" slot)")
    return out
SCHEMA="""
CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1), application TEXT NOT NULL,title TEXT NOT NULL, head INTEGER NOT NULL, program_rev INTEGER NOT NULL, checker_sha TEXT NOT NULL);
CREATE TABLE programs(rev INTEGER PRIMARY KEY,semantic_sha TEXT NOT NULL,bytes_sha TEXT NOT NULL,source BLOB NOT NULL);
CREATE TABLE modules(id TEXT PRIMARY KEY,title TEXT NOT NULL);
CREATE TABLE members(def_anchor TEXT PRIMARY KEY,module TEXT NOT NULL REFERENCES modules(id));
CREATE TABLE anchors(id TEXT PRIMARY KEY,kind TEXT NOT NULL,selector TEXT NOT NULL,defid TEXT,evidence TEXT NOT NULL,scope_hash TEXT, label TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('active','orphan')), reason TEXT, program_rev INTEGER NOT NULL, changed_rev INTEGER NOT NULL);
CREATE UNIQUE INDEX active_selector ON anchors(selector) WHERE status='active';
CREATE INDEX anchors_def ON anchors(defid,status);
CREATE TABLE notes(id TEXT PRIMARY KEY,anchor TEXT NOT NULL REFERENCES anchors(id),text TEXT NOT NULL,version INTEGER NOT NULL,created_rev INTEGER NOT NULL,updated_rev INTEGER NOT NULL,deleted INTEGER NOT NULL CHECK(deleted IN (0,1)));
CREATE INDEX note_anchor ON notes(anchor,deleted);
CREATE TABLE note_history(id TEXT NOT NULL REFERENCES notes(id),version INTEGER NOT NULL,text TEXT NOT NULL,deleted INTEGER NOT NULL,rev INTEGER NOT NULL,PRIMARY KEY(id,version));
CREATE TABLE anchor_history(anchor TEXT NOT NULL REFERENCES anchors(id),rev INTEGER NOT NULL,program_rev INTEGER NOT NULL,selector TEXT NOT NULL,evidence TEXT NOT NULL,status TEXT NOT NULL,reason TEXT,PRIMARY KEY(anchor,rev));
CREATE TABLE events(rev INTEGER PRIMARY KEY,kind TEXT NOT NULL,detail TEXT NOT NULL);
"""
def check_source(raw,checker,expected_sha=None,parent=None):
    checker=pathlib.Path(checker).resolve()
    require(checker.is_file() and os.access(checker,os.X_OK),"E_CHECKER","caller must supply trusted executable Bind checker")
    checker_bytes=checker.read_bytes();actual=SHA(checker_bytes)
    if expected_sha is not None:require(actual==expected_sha,"E_CHECKER","checker binary differs from project-pinned identity")
    # Caller-supplied trusted checker, not source/SQLite-controlled executable.
    with tempfile.TemporaryDirectory(prefix="annotation-check-",dir=parent) as d:
        p=pathlib.Path(d)/"program.json";p.write_bytes(raw)
        executable=pathlib.Path(d)/"trusted-checker";executable.write_bytes(checker_bytes);executable.chmod(0o700)
        try:r=subprocess.run([str(executable),"check",str(p)],capture_output=True,timeout=60)
        except (OSError,subprocess.TimeoutExpired) as e:raise NoteError("E_CHECKER",str(e)) from e
        try:result=json.loads(r.stdout)
        except Exception as e:raise NoteError("E_CHECKER","native checker returned invalid receipt") from e
        require(SHA(checker.read_bytes())==actual,"E_CHECKER","checker changed while executing")
        require(r.returncode==0 and result.get("ok") is True,"E_SOURCE",compact(result))
    return actual
def anchor_row(row):
    return dict(row,selector=json.loads(row["selector"]))
class Store:
    def __init__(self,path,readonly=False):
        self.path=pathlib.Path(path).resolve()
        require(self.path.is_file(),"E_PROJECT","annotation project missing")
        self.db=sqlite3.connect(self.path.as_uri()+("?mode=ro" if readonly else "?mode=rw"),uri=True,isolation_level=None,timeout=20)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=20000")
    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    @classmethod
    def init(cls,path,raw,application,title,modules,checker):
        path=pathlib.Path(path).resolve();require(not path.exists(),"E_PROJECT","refuse overwrite existing project")
        require(text_ok(application,256) and text_ok(title),"E_INPUT","application ID/title required")
        source=strict_json(raw);entities=index_graph(source)
        checker_sha=check_source(raw,checker,parent=path.parent)
        require(isinstance(modules,dict),"E_INPUT","modules map required")
        seen=set()
        for module,defs in modules.items():
            require(text_ok(module,256) and module!="unassigned" and isinstance(defs,list),"E_INPUT","invalid module assignment")
            for did in defs:
                require(type(did) is str and did in source["defs"] and did not in seen,"E_TARGET","unknown/multiply assigned definition")
                seen.add(did)
        # O_EXCL prevents competing independent project creation.
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        db=sqlite3.connect(path,isolation_level=None)
        try:
            db.execute("PRAGMA foreign_keys=ON");db.executescript(SCHEMA)
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO meta VALUES(1,?,?,1,1,?)",(application,title,checker_sha))
            db.execute("INSERT INTO programs VALUES(1,?,?,?)",(digest(source),SHA(raw),raw))
            def insert(e):
                aid=identity()
                db.execute("INSERT INTO anchors VALUES(?,?,?,?,?,?,?,?,?,?,?)",(aid,e.kind,e.key,e.defid,e.evidence,e.scope_hash,e.label,"active",None,1,1))
                db.execute("INSERT INTO anchor_history VALUES(?,?,?,?,?,?,?)",(aid,1,1,e.key,e.evidence,"active",None))
                return aid
            insert(Entity({"kind":"application","id":application},digest({"id":application,"title":title}),None,title,title))
            ids={e.key:insert(e) for e in entities.values()}
            for module,defs in modules.items():
                db.execute("INSERT INTO modules VALUES(?,?)",(module,module))
                insert(Entity({"kind":"module","id":module},digest({"id":module,"title":module}),None,module,module))
                for did in defs:db.execute("INSERT INTO members VALUES(?,?)",(ids[selector_key({"kind":"definition","def":did})],module))
            db.execute("INSERT INTO events VALUES(1,'init',?)",(compact({"entity_count":len(entities),"module_count":len(modules)}),));db.commit()
        except Exception:
            db.rollback();db.close()
            # This exact file was created by this exclusive init attempt.
            path.unlink();raise
        db.close()
        return cls(path)
    def meta(self):
        row=self.db.execute("SELECT * FROM meta WHERE id=1").fetchone()
        require(row is not None,"E_PROJECT","invalid project")
        return dict(row)
    def head(self):
        m=self.meta();p=self.db.execute("SELECT semantic_sha,bytes_sha FROM programs WHERE rev=?",(m["program_rev"],)).fetchone()
        return {**m,**dict(p)}
    def source(self):
        m=self.meta();p=self.db.execute("SELECT source,semantic_sha,bytes_sha FROM programs WHERE rev=?",(m["program_rev"],)).fetchone()
        require(p is not None,"E_PROJECT","missing program version")
        raw=bytes(p["source"]);source=strict_json(raw)
        require(SHA(raw)==p["bytes_sha"] and digest(source)==p["semantic_sha"],"E_PROJECT","source integrity mismatch")
        return raw,source
    @contextlib.contextmanager
    def transaction(self,expected,kind):
        require(type(expected) is int and expected>=1,"E_INPUT","exact expected project revision required")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            m=self.meta()
            require(m["head"]==expected,"E_STALE","project revision changed")
            new=expected+1
            detail={}
            yield new,m,detail
            self.db.execute("UPDATE meta SET head=? WHERE id=1",(new,))
            self.db.execute("INSERT INTO events VALUES(?,?,?)",(new,kind,compact(detail)))
            self.db.commit()
        except Exception:
            self.db.rollback();raise
    def anchors(self,defid=None,kind=None,status=None):
        query="SELECT * FROM anchors WHERE 1=1";params=[]
        if defid is not None:query+=" AND defid=?";params.append(defid)
        if kind is not None:query+=" AND kind=?";params.append(kind)
        if status is not None:query+=" AND status=?";params.append(status)
        return [anchor_row(r) for r in self.db.execute(query+" ORDER BY selector,id",params)]
    def get_anchor(self,target):
        if type(target) is str:row=self.db.execute("SELECT * FROM anchors WHERE id=?",(target,)).fetchone()
        elif isinstance(target,dict):row=self.db.execute("SELECT * FROM anchors WHERE selector=? AND status='active'",(selector_key(target),)).fetchone()
        else:row=None
        require(row is not None,"E_TARGET","unknown active target or anchor")
        return anchor_row(row)
    def add_many(self,items,expected):
        require(isinstance(items,list) and 1<=len(items)<=10000,"E_INPUT","notes batch required")
        result=[]
        with self.transaction(expected,"add_notes") as (rev,m,detail):
            for item in items:
                require(isinstance(item,dict) and set(item)=={"target","text"} and text_ok(item["text"]),"E_INPUT","invalid note text/target")
                anchor=self.get_anchor(item["target"])
                require(anchor["status"]=="active","E_ORPHAN","cannot attach new note to orphan")
                aid=identity();text=item["text"]
                self.db.execute("INSERT INTO notes VALUES(?,?,?,1,?,?,0)",(aid,anchor["id"],text,rev,rev))
                self.db.execute("INSERT INTO note_history VALUES(?,1,?,0,?)",(aid,text,rev))
                result.append({"note_id":aid,"anchor_id":anchor["id"],"version":1})
            detail["note_ids"]=[x["note_id"] for x in result]
        return {"head":expected+1,"notes":result}
    def edit(self,note_id,text,expected,delete=False):
        require(delete or text_ok(text),"E_INPUT","valid note text required")
        with self.transaction(expected,"delete_note" if delete else "edit_note") as (rev,m,detail):
            row=self.db.execute("SELECT * FROM notes WHERE id=? AND deleted=0",(note_id,)).fetchone()
            require(row is not None,"E_NOTE","unknown or deleted note")
            version=row["version"]+1;text=row["text"] if delete else text
            self.db.execute("UPDATE notes SET text=?,version=?,updated_rev=?,deleted=? WHERE id=?",(text,version,rev,int(delete),note_id))
            self.db.execute("INSERT INTO note_history VALUES(?,?,?,?,?)",(note_id,version,text,int(delete),rev))
            detail["note_id"]=note_id
        return {"head":expected+1,"note_id":note_id,"version":version,"deleted":delete}
    def query(self,defid=None,target=None,include_deleted=False):
        query="SELECT n.*,a.kind,a.selector,a.defid,a.evidence,a.status,a.reason,a.program_rev AS anchor_program_rev,a.changed_rev FROM notes n JOIN anchors a ON n.anchor=a.id WHERE 1=1";params=[]
        if not include_deleted:query+=" AND n.deleted=0"
        if defid is not None:query+=" AND a.defid=?";params.append(defid)
        if target is not None:
            anchor=self.get_anchor(target);query+=" AND a.id=?";params.append(anchor["id"])
        return [dict(r,selector=json.loads(r["selector"])) for r in self.db.execute(query+" ORDER BY n.created_rev,n.id",params)]
    def preview(self,expected):
        # Consistent read snapshot; independent source checker executes outside
        # write lock; compare head again on final transaction.
        self.db.execute("BEGIN")
        try:
            meta=self.meta();require(meta["head"]==expected,"E_STALE","project revision changed")
            raw,source=self.source();anchors=self.anchors(status="active")
            self.db.commit();return meta,raw,source,anchors
        except Exception:self.db.rollback();raise
    def _publish(self,expected,meta,raw,source,anchors,new_entities,chosen,kind):
        # chosen maps old active anchor IDs to exact new entity or None
        claimed={}
        for aid,e in chosen.items():
            if e is not None:
                require(e.key not in claimed,"E_MIGRATION","two old anchors target one entity")
                claimed[e.key]=aid
        with self.transaction(expected,kind) as (rev,m,detail):
            require(m["program_rev"]==meta["program_rev"],"E_STALE","program revision changed")
            pr=m["program_rev"]+1
            self.db.execute("INSERT INTO programs VALUES(?,?,?,?)",(pr,digest(source),SHA(raw),raw))
            # Temporarily retire old source anchors; then set exact targets.
            # Unique active-selector constraint handles reorder swaps atomically.
            source_anchors=[a for a in anchors if a["kind"] not in ("application","module")]
            self.db.executemany("UPDATE anchors SET status='orphan' WHERE id=?",[(a["id"],) for a in source_anchors])
            kept=orphaned=0
            for a in source_anchors:
                aid=a["id"];e=chosen.get(aid)
                if e is None:
                    reason="source entity removed or changed without explicit identity mapping"
                    self.db.execute("UPDATE anchors SET status='orphan',reason=?,changed_rev=? WHERE id=?",(reason,rev,aid))
                    # Preserve last known program/version and evidence for orphan.
                    self.db.execute("INSERT INTO anchor_history VALUES(?,?,?,?,?,?,?)",(aid,rev,a["program_rev"],compact(a["selector"]),a["evidence"],"orphan",reason));orphaned+=1
                else:
                    self.db.execute("UPDATE anchors SET selector=?,defid=?,evidence=?,scope_hash=?,label=?,status='active',reason=NULL,program_rev=?,changed_rev=? WHERE id=?",(e.key,e.defid,e.evidence,e.scope_hash,e.label,pr,rev,aid))
                    self.db.execute("INSERT INTO anchor_history VALUES(?,?,?,?,?,?,?)",(aid,rev,pr,e.key,e.evidence,"active",None));kept+=1
            created=0
            for key,e in new_entities.items():
                if key in claimed:continue
                aid=identity()
                self.db.execute("INSERT INTO anchors VALUES(?,?,?,?,?,?,?,?,?,?,?)",(aid,e.kind,e.key,e.defid,e.evidence,e.scope_hash,e.label,"active",None,pr,rev))
                self.db.execute("INSERT INTO anchor_history VALUES(?,?,?,?,?,?,?)",(aid,rev,pr,e.key,e.evidence,"active",None));created+=1
            self.db.execute("UPDATE meta SET program_rev=? WHERE id=1",(pr,))
            detail.update(kept=kept,orphaned=orphaned,created=created,semantic_sha=digest(source))
        return {"head":expected+1,"program_rev":pr,"semantic_sha":digest(source),"kept":kept,"orphaned":orphaned,"created":created}
    def replace(self,raw,expected,checker,migrations=None):
        meta,old_raw,old,anchors=self.preview(expected)
        new=strict_json(raw);entities=index_graph(new)
        check_source(raw,checker,meta["checker_sha"],self.path.parent)
        migrations=[] if migrations is None else migrations
        require(isinstance(migrations,list),"E_MIGRATION","migration list required")
        old_ids={a["id"]:a for a in anchors if a["kind"] not in ("application","module")}
        explicit={}
        for entry in migrations:
            require(isinstance(entry,dict) and set(entry)=={"anchor_id","old_sha","target","new_sha","allow_changed"} and type(entry["allow_changed"]) is bool,
                    "E_MIGRATION","migration requires exact old/new evidence and explicit change policy")
            a=old_ids.get(entry["anchor_id"]);target=entities.get(selector_key(entry["target"]))
            require(a is not None and target is not None and a["kind"]==target.kind and a["id"] not in explicit,"E_MIGRATION","invalid or duplicate anchor migration")
            require(a["evidence"]==entry["old_sha"] and target.evidence==entry["new_sha"],"E_MIGRATION","migration evidence mismatch")
            require(entry["allow_changed"] or a["evidence"]==target.evidence,"E_MIGRATION","changed content requires explicit migration approval")
            explicit[a["id"]]=target
        chosen={}
        for aid,a in old_ids.items():
            if aid in explicit:chosen[aid]=explicit[aid];continue
            target=entities.get(selector_key(a["selector"]))
            if target is None:chosen[aid]=None;continue
            if a["kind"] in POS_KINDS:
                # Never infer identity by matching reused array index/value.
                # Only if entire containing body is unchanged is its locator
                # independently unchanged (other defs may change).
                if a["scope_hash"]!=target.scope_hash or a["evidence"]!=target.evidence:target=None
            elif a["kind"]=="variable":
                # Stable slot, not runtime object or lexical lifetime. An
                # arbitrary edit changing occurrence topology is ambiguous.
                if a["evidence"]!=target.evidence:target=None
            chosen[aid]=target
        return self._publish(expected,meta,raw,new,anchors,entities,chosen,"replace_source")
    def move(self,anchor_id,to_index,expected,checker):
        meta,old_raw,old,anchors=self.preview(expected)
        anchor=next((a for a in anchors if a["id"]==anchor_id),None)
        require(anchor is not None and anchor["kind"] in POS_KINDS,"E_TARGET","move requires active positional anchor")
        selector=anchor["selector"];path=selector["path"]
        require(path and type(path[-1]) is int and type(to_index) is int,"E_MOVE","only explicit within-list reorder in V1")
        d=old["defs"][selector["def"]];parent=path[:-1];nodes=path_value(d,parent);i=path[-1]
        require(isinstance(nodes,list) and 0<=i<len(nodes) and 0<=to_index<len(nodes),"E_MOVE","invalid list destination")
        require(i!=to_index,"E_MOVE","destination already occupies same index")
        # Explicit edit intent fixes identity even if two equal JSON subtrees
        # swap; the array index is updated as the result of the edit, not guessed.
        new=copy.deepcopy(old);target=path_value(new["defs"][selector["def"]],parent)
        target.insert(to_index,target.pop(i));raw=canonical(new)+b"\n";entities=index_graph(new)
        check_source(raw,checker,meta["checker_sha"],self.path.parent)
        def moved_index(n):
            if n==i:return to_index
            if i<to_index and i<n<=to_index:return n-1
            if to_index<i and to_index<=n<i:return n+1
            return n
        chosen={}
        for a in anchors:
            if a["kind"] in ("application","module"):continue
            s=copy.deepcopy(a["selector"])
            if a["kind"] in POS_KINDS and s["def"]==selector["def"]:
                p=s["path"]
                if len(p)>len(parent) and p[:len(parent)]==parent and type(p[len(parent)]) is int:
                    p[len(parent)]=moved_index(p[len(parent)])
            e=entities.get(selector_key(s))
            require(e is not None,"E_MOVE","explicit reorder lost semantic object")
            chosen[a["id"]]=e
        return self._publish(expected,meta,raw,new,anchors,entities,chosen,"move_object")
    @contextlib.contextmanager
    def read_snapshot(self):
        self.db.execute("BEGIN")
        try:yield
        except Exception:self.db.rollback();raise
        else:self.db.commit()
    def graph_map(self):
        with self.read_snapshot():return self._graph_map()
    def _graph_map(self):
        raw,source=self.source();anchors=self.anchors(status="active")
        by_key={selector_key(a["selector"]):a for a in anchors}
        notes=self.query();by_anchor={}
        for note in notes:by_anchor.setdefault(note["anchor"],[]).append(note)
        entities=index_graph(source)
        def detail(a):
            obj=dict(a,notes=by_anchor.get(a["id"],[]));e=entities.get(selector_key(a["selector"]))
            if e is not None:
                obj["preview"]=compact(e.sample)[:280]
                if e.kind=="operation":obj["human"]=presentation.stmt(e.sample)
                elif e.kind in ("call","condition","value") and e.label!="literal payload":obj["human"]=presentation.detail_expr(e.sample)
                elif e.kind=="value":obj["human"]={"label":"常量数据","expression":presentation.lit(e.sample)}
                elif e.kind=="data_edge" and isinstance(e.sample,dict):
                    obj["human"]={"label":"数据连接","expression":str(e.sample.get("port",e.sample.get("field","?")))+" ← "+presentation.expr(e.sample.get("value"))}
                if e.kind=="call" and isinstance(e.sample,dict):
                    target=e.sample.get("target")
                    if type(target) is str and target in source["defs"]:
                        obj["target_definition"]=by_key[selector_key({"kind":"definition","def":target})]["id"]
            return obj
        modules=[dict(r) for r in self.db.execute("SELECT * FROM modules ORDER BY id")]
        membership={r["def_anchor"]:r["module"] for r in self.db.execute("SELECT * FROM members")}
        grouped={m["id"]:{"id":m["id"],"anchor":detail(by_key[selector_key({"kind":"module","id":m["id"]})]),"definitions":[]} for m in modules}
        grouped["unassigned"]={"id":"unassigned","anchor":None,"definitions":[]}
        for did in source["defs"]:
            a=by_key[selector_key({"kind":"definition","def":did})]
            module=membership.get(a["id"],"unassigned")
            definition=detail(a);definition["flow"]=presentation.flow(source["defs"][did]);definition["objects"]=[detail(x) for x in anchors if x["defid"]==did and x["kind"]!="definition"]
            # Direct links from the derived source flow to actual unique
            # operation/condition anchors, not a second manually keyed map.
            def flow_links(steps):
                for step in steps:
                    op=by_key.get(selector_key({"kind":"operation","def":did,"path":step["path"]}))
                    if op:step["anchor_id"]=op["id"];step["note_count"]=len(by_anchor.get(op["id"],[]))
                    cond=by_key.get(selector_key({"kind":"condition","def":did,"path":step["path"]+["cond"]}))
                    if cond:step["condition_anchor"]=cond["id"];step["condition_note_count"]=len(by_anchor.get(cond["id"],[]))
                    flow_links(step.get("body",[]));flow_links(step.get("alternative",[]))
            flow_links(definition["flow"]["steps"])
            for port in definition["flow"]["inputs"]:
                pa=by_key[selector_key({"kind":"port","def":did,"port":port["port"]})]
                port["anchor_id"]=pa["id"];port["notes"]=by_anchor.get(pa["id"],[])
            grouped[module]["definitions"].append(definition)
        app=detail(by_key[selector_key({"kind":"application","id":self.meta()["application"]})])
        return {"schema":"bind-note-code-map-v1","head":self.head(),"application":app,"modules":[v for v in grouped.values() if v["definitions"] or v["anchor"]],"orphans":[n for n in notes if n["status"]=="orphan"]}
    def envelope(self):
        with self.read_snapshot():return self._envelope()
    def _envelope(self):
        raw,source=self.source()
        return {"schema":"bind-annotated-v1","program":source,"metadata":{"head":self.head(),"anchors":self.anchors(),"notes":self.query(include_deleted=True),"modules":[dict(r) for r in self.db.execute("SELECT * FROM modules ORDER BY id")],"members":[dict(r) for r in self.db.execute("SELECT * FROM members ORDER BY def_anchor")]}}
def export_new(path,data):
    with pathlib.Path(path).open("xb") as f:f.write(data)
def render_map(graph,full=False):
    esc=lambda x:html.escape(str(x),quote=True)
    css="""body{font:16px system-ui;margin:20px;background:#f5f7fc;color:#15233a}details{margin:8px 0;padding:8px;border:1px solid #d8e0ee;border-radius:9px;background:#fff}summary{cursor:pointer;font-weight:600}small,code{color:#435775;overflow-wrap:anywhere}.cards{display:flex;flex-wrap:wrap;gap:8px;margin:8px}.note{padding:10px;background:#fff3b2;border:1px solid #e0c86e;border-radius:8px;max-width:620px;white-space:pre-wrap;overflow-wrap:anywhere}.orphan{background:#ffe8e8}.object{margin-left:14px}.pill{font-size:12px;background:#dce8ff;border-radius:20px;padding:2px 7px;margin-left:6px}h1{font-size:24px}a{color:#255aab}.flow{background:#eef6ff;border-left:4px solid #4e86c7;padding:8px;margin:12px 0}.flow li{padding:4px}.human{color:#214a80;padding:5px 0;overflow-wrap:anywhere}.sub{font-weight:600;color:#435775}"""
    def cards(notes):
        if not notes:return ""
        return '<div class="cards">'+''.join('<article class="note'+(' orphan' if n["status"]=="orphan" else '')+'"><small>Note '+esc(n["id"])+" · v"+str(n["version"])+"</small><br>"+esc(n["text"])+"</article>" for n in notes)+"</div>"
    def flow_steps(steps):
        out="<ol>"
        for step in steps:
            anchor=step.get("anchor_id")
            line=esc(step["line"])
            if anchor and (full or step.get("note_count")):line='<a href="#a-'+esc(anchor)+'">'+line+'</a>'
            out+='<li>'+line
            if step.get("note_count"):out+=f'<span class="pill">{step["note_count"]} 便签</span>'
            if step.get("condition_anchor") and (full or step.get("condition_note_count")):out+=' <a href="#a-'+esc(step["condition_anchor"])+'">条件对象</a>'
            if step.get("body"):out+=flow_steps(step["body"])
            if step.get("alternative"):out+='<div class="sub">'+esc(step.get("alternative_label","否则"))+"</div>"+flow_steps(step["alternative"])
            out+="</li>"
        return out+"</ol>"
    def human_flow(f):
        ports="，".join('<a href="#a-'+esc(x["anchor_id"])+'">'+esc(x["port"]+":"+compact(x["type"]))+"</a>" for x in f["inputs"]) or "无参数"
        port_notes="".join(cards(x.get("notes",[])) for x in f["inputs"])
        return '<section class="flow"><strong>输入：</strong>'+ports+' <span class="sub">→</span> <strong>输出：</strong>'+esc(compact(f["returns"]))+port_notes+flow_steps(f["steps"])+"</section>"
    def obj(a):
        human=a.get("human",{});h=human.get("line") or human.get("expression","")
        detail='<div class="human">'+esc(h)+'</div>' if h else ""
        if human.get("inputs"):
            detail+='<ul>'+''.join('<li>'+esc(x["label"]+" ← "+x["expression"])+'</li>' for x in human["inputs"])+'</ul>'
        if human.get("output"):detail+='<small>输出：'+esc(human["output"])+"</small>"
        link=('<a href="#a-'+esc(a["target_definition"])+'">打开调用定义 ↗</a>') if a.get("target_definition") else ""
        return '<details class="object" id="a-'+esc(a["id"])+'"><summary>'+esc(a["kind"]+" · "+a["label"])+f'<span class="pill">{len(a["notes"])} 便签</span></summary>'+cards(a["notes"])+detail+link+"<br><small>Anchor "+esc(a["id"])+" · source rev "+str(a["program_rev"])+" · evidence "+esc(a["evidence"])+'</small><br><code>'+esc(compact(a["selector"]))+'</code><br><code>'+esc(a.get("preview",""))+"</code></details>"
    body="<h1>"+esc(graph["application"]["label"])+" · Bind 对象便签</h1><p>程序版本 "+str(graph["head"]["program_rev"])+" / 项目修订 "+str(graph["head"]["head"])+" · 语义源 SHA <code>"+esc(graph["head"]["semantic_sha"])+"</code></p>"+cards(graph["application"]["notes"])
    for m in graph["modules"]:
        n=sum(len(d["notes"])+sum(len(x["notes"]) for x in d["objects"]) for d in m["definitions"])+(len(m["anchor"]["notes"]) if m["anchor"] else 0)
        body+=f'<details open><summary>{esc(m["id"])} · {len(m["definitions"])} 定义 · {n} 便签</summary>'
        if m["anchor"]:body+=cards(m["anchor"]["notes"])
        for d in m["definitions"]:
            n=len(d["notes"])+sum(len(x["notes"]) for x in d["objects"])
            annotated=[x for x in d["objects"] if x["notes"]]
            other=[x for x in d["objects"] if not x["notes"]]
            body+='<details id="a-'+esc(d["id"])+'"><summary>'+esc(d["label"])+f'<span class="pill">{n} 便签</span></summary>'+cards(d["notes"])+human_flow(d["flow"])
            if annotated:body+='<h4>已贴便签的对象</h4>'+''.join(obj(x) for x in annotated)
            if other and full:body+='<details><summary>其他可贴便签的源对象（'+str(len(other))+'）</summary>'+''.join(obj(x) for x in other)+"</details>"
            elif other:body+='<small>另有 '+str(len(other))+' 个可贴便签对象（完整编辑器或 --full 图查看）。</small>' 
            body+="</details>"
        body+="</details>"
    if graph["orphans"]:body+='<details open><summary>失去目标的便签 · '+str(len(graph["orphans"]))+'</summary>'+cards(graph["orphans"])+'</details>'
    script="""<script>document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#a-"]');if(!a)return;const node=document.getElementById(a.hash.slice(1));if(!node)return;for(let p=node;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;});</script>"""
    return ("<!doctype html><html lang=\"zh-CN\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Bind 对象便签</title><style>"+css+"</style><body>"+body+script+"</body></html>").encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest="cmd",required=True)
    x=sp.add_parser("init");x.add_argument("db");x.add_argument("source");x.add_argument("--app-id",required=True);x.add_argument("--title",required=True);x.add_argument("--modules");x.add_argument("--checker",required=True)
    for cmd in ("head","anchors","query","export-program","export-envelope","map","add","add-batch","edit","delete","move","replace"):
        x=sp.add_parser(cmd);x.add_argument("db")
        if cmd in ("add","add-batch","edit","delete","move","replace"):x.add_argument("--expect",type=int,required=True)
        if cmd=="anchors":x.add_argument("--def",dest="defid");x.add_argument("--kind");x.add_argument("--status")
        if cmd=="query":x.add_argument("--def",dest="defid");x.add_argument("--target");x.add_argument("--anchor");x.add_argument("--deleted",action="store_true")
        if cmd in ("export-program","export-envelope"):x.add_argument("output")
        if cmd=="map":x.add_argument("--html");x.add_argument("--json");x.add_argument("--full",action="store_true")
        if cmd=="add":x.add_argument("--target");x.add_argument("--anchor");x.add_argument("--text",required=True)
        if cmd=="add-batch":x.add_argument("file")
        if cmd in ("edit","delete"):x.add_argument("note_id")
        if cmd=="edit":x.add_argument("--text",required=True)
        if cmd=="move":x.add_argument("--anchor",required=True);x.add_argument("--to-index",type=int,required=True);x.add_argument("--checker",required=True)
        if cmd=="replace":x.add_argument("source");x.add_argument("--migrations");x.add_argument("--checker",required=True)
    a=p.parse_args()
    def target(opt,anchor):
        require(not(opt and anchor),"E_INPUT","one target selector or anchor ID")
        return strict_json(opt.encode()) if opt else anchor
    try:
        if a.cmd=="init":
            modules=strict_json(pathlib.Path(a.modules).read_bytes()) if a.modules else {}
            with Store.init(a.db,pathlib.Path(a.source).read_bytes(),a.app_id,a.title,modules,a.checker) as s:r=s.head()
        else:
            readonly=a.cmd not in ("add","add-batch","edit","delete","move","replace")
            with Store(a.db,readonly=readonly) as s:
                if a.cmd=="head":r=s.head()
                elif a.cmd=="anchors":r=s.anchors(a.defid,a.kind,a.status)
                elif a.cmd=="query":r=s.query(a.defid,target(a.target,a.anchor),a.deleted)
                elif a.cmd=="export-program":raw,_=s.source();export_new(a.output,raw);r={"path":a.output,"bytes_sha":SHA(raw)}
                elif a.cmd=="export-envelope":export_new(a.output,canonical(s.envelope())+b"\n");r={"path":a.output}
                elif a.cmd=="map":
                    graph=s.graph_map()
                    if a.html:export_new(a.html,render_map(graph,a.full))
                    if a.json:export_new(a.json,canonical(graph)+b"\n")
                    r={"html":a.html,"json":a.json,"definitions":sum(len(x["definitions"]) for x in graph["modules"]),"orphans":len(graph["orphans"])} if a.html or a.json else graph
                elif a.cmd=="add":r=s.add_many([{"target":target(a.target,a.anchor),"text":a.text}],a.expect)
                elif a.cmd=="add-batch":r=s.add_many(strict_json(pathlib.Path(a.file).read_bytes()),a.expect)
                elif a.cmd=="edit":r=s.edit(a.note_id,a.text,a.expect)
                elif a.cmd=="delete":r=s.edit(a.note_id,None,a.expect,True)
                elif a.cmd=="move":r=s.move(a.anchor,a.to_index,a.expect,a.checker)
                elif a.cmd=="replace":r=s.replace(pathlib.Path(a.source).read_bytes(),a.expect,a.checker,strict_json(pathlib.Path(a.migrations).read_bytes()) if a.migrations else None)
        print(compact({"ok":True,"result":r}))
        return 0
    except (NoteError,OSError,sqlite3.Error,UnicodeError,ValueError) as e:
        print(compact({"ok":False,"code":getattr(e,"code","E_IO"),"message":str(e)}));return 1
if __name__=="__main__":raise SystemExit(main())
