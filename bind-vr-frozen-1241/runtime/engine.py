"""One event-driven engine for checked Bind activation graphs.

Execution is an explicit continuation machine. Virtual event scheduling and
shared-cell transactions are separate from host threads; independent Engine
roots can run in the real TaskGroup against the same CellStore/VersionStore.
No business names, fake payments, or Python eval/exec appear here.
"""
from __future__ import annotations
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field
from heapq import heappush, heappop
from itertools import count
import math
from types import GeneratorType

from .heap import Heap, Ref, HeapError, references
from .versioning import VersionStore, VersionError
from .concurrency import CellStore, CancellationToken, ConcurrencyError
from .checker import check

MIN_I64, MAX_I64 = -(1 << 63), (1 << 63) - 1
TERMINAL = frozenset(('returned', 'error', 'cancelled', 'timed_out'))


class EngineError(RuntimeError):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(f'{code}: {message}')


def need(condition, code, message):
    if not condition:
        raise EngineError(code, message)


def integer(value):
    need(type(value) is int and MIN_I64 <= value <= MAX_I64, 'E_TYPE', 'expected exact i64')
    return value


def checked_i64(value):
    need(MIN_I64 <= value <= MAX_I64, 'E_OVERFLOW', 'signed i64 overflow')
    return value


def boolean(value):
    need(type(value) is bool, 'E_TYPE', 'expected bool')
    return value


MAX_VALUE_NODES = 2_000_000
MAX_VALUE_BYTES = 64 * 1024 * 1024
MAX_VALUE_DEPTH = 192


def _text_size(text):
    need(len(text)<=MAX_VALUE_BYTES,'E_RESOURCE','logical value text limit')
    try:
        if text.isascii():return len(text)
        total=0
        for i in range(0,len(text),4096):
            total+=len(text[i:i+4096].encode('utf-8'))
            need(total<=MAX_VALUE_BYTES,'E_RESOURCE','logical value text limit')
        return total
    except UnicodeError as cause:raise EngineError('E_TYPE','invalid Unicode text') from cause


def value_size(value):
    """Bound logical expansion of runtime value trees before materialization.

    A Ref is an opaque leaf. Memoized subtrees are counted for every logical
    occurrence; raw host container cycles are rejected, not made into Ref edges.
    Logical size is a safety bound, not a measurement of exact host memory.
    """
    memo, active = {}, set()
    def bounded(n,b,d):
        need(n<=MAX_VALUE_NODES and b<=MAX_VALUE_BYTES and d<=MAX_VALUE_DEPTH,
             'E_RESOURCE','logical runtime value limit exceeded')
        return n,b,d
    def walk(v, level=0):
        need(level<=MAX_VALUE_DEPTH,'E_RESOURCE','runtime value depth limit')
        t=type(v)
        if t is str:return bounded(1,8+_text_size(v),0)
        if t in (bool,type(None),Ref):return 1,8,0
        if t is int:integer(v);return 1,8,0
        if t is float:
            need(math.isfinite(v),'E_TYPE','nonfinite runtime value');return 1,8,0
        need(t in (dict,list,tuple),'E_TYPE','non-language runtime value')
        identity=id(v)
        need(identity not in active,'E_TYPE','raw host cyclic container; use heap references')
        if identity in memo:
            result=memo[identity];need(level+result[2]<=MAX_VALUE_DEPTH,'E_RESOURCE','runtime value depth limit');return result
        bounded(1+len(v),8+len(v)*8,0)
        active.add(identity);n,b,d=1,8,0
        children=v.items() if t is dict else ((None,x) for x in v)
        for key,item in children:
            if t is dict:
                need(type(key) is str,'E_TYPE','record keys must be text');b+=8+_text_size(key)
            a,z,depth=walk(item,level+1)
            n,b,d=bounded(n+a,b+z,max(d,depth+1))
        active.remove(identity);memo[identity]=(n,b,d);return n,b,d
    return walk(value)


def detached(value):
    # Runtime handles are immutable leaves, not raw Python cycle authority.
    value_size(value)
    return deepcopy(value)


@dataclass(frozen=True)
class Tick:
    op: str


@dataclass(frozen=True)
class Call:
    target: object
    args: dict


@dataclass(frozen=True)
class Await:
    event: str
    timeout: int | None


@dataclass(frozen=True)
class Spawn:
    group: int
    target: str
    args: dict


@dataclass(frozen=True)
class Join:
    group: int


@dataclass(frozen=True)
class Atomic:
    body: list


class End(Exception):
    def __init__(self, reason, value):
        self.reason, self.value = reason, value


class Driver:
    """Explicit stack for nested expression/activation generators, never yield-from."""
    def __init__(self, root):
        self.stack = [root]
        self.value = None
        self.error = None
        self.done = False

    def advance(self):
        while self.stack:
            task = self.stack[-1]
            try:
                if self.error is not None:
                    error, self.error = self.error, None
                    request = task.throw(error)
                else:
                    value, self.value = self.value, None
                    request = task.send(value)
            except StopIteration as stop:
                self.stack.pop(); self.value = stop.value; self.error = None
            except Exception as error:
                self.stack.pop(); self.value = None; self.error = error
            else:
                if isinstance(request, GeneratorType):
                    self.stack.append(request)
                else:
                    return request
        self.done = True
        if self.error is not None:
            error, self.error = self.error, None
            raise error
        return None

    def close(self):
        first = None
        while self.stack:
            try: self.stack.pop().close()
            except BaseException as error:
                if first is None: first = error
        self.done = True; self.value = self.error = None
        if first is not None: raise first


@dataclass
class Context:
    id: int
    parent: int | None
    root: int
    target: str
    lease: object
    token: CancellationToken
    arguments: dict = field(default_factory=dict)
    captures: dict = field(default_factory=dict)
    group: int | None = None
    status: str = 'pending'
    lifecycle: str = 'Active'
    locals: dict = field(default_factory=dict)
    roots: dict = field(default_factory=dict)
    temps: list = field(default_factory=list)
    inbox: deque = field(default_factory=deque)
    children: set = field(default_factory=set)
    groups: set = field(default_factory=set)
    driver: Driver | None = None
    definition: dict | None = None
    waiting: object = None
    generation: int = 0
    tx: object = None
    captured_ports: set = field(default_factory=set)
    inferred: dict = field(default_factory=dict)
    commits: list = field(default_factory=list)
    @property
    def version(self): return self.lease.version


@dataclass
class Group:
    id: int
    owner: int
    limit: int
    max_pending: int
    closed: bool = False
    pending: deque = field(default_factory=deque)
    active: set = field(default_factory=set)
    tasks: list = field(default_factory=list)
    task_set: set = field(default_factory=set)
    pending_ids: set = field(default_factory=set)
    rows: dict = field(default_factory=dict)
    waiters: set = field(default_factory=set)
    peak: int = 0


class Engine:
    def __init__(self, graph_or_store, *, heap=None, cells=None, primitives=None,
                 hosts=None, budget=10_000_000, token=None):
        need(type(budget) is int and budget>0,'E_BUDGET','positive instruction budget required')
        self.primitives = {} if primitives is None else detached(primitives)
        self.hosts = {} if hosts is None else dict(hosts)
        self._check_graph = lambda graph: check(graph, primitives=self.primitives)
        self.store = graph_or_store if isinstance(graph_or_store, VersionStore) else VersionStore(graph_or_store, validator=self._check_graph)
        # A caller-provided store might not have a validator. Check each newly
        # encountered version before admitting any root to it.
        self.checked_versions = set()
        self.definition_cache = {}
        self.heap = Heap() if heap is None else heap
        self.cells = CellStore() if cells is None else cells
        self.default_token = token
        self.budget = budget; self.steps = 0; self.now = 0
        self._ids = count(1); self._group_ids = count(1); self._sequence = count(1)
        self.contexts = {}; self.outcomes = {}; self.groups = {}
        self.ready = deque(); self.scheduled = []; self.events = []; self.late_events = []
        self.result_roots = {}; self.last_context = None
        self.commit_receipts = []
        self.metrics = {'peak_contexts':0, 'peak_active':0, 'calls':0,'spawns':0,'commits':0,'transaction_attempts':0,'peak_group_active':0,'peak_group_pending':0}
        self._active = 0

    def _validate_version(self, lease):
        key = (lease.version,lease.content_hash)
        if key not in self.checked_versions:
            self._check_graph(lease.graph); self.checked_versions.add(key)

    def _definition(self,lease,fid):
        key=(lease.version,fid)
        if key not in self.definition_cache:self.definition_cache[key]=lease.get(fid)
        return self.definition_cache[key]

    def _infer(self,value):
        if value is None:return 'unit'
        if type(value) is bool:return 'bool'
        if type(value) is int:return 'i64'
        if type(value) is str:return 'text'
        if type(value) is list:
            ts=[self._infer(x) for x in value]
            return {'list':ts[0] if ts and all(t==ts[0] for t in ts) else 'any'}
        if type(value) is dict:return {'record':{k:self._infer(v) for k,v in value.items()}}
        return 'any'

    def _matches(self,value,typ,inferred,variables,depth=0):
        if depth>160:raise EngineError('E_RESOURCE','runtime value nesting limit')
        if typ=='any':return True
        if type(typ) is str and typ in variables:
            actual=self._infer(value)
            if typ not in inferred:inferred[typ]=actual;return True
            return self._matches(value,inferred[typ],{},(),depth+1)
        if typ=='i64':return type(value) is int and MIN_I64<=value<=MAX_I64
        if typ=='bool':return type(value) is bool
        if typ=='text':
            if type(value) is not str:return False
            try:value.encode('utf-8');return True
            except UnicodeError:return False
        if typ=='unit':return value is None
        if typ in ('group','task','context'):return type(value) is int and value>0
        if type(typ) is not dict:return False
        if 'list' in typ:return type(value) is list and all(self._matches(x,typ['list'],inferred,variables,depth+1) for x in value)
        if 'record' in typ:return type(value) is dict and value.keys()==typ['record'].keys() and all(self._matches(value[k],t,inferred,variables,depth+1) for k,t in typ['record'].items())
        if 'cell' in typ:return type(value) is Ref and self.heap.kind(value)=='cell' and self._matches(self.heap.get(value),typ['cell'],inferred,variables,depth+1)
        if 'closure' in typ:
            if type(value) is not Ref or self.heap.kind(value)!='closure':return False
            target=self.heap.get(value);signature=typ['closure']
            if 'target' in signature and target['target']!=signature['target']:return False
            with self.heap.pin_version(value) as lease:
                definition=self._definition(lease,target['target'])
            return (definition['params'].keys()-target['captures'].keys())==signature['params'].keys()
        return False

    def _binding(self, ctx, name, value):
        need(type(name) is str and name, 'E_BIND', 'invalid local identity')
        if name in ctx.locals:
            self.heap.write(ctx.locals[name], value)
        else:
            ref, root = self.heap.allocate_rooted('binding', value)
            ctx.locals[name] = ref; ctx.roots[name] = root

    def _unbind(self, ctx, name):
        if name in ctx.locals:
            ctx.roots.pop(name).close(); del ctx.locals[name]

    def _lookup(self, ctx, name):
        need(name in ctx.locals,'E_REF',f'unknown local {name!r}')
        # Trusted runtime-only snapshot view. Heap writes replace the snapshot
        # atomically. No engine expression mutates a borrowed container. Root
        # cached referenced handles for this activation before suspension.
        value, refs = self.heap._view(ctx.locals[name])
        if refs:ctx.temps.append(self.heap.add_root(refs))
        return value

    def _retain(self, ctx, value):
        refs = tuple(references(value))
        if refs: ctx.temps.append(self.heap.add_root(refs))
        return value

    def _clear_temps(self,ctx):
        for root in ctx.temps: root.close()
        ctx.temps.clear()

    def _resolve_target(self, target, lease):
        if type(target) is Ref:
            need(self.heap.kind(target)=='closure','E_TYPE','expected closure')
            closure = self.heap.get(target)
            if lease is not None: lease.close()
            return closure['target'], self.heap.pin_version(target), closure['captures']
        need(type(target) is str and target,'E_REF','invalid definition target')
        return target, lease, {}

    def _new(self, target, args, *, parent=None, group=None, start=True, token=None, lease=None, register=True):
        # Own one lease per context, including registered-but-not-admitted tasks.
        incoming = lease if lease is not None else (parent.lease.child() if parent else self.store.pin())
        try:
            if target is None: target = incoming.graph['entry']
            fid, incoming, captured = self._resolve_target(target,incoming)
            self._validate_version(incoming)
            definition = self._definition(incoming,fid)
            need(type(args) is dict and not (args.keys() & captured.keys()) and
                 (args.keys() | captured.keys())==definition['params'].keys(),
                 'E_BIND','call must bind every stable parameter exactly once')
            cid=next(self._ids)
            actual_token=token or (parent.token if parent else self.default_token) or CancellationToken()
            ctx=Context(cid,parent.id if parent else None,parent.root if parent else cid,fid,incoming,
                        actual_token,detached(args),captured,group,definition=definition)
            ctx.captured_ports=set(captured)
            for port,typ in definition['params'].items():
                value=self.heap.get(captured[port]) if port in captured else args[port]
                need(self._matches(value,typ,ctx.inferred,definition.get('type_params',())),
                     'E_TYPE',f'argument {port!r} does not match parameter type')
            if register:
                self.contexts[cid]=ctx
                if parent: parent.children.add(cid)
                self.metrics['peak_contexts']=max(self.metrics['peak_contexts'],len(self.contexts))
                self.metrics['calls']+=1
            if start: self._admit(ctx, enqueue=register)
            return ctx
        except BaseException:
            if 'ctx' in locals():
                self.contexts.pop(ctx.id,None)
                if parent:parent.children.discard(ctx.id)
                self._dispose(ctx)
            else:incoming.close()
            raise

    def _admit(self,ctx,*,enqueue=True):
        for port,ref in ctx.captures.items():
            ctx.locals[port]=ref;ctx.roots[port]=self.heap.add_root(ref)
        for port,value in ctx.arguments.items(): self._binding(ctx,port,value)
        ctx.arguments={};ctx.captures={}
        ctx.driver=Driver(self._program(ctx));ctx.status='ready'
        if enqueue:
            self._active+=1;self.metrics['peak_active']=max(self.metrics['peak_active'],self._active)
            self.ready.append(ctx.id)

    def submit(self,target=None,args=None,*,token=None,version=None):
        incoming=self.store.pin(version)
        ctx=self._new(target,{} if args is None else args,token=token,lease=incoming)
        self.last_context=ctx.id
        return ctx.id

    def _program(self,ctx):
        try:
            yield self._block(ctx,ctx.definition['body'])
        except End as result:
            need(self._matches(result.value,ctx.definition['returns'],ctx.inferred,ctx.definition.get('type_params',())),
                 'E_TYPE','end payload does not match return type')
            return (result.reason,result.value)
        raise EngineError('E_END','definition finished without explicit end')

    def _edges(self,ctx,edges):
        result={}
        for edge in edges:
            port=edge['port'];need(port not in result,'E_BIND','duplicate parameter binding')
            result[port]=(yield self._expr(ctx,edge['value']))
        return result

    def _expr(self,ctx,node):
        yield Tick(node['op'])
        op=node['op']
        if op=='const': value=detached(node['value'])
        elif op=='ref': return self._lookup(ctx,node['id'])
        elif op=='record':
            value={}
            for key in sorted(node['fields']): value[key]=(yield self._expr(ctx,node['fields'][key]))
            value_size(value)
        elif op=='list':
            value=[]
            for item in node['items']: value.append((yield self._expr(ctx,item)))
            value_size(value)
        elif op=='prim':
            name=node['name'];args=[]
            for expr in node['args']:
                args.append((yield self._expr(ctx,expr)))
                if name in ('and','or') and len(args)==1:
                    b=boolean(args[0])
                    if (name=='and' and not b) or (name=='or' and b): return b
            value=self._primitive(ctx,name,args)
        elif op=='call':
            args=(yield self._edges(ctx,node['args']))
            value=(yield Call(node['target'],args))
        elif op=='closure':
            need(ctx.tx is None,'E_ATOMIC','closure allocation inside transaction')
            captured={}
            for edge in node['captures']:
                port= edge['port'];expr=edge['value']
                need(port not in captured,'E_BIND','duplicate capture')
                if expr['op']=='ref':
                    need(expr['id'] in ctx.locals,'E_REF','unbound capture')
                    captured[port]=ctx.locals[expr['id']]
                else:
                    item=(yield self._expr(ctx,expr));ref,root=self.heap.allocate_rooted('binding',item)
                    ctx.temps.append(root);captured[port]=ref
            value,root=self.heap.allocate_rooted('closure',{'target':node['target'],'captures':captured},version=ctx.lease)
            ctx.temps.append(root)
        elif op=='invoke':
            target=(yield self._expr(ctx,node['value']))
            args=(yield self._edges(ctx,node['args']))
            value=(yield Call(target,args))
        else: raise EngineError('E_OP',f'unknown expression {op!r}')
        return self._retain(ctx,value)

    def _block(self,ctx,body):
        for node in body:
            yield Tick(node['op'])
            yield self._statement(ctx,node)
            self._clear_temps(ctx)

    def _effective_active(self,ctx):
        # A closed/expired ancestor cannot be bypassed by an ordinary helper
        # call that creates a fresh local Context.
        while ctx is not None:
            if ctx.lifecycle!='Active':return False
            ctx=self.contexts.get(ctx.parent)
        return True

    def _action(self,ctx):
        need(self._effective_active(ctx),'E_EXPIRED','closed or expired context tree cannot initiate an action')
        ctx.token.check()

    def _statement(self,ctx,node):
        op=node['op']
        if op=='bind':
            if node['value'] is None:self._unbind(ctx,node['target'])
            else:self._binding(ctx,node['target'],(yield self._expr(ctx,node['value'])))
        elif op=='activate':
            while True:
                condition=boolean((yield self._expr(ctx,node['cond'])))
                if not condition:
                    yield self._block(ctx,node.get('else',[]));break
                yield self._block(ctx,node['body'])
                if node['mode']=='once':break
        elif op=='end':
            reason=node.get('reason','value')
            need(reason in ctx.definition.get('exits',['value']),'E_END','undeclared exit port')
            value=(yield self._expr(ctx,node['value']))
            raise End(reason,value)
        elif op=='emit':
            self._action(ctx);need(ctx.tx is None,'E_ATOMIC','emit inside transaction')
            value=(yield self._expr(ctx,node['value']))
            target=(yield self._expr(ctx,node['target'])) if 'target' in node else ctx.id
            self.events.append({'context':ctx.id,'target':target,'event':node['event'],'value':self.export(value),'time':self.now})
            self.post(target,node['event'],value)
        elif op=='wait':
            need(ctx.tx is None,'E_ATOMIC','wait inside transaction')
            timeout=(yield self._expr(ctx,node['timeout'])) if 'timeout' in node else None
            if timeout is not None:need(type(timeout) is int and 0<=timeout<=MAX_I64,'E_TYPE','invalid timeout')
            self._binding(ctx,node['target'],(yield Await(node['event'],timeout)))
        elif op=='spawn':
            self._action(ctx);need(ctx.tx is None,'E_ATOMIC','spawn inside transaction')
            gid=(yield self._expr(ctx,node['group']));args=(yield self._edges(ctx,node['args']))
            task=(yield Spawn(gid,node['target'],args))
            if 'bind' in node:self._binding(ctx,node['bind'],task)
        elif op=='join':
            need(ctx.tx is None,'E_ATOMIC','join inside transaction')
            gid=(yield self._expr(ctx,node['group']))
            self._binding(ctx,node['target'],(yield Join(gid)))
        elif op=='atomic':
            self._action(ctx);need(ctx.tx is None,'E_ATOMIC','nested atomic region unsupported')
            yield Atomic(node['body'])
        else:raise EngineError('E_OP',f'unknown activation {op!r}')

    def _primitive(self,ctx,name,args):
        if name=='int_add':name='add'
        if name=='less':name='lt'
        if name in ('add','sub','mul','div','mod','lt','le','gt','ge'):
            a,b=map(integer,args)
            if name=='add':return checked_i64(a+b)
            if name=='sub':return checked_i64(a-b)
            if name=='mul':return checked_i64(a*b)
            if name in ('div','mod'):
                need(b!=0,'E_DIV_ZERO','division by zero');q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
                return checked_i64(q if name=='div' else a-q*b)
            if name=='lt':return a<b
            if name=='le':return a<=b
            if name=='gt':return a>b
            if name=='ge':return a>=b
        if name=='eq' or name=='ne':
            # Exact primitive type distinction: bool is not i64.
            same=self._equal(args[0],args[1]);return same if name=='eq' else not same
        if name=='and':return boolean(args[0]) and boolean(args[1])
        if name=='or':return boolean(args[0]) or boolean(args[1])
        if name=='not':return not boolean(args[0])
        if name=='select':return args[1] if boolean(args[0]) else args[2]
        if name=='is_list':return type(args[0]) is list
        if name=='is_record':return type(args[0]) is dict
        if name=='len':
            need(type(args[0]) in (list,dict,str),'E_TYPE','len expects collection/text');return checked_i64(len(args[0]))
        if name=='get':
            a,k=args
            if type(a) is dict:
                need(type(k) is str and k in a,'E_BOUNDS','missing record field');return detached(a[k])
            need(type(a) is list and type(k) is int and 0<=k<len(a),'E_BOUNDS','invalid collection index');return detached(a[k])
        if name=='append':
            need(type(args[0]) is list,'E_TYPE','append expects list')
            old=value_size(args[0]);item=value_size(args[1])
            need(old[0]+item[0]<=MAX_VALUE_NODES and old[1]+item[1]<=MAX_VALUE_BYTES and item[2]<MAX_VALUE_DEPTH,
                 'E_RESOURCE','list growth would exceed logical value limit')
            return args[0]+[detached(args[1])]
        if name=='remove':
            a,k=args;need(type(a) is list and type(k) is int and 0<=k<len(a),'E_BOUNDS','invalid remove index');return a[:k]+a[k+1:]
        if name=='concat':
            a,b=args;need(type(a) is str and type(b) is str,'E_TYPE','concat expects text')
            need(8+_text_size(a)+_text_size(b)<=MAX_VALUE_BYTES,'E_RESOURCE','text expansion would exceed value limit')
            return a+b
        if name in ('alloc','read','write'):
            need(ctx.tx is None,'E_ATOMIC','heap access cannot be retried in shared transaction')
            if name=='alloc':
                ref,root=self.heap.allocate_rooted('cell',args[0]);ctx.temps.append(root);return ref
            ref=args[0];need(type(ref) is Ref and self.heap.kind(ref)=='cell','E_TYPE','expected data cell')
            if name=='read':return self.heap.get(ref)
            self._action(ctx);self.heap.write(ref,args[1]);return True
        if name=='cell_read':return self.cells.read(args[0]) if ctx.tx is None else ctx.tx.read(args[0])
        if name=='cell_write':
            self._action(ctx);need(ctx.tx is not None,'E_ATOMIC','shared write requires transaction');ctx.tx.write(args[0],args[1]);return True
        if name=='group_new':
            self._action(ctx);need(ctx.tx is None,'E_ATOMIC','group in transaction')
            limit,pending=args;need(type(limit) is int and limit>0 and type(pending) is int and pending>=0,'E_GROUP','invalid group capacity')
            gid=next(self._group_ids);self.groups[gid]=Group(gid,ctx.id,limit,pending);ctx.groups.add(gid);return gid
        if name=='group_close':
            self._action(ctx);g=self._group(args[0]);g.closed=True;self._maybe_join(g);return True
        if name=='group_cancel':
            self._action(ctx);g=self._group(args[0]);need(args[1] in g.task_set,'E_GROUP','foreign group task');return self.cancel(args[1])
        if name=='context_id':return ctx.id
        if name=='now':return self.now
        if name in self.hosts:
            descriptor=self.primitives.get(name)
            need(descriptor is not None,'E_OP','unregistered host primitive')
            declared=descriptor.get('params',['any']*descriptor['arity'])
            need(len(args)==descriptor['arity'] and all(self._matches(v,t,{},()) for v,t in zip(args,declared)),
                 'E_TYPE','host primitive argument type mismatch')
            if descriptor.get('effect','external')!='pure':
                self._action(ctx);need(ctx.tx is None,'E_ATOMIC','host operation in transaction')
            result=self.hosts[name](self,ctx,detached(args))
            need(self._matches(result,descriptor['returns'],{},()),'E_TYPE','host primitive returned wrong type')
            return result
        raise EngineError('E_OP',f'unknown primitive {name!r}')

    @staticmethod
    def _equal(a,b):
        if type(a) is not type(b):return False
        if type(a) is list:return len(a)==len(b) and all(Engine._equal(x,y) for x,y in zip(a,b))
        if type(a) is dict:return a.keys()==b.keys() and all(Engine._equal(a[k],b[k]) for k in a)
        return a==b

    def _group(self,gid):
        need(type(gid) is int and gid in self.groups,'E_GROUP','unknown task group');return self.groups[gid]

    def _spawn(self,ctx,request):
        g=self._group(request.group)
        # Seal external production, not already registered running producers.
        # A worker (or its synchronous descendant) can still register a task
        # after seal. Once every registered task reaches a terminal state no
        # such producer remains, so join cannot close early.
        ancestor=ctx; producer=False
        while ancestor is not None:
            if ancestor.group==g.id and ancestor.id in g.active:
                producer=True;break
            ancestor=self.contexts.get(ancestor.parent)
        need(not g.closed or producer,'E_GROUP_CLOSED','group no longer accepts external tasks')
        need(len(g.active)<g.limit or len(g.pending_ids)<g.max_pending,'E_BACKPRESSURE','group pending capacity exhausted')
        # Worker token independent, parent cancellation explicitly closes tree.
        owner=self.contexts.get(g.owner)
        need(owner is not None and owner.root==ctx.root and owner.lifecycle=='Active','E_GROUP','group not owned by this execution tree')
        child=self._new(request.target,request.args,parent=owner,group=g.id,start=False,token=CancellationToken(),lease=ctx.lease.child())
        g.tasks.append(child.id);g.task_set.add(child.id);self.metrics['spawns']+=1
        if len(g.active)<g.limit:
            g.active.add(child.id);g.peak=max(g.peak,len(g.active));self.metrics['peak_group_active']=max(self.metrics['peak_group_active'],len(g.active));self._admit(child)
        else:
            g.pending.append(child.id);g.pending_ids.add(child.id)
            self.metrics['peak_group_pending']=max(self.metrics['peak_group_pending'],len(g.pending_ids))
        return child.id

    def _group_terminal(self,ctx,row):
        g=self.groups.get(ctx.group)
        if g is None:return
        g.active.discard(ctx.id);g.pending_ids.discard(ctx.id);g.rows[ctx.id]=row
        while g.pending and len(g.active)<g.limit:
            task=g.pending.popleft();g.pending_ids.discard(task);child=self.contexts.get(task)
            if child is not None and child.status=='pending' and child.lifecycle!='Closed':
                g.active.add(task);g.peak=max(g.peak,len(g.active));self.metrics['peak_group_active']=max(self.metrics['peak_group_active'],len(g.active));self._admit(child)
        self._maybe_join(g)

    def _maybe_join(self,g):
        if not g.closed or len(g.rows)!=len(g.tasks):return
        rows=[detached(g.rows[cid]) for cid in g.tasks]
        for cid in sorted(g.waiters):
            ctx=self.contexts.get(cid)
            if ctx is not None and ctx.lifecycle!='Closed' and ctx.waiting==('join',g.id): self._resume(ctx,rows)
        g.waiters.clear()

    def post(self, context, event, value, delay=0, priority=5, *, allow_expired=False):
        need(type(context) is int and type(event) is str and event and type(delay) is int and delay>=0 and type(priority) is int,
             'E_EVENT','invalid event envelope')
        heappush(self.scheduled,(self.now+delay,priority,next(self._sequence),'event',context,event,detached(value),allow_expired))

    def cancel_at(self, context, delay, priority=0):
        need(type(delay) is int and delay>=0,'E_EVENT','invalid cancellation delay')
        heappush(self.scheduled,(self.now+delay,priority,next(self._sequence),'cancel',context,None,None,False))

    def expire(self,context,ttl=None):
        ctx=self.contexts.get(context)
        if ctx is None:return False
        ctx.lifecycle='Expired'
        if ttl is not None:
            need(type(ttl) is int and ttl>=0,'E_EVENT','invalid final wait TTL')
            heappush(self.scheduled,(self.now+ttl,10,next(self._sequence),'expire',context,None,None,False))
        return True

    def _resume(self,ctx,value=None,error=None):
        if ctx.id not in self.contexts or ctx.lifecycle=='Closed':return
        ctx.waiting=None;ctx.status='ready';ctx.driver.value=value;ctx.driver.error=error
        if error is None:self._retain(ctx,value)
        self.ready.append(ctx.id)

    def _event(self,event):
        at,_,_,kind,cid,name,value,allow=event
        self.now=max(self.now,at);ctx=self.contexts.get(cid)
        if kind in ('cancel','expire'):
            self.cancel(cid,reason='timed_out' if kind=='expire' else 'cancelled');return
        if kind=='timeout':
            if ctx and ctx.waiting==('event',name,value):self._resume(ctx,{'status':'timeout','value':None})
            return
        if ctx is None or (not self._effective_active(ctx) and not allow):
            self.late_events.append({'context':cid,'event':name,'value':self.export(value),'time':self.now});return
        if ctx.waiting and ctx.waiting[:2]==('event',name):
            self._resume(ctx,{'status':'event','value':value})
        else:ctx.inbox.append((name,value))

    def _wait(self,ctx,request):
        for at,(name,value) in enumerate(ctx.inbox):
            if name==request.event:
                del ctx.inbox[at];self._resume(ctx,{'status':'event','value':value});return
        ctx.generation+=1;ctx.waiting=('event',request.event,ctx.generation);ctx.status='waiting'
        if request.timeout is not None:
            heappush(self.scheduled,(self.now+request.timeout,10,next(self._sequence),'timeout',ctx.id,request.event,ctx.generation,False))

    def _tick(self,ctx):
        ctx.token.check();self.steps+=1
        need(self.steps<=self.budget,'E_BUDGET','engine instruction budget exhausted')

    def _sync_transaction(self,parent,body,tx,values):
        # The same expression/activation generators and Driver, run under one
        # non-suspending transaction. Attempt-local binding changes are not
        # installed in the caller until CellStore commits successfully.
        ctx=Context(parent.id,parent.parent,parent.root,parent.target,parent.lease.child(),parent.token,tx=tx,
                    definition=parent.definition,status='ready')
        for key,value in values.items():self._binding(ctx,key,value)
        ctx.driver=Driver(self._block(ctx,body));stack=[ctx]
        try:
            while stack:
                current=stack[-1]
                request=current.driver.advance()
                if current.driver.done:
                    if current is ctx:
                        result={key:self.heap.get(ref) for key,ref in ctx.locals.items()}
                        need(all(key in result and self._equal(result[key],values[key]) for key in parent.captured_ports if key in values),
                             'E_ATOMIC','captured binding mutation is not part of shared-cell transaction')
                        return result
                    reason,value=current.driver.value;stack.pop()
                    caller=stack[-1];caller.driver.value=self._call_value(current.definition,reason,value)
                    self._retain(caller,caller.driver.value);self._dispose(current);continue
                if isinstance(request,Tick):self._tick(current)
                elif isinstance(request,Call):
                    need(type(request.target) is str,'E_ATOMIC','closure invocation with mutable captures cannot be retried')
                    child=self._new(request.target,request.args,parent=current,start=False,register=False)
                    child.tx=tx;self._admit(child,enqueue=False);stack.append(child)
                else:raise EngineError('E_ATOMIC','transaction attempted suspension or external activation')
        finally:
            for current in reversed(stack):self._dispose(current)

    def _atomic(self,ctx,body):
        # Snapshot lexical parameters once, outside the retried shared-cell
        # transaction. Only CellStore keys participate in serializability.
        values={key:self.heap.get(ref) for key,ref in ctx.locals.items()}
        receipt=self.cells.transaction(lambda tx:self._sync_transaction(ctx,body,tx,values),token=ctx.token)
        self.metrics['commits']+=int(receipt.committed);self.metrics['transaction_attempts']+=receipt.attempts
        observed={'context':ctx.id,'version':ctx.version,'committed':receipt.committed,
                  'attempts':receipt.attempts,'reads':detached(receipt.reads),'writes':detached(receipt.writes)}
        ctx.commits.append(observed);self.commit_receipts.append(observed)
        # Local assignment after commit uses only prevalidated language values.
        for key in list(ctx.locals):
            if key not in receipt.value:self._unbind(ctx,key)
        for key,value in receipt.value.items():
            if key not in ctx.captured_ports and (key not in values or not self._equal(value,values[key])):self._binding(ctx,key,value)

    @staticmethod
    def _call_value(definition,reason,value):
        return value if definition.get('exits',['value'])==['value'] else {'reason':reason,'value':value}

    def _dispose(self,ctx):
        if ctx.driver and not ctx.driver.done:ctx.driver.close()
        self._clear_temps(ctx)
        for root in ctx.roots.values():root.close()
        ctx.roots.clear();ctx.locals.clear();ctx.inbox.clear();ctx.lease.close()

    def _finish(self,ctx,status,reason=None,value=None,error=None):
        # Cancellation/end owns its subtree; no background activation escapes
        # unless its value (e.g. a closure) is explicitly rooted in the result.
        if ctx.id not in self.contexts:return
        # Materialize a valid bounded result before closing the context. A
        # result-size trap must still execute the ordinary error cleanup once.
        saved_value=detached(value)
        ctx.lifecycle='Closed'
        for gid in list(ctx.groups):
            g=self.groups.get(gid)
            if g:g.closed=True
        for child in list(ctx.children):self.cancel(child)
        if ctx.status!='pending':self._active=max(0,self._active-1)
        row={'context':ctx.id,'version':ctx.version,'status':status,'reason':reason,'value':saved_value,
             'error':None if error is None else {'code':getattr(error,'code','E_RUNTIME'),'message':str(error)},'time':self.now,
             'exits':list(ctx.definition.get('exits',['value'])),'commits':detached(ctx.commits)}
        self.contexts.pop(ctx.id,None)
        if ctx.parent is None:self.outcomes[ctx.id]=row
        parent=self.contexts.get(ctx.parent)
        if reason is not None and tuple(references(value)):
            if ctx.parent is None:self.result_roots[ctx.id]=self.heap.add_root(value)
            elif parent is not None and parent.lifecycle!='Closed':self._retain(parent,value)
        if parent is not None:
            parent.children.discard(ctx.id)
            if ctx.group is None:parent.commits.extend(ctx.commits)
            if parent.waiting==('call',ctx.id):
                if status=='returned':self._resume(parent,self._call_value(ctx.definition,reason,value))
                else:self._resume(parent,error=error or EngineError('E_CANCELLED','child did not return'))
        if ctx.group is not None:self._group_terminal(ctx,row)
        self._dispose(ctx)
        for gid in ctx.groups:self.groups.pop(gid,None)

    def cancel(self,context,reason='cancelled'):
        ctx=self.contexts.get(context)
        if ctx is None:return False
        # Iterative subtree close also handles 10,000-deep recursive chains.
        todo=[context];ordered=[]
        while todo:
            cid=todo.pop();item=self.contexts.get(cid)
            if item is None:continue
            item.lifecycle='Closed';ordered.append(item);todo.extend(item.children)
            for gid in item.groups:
                if gid in self.groups:self.groups[gid].closed=True
            if item.parent is None or item.group is not None:item.token.cancel(reason)
        error=EngineError('E_CANCELLED',reason)
        for item in reversed(ordered):
            self._finish(item,'timed_out' if reason=='timed_out' else 'cancelled',error=error)
        return True

    def _run_one(self,ctx):
        try:
            ctx.token.check();request=ctx.driver.advance()
            if ctx.driver.done:
                reason,value=ctx.driver.value;self._finish(ctx,'returned',reason,value);return
            if isinstance(request,Tick):self._tick(ctx);self.ready.append(ctx.id)
            elif isinstance(request,Call):
                child=self._new(request.target,request.args,parent=ctx);ctx.waiting=('call',child.id);ctx.status='waiting'
            elif isinstance(request,Await):self._wait(ctx,request)
            elif isinstance(request,Spawn):self._resume(ctx,self._spawn(ctx,request))
            elif isinstance(request,Join):
                g=self._group(request.group);ctx.waiting=('join',g.id);ctx.status='waiting';g.waiters.add(ctx.id);self._maybe_join(g)
            elif isinstance(request,Atomic):self._atomic(ctx,request.body);self._resume(ctx)
            else:raise EngineError('E_RUNTIME','invalid continuation request')
        except Exception as error:
            # Unanticipated host/implementation faults are explicit error
            # outcomes, never successful business results or orphan tasks.
            code=getattr(error,'code','E_RUNTIME')
            if code=='E_BUDGET':
                self._finish(ctx,'error',error=error)
                for cid in list(self.contexts):self.cancel(cid)
                self.ready.clear();self.scheduled.clear()
            elif code in ('E_CANCELLED','E_TIMEOUT'):self._finish(ctx,'timed_out' if code=='E_TIMEOUT' else 'cancelled',error=error)
            else:self._finish(ctx,'error',error=error)

    def run(self,*,max_steps=None,until=None):
        need(max_steps is None or (type(max_steps) is int and max_steps>=0),'E_BUDGET','invalid run step limit')
        need(until is None or (type(until) is int and until>=self.now),'E_EVENT','invalid virtual deadline')
        stop=None if max_steps is None else self.steps+max_steps
        while self.ready or self.scheduled:
            if stop is not None and self.steps>=stop:break
            # Drain ready micro-activations after each virtual event before
            # accepting the next same-time event. Thus declared priority
            # decides a receipt/cancellation race rather than both messages
            # piling into an inbox before the winning continuation can run.
            if self.ready:
                cid=self.ready.popleft();ctx=self.contexts.get(cid)
                if ctx is not None and ctx.status=='ready':self._run_one(ctx)
                continue
            if self.scheduled:
                if until is not None and self.scheduled[0][0]>until:
                    self.now=until;break
                self._event(heappop(self.scheduled))
        if until is not None and self.now<until and not self.ready:self.now=until
        return {'steps':self.steps,'time':self.now,'active':len(self.contexts),'ready':len(self.ready),
                'scheduled':len(self.scheduled),'quiescent':not self.ready and not self.scheduled}

    def result(self,context):
        if context in self.outcomes:return detached(self.outcomes[context])
        for group in self.groups.values():
            if context in group.rows:return detached(group.rows[context])
        ctx=self.contexts.get(context);need(ctx is not None,'E_REF','unknown execution context')
        return {'context':context,'version':ctx.version,'status':ctx.status,'reason':None,'value':None,'error':None,'time':self.now}

    def call(self,target=None,args=None,*,token=None,version=None):
        cid=self.submit(target,args,token=token,version=version)
        while cid not in self.outcomes:
            before=(self.steps,len(self.ready),len(self.scheduled),len(self.contexts));self.run(max_steps=1)
            after=(self.steps,len(self.ready),len(self.scheduled),len(self.contexts))
            need(before!=after or cid in self.outcomes,'E_WAITING','no ready event can complete context')
        row=self.result(cid)
        if row['status']!='returned':raise EngineError((row['error'] or {}).get('code','E_RUNTIME'),(row['error'] or {}).get('message','context did not return'))
        return self._call_value({'exits':row['exits']},row['reason'],row['value'])

    def release_result(self,context):
        root=self.result_roots.pop(context,None)
        if root:root.close()
        return self.outcomes.pop(context,None) is not None

    def collect(self):
        # Safe-point roots include live frames, queued payloads, pending task
        # arguments, results and group rows. Returned host handles require the
        # retained receipt or an explicit heap.add_root token.
        roots=[]
        for ctx in self.contexts.values():
            roots.extend((ctx.locals,ctx.arguments,ctx.captures,list(ctx.inbox)))
        roots.extend(e[6] for e in self.scheduled)
        roots.extend(self.outcomes.values());roots.extend(g.rows for g in self.groups.values())
        roots.extend(self.cells.root_values())
        result=self.heap.collect(extra_roots=roots)
        result['versions']=self.store.collect()
        removed=set(result['versions'].get('removed',()))
        self.definition_cache={key:value for key,value in self.definition_cache.items() if key[0] not in removed}
        self.checked_versions={key for key in self.checked_versions if key[0] not in removed}
        return result

    @staticmethod
    def export(value):
        """Inspection transport only; exported handles are not importable authority."""
        if type(value) is Ref:return {'$ref':value.id,'heap':value.heap}
        if type(value) is dict:return {k:Engine.export(v) for k,v in value.items()}
        if type(value) in (list,tuple):return [Engine.export(v) for v in value]
        return value
