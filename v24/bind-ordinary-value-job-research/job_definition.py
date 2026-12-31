"""Inert readable ordinary value-job definition. No authority, IO, or execution."""
import ast
import io
import keyword
import re
import tokenize

SCHEMA = 'bind-ordinary-value-job-definition-v1'
MAX_TEXT = 65536
MAX_FILES = 8
MAX_PORTS = 255
FIXED_BOUNDS = {
    'input_bytes_per_file': 16384,
    'input_bytes_total': 131072,
    'output_bytes': 262144,
}
NAME = re.compile(r'[A-Za-z_][A-Za-z_0-9]{0,63}')

class Refusal(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

def need(ok, code, message):
    if not ok:
        raise Refusal(code, message)

def port_name(v):
    need(type(v) is str and NAME.fullmatch(v) is not None and not v.startswith('__') and not keyword.iskeyword(v), 'E_TEXT', 'explicit ASCII checked ABI port name required')
    return v

def relative(v):
    # Relative to exact captured job-definition parent, not current CWD.
    # Literal Unicode filenames retained byte-for-byte; no normalization or expansion.
    need(type(v) is str and 0 < len(v) <= 1024 and '\\' not in v and ':' not in v and v == v.strip(), 'E_INPUT', 'explicit bounded relative path required')
    try:
        raw = v.encode('utf-8')
    except UnicodeError as exc:
        raise Refusal('E_INPUT', 'relative path must be valid UTF-8') from exc
    parts = v.split('/')
    need(len(raw) <= 1024 and 1 <= len(parts) <= 16 and all(p and p not in ('.','..') and not p.startswith('.') and p.isprintable() and len(p.encode('utf-8')) <= 255 for p in parts), 'E_SCOPE', 'clean relative path components only, no escaping or hidden stage')
    return v

def overlap(a,b):
    x=a.split('/');y=b.split('/')
    return x[:min(len(x),len(y))] == y[:min(len(x),len(y))]

def parse_definition(raw, *, bootstrap, text):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_TEXT,'E_RESOURCE','bounded nonempty ordinary job definition')
    # Bootstrap.parse is original AST-only parser, including 20k-node bound.
    need(bootstrap.text is text,'E_ENGINE','exact original literal parser identity required')
    tree=bootstrap.parse(raw)
    try:
        src=raw.decode('utf-8')
        for z in tokenize.generate_tokens(io.StringIO(src).readline):
            if z.type==tokenize.NAME:
                need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',z.string) is not None,'E_TEXT','exact ASCII declaration and keyword spelling only')
            need(z.type != tokenize.ERRORTOKEN,'E_TEXT','unknown lexical token')
    except (UnicodeError,tokenize.TokenError,IndentationError) as exc:
        raise Refusal('E_TEXT','invalid job definition text') from exc
    need(1 <= len(tree.body) <= MAX_PORTS+5,'E_RESOURCE','bounded declaration count')
    declared={};inputs=[];app_ports=set();check_ports=set();file_dirs=[];file_count=0
    def singleton(k,v):
        need(k not in declared,'E_TEXT','duplicate declaration '+k)
        declared[k]=v
    def exact_fields(kw, required, optional=()):
        need(set(required)<=set(kw)<=set(required)|set(optional),'E_TEXT','exact declaration fields required')
    def atom(n):
        need(isinstance(n,ast.Constant) and type(n.value) in (str,int),'E_TEXT','job fields require explicit string or integer literals only')
        return text.literal(n)
    for node in tree.body:
        need(isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name),'E_TEXT','inert ordinary job declarations only')
        call=node.value;name=call.func.id
        need(name in ('application','validator','file_input','value_input','result','requirement','bounds') and ast.get_source_segment(src,call.func)==name,'E_TEXT','unknown or nonexact declaration')
        # All values are original JSON-like literal data, no nested calls/imports or expression eval.
        pos=[atom(x) for x in call.args];kw={}
        for q in call.keywords:
            spelling=ast.get_source_segment(src,q)
            m=re.match(r'([A-Za-z_][A-Za-z_0-9_]*)[ \t]*=',spelling or '')
            need(type(q.arg) is str and m is not None and m.group(1)==q.arg and q.arg not in kw,'E_TEXT','unique explicit keyword only; no unpacking/lookalike')
            kw[q.arg]=atom(q.value)
        if name in ('application','validator'):
            need(len(pos)==2 and not kw,'E_TEXT',name+' requires workspace and Pin paths only')
            singleton(name,{'workspace':relative(pos[0]),'pin':relative(pos[1])})
        elif name in ('file_input','value_input'):
            need(len(pos)==1,'E_TEXT','one exact app port name')
            need(len(inputs)<MAX_PORTS,'E_RESOURCE','bounded input port count')
            exact_fields(kw,('check_port','directory') if name=='file_input' else ('check_port',))
            app=port_name(pos[0]);check=port_name(kw['check_port'])
            need(app not in app_ports and check not in check_ports,'E_TEXT','each app and validator input mapped exactly once')
            app_ports.add(app);check_ports.add(check)
            item={'app_port':app,'check_port':check,'mode':'file_bytes' if name=='file_input' else 'literal_value'}
            if name=='file_input':
                file_count+=1;need(file_count<=MAX_FILES,'E_RESOURCE','at most eight explicit file inputs')
                d=relative(kw['directory']);file_dirs.append(d);item['directory']=d
            inputs.append(item)
        elif name=='result':
            need(not pos,'E_TEXT','result uses named fields only')
            exact_fields(kw,('check_port','emit'),('directory',))
            mode=kw['emit'];need(type(mode) is str and mode in ('value','new-json-on-ok'),'E_SCOPE','exact currently designed emission modes')
            z={'check_port':port_name(kw['check_port']),'emit':mode}
            need(('directory' in kw)==(mode=='new-json-on-ok'),'E_TEXT','directory required only for explicit file emission')
            if 'directory' in kw:z['directory']=relative(kw['directory'])
            singleton(name,z)
        elif name=='requirement':
            need(len(pos)==1 and not kw,'E_TEXT','one independently authored requirement file path')
            singleton(name,relative(pos[0]))
        elif name=='bounds':
            need(not pos and bool(kw),'E_TEXT','explicit bounded byte-limit keyword override only')
            exact_fields(kw,(),tuple(FIXED_BOUNDS))
            for k,v in kw.items():
                need(type(v) is int and 0<v<=FIXED_BOUNDS[k],'E_RESOURCE','only lowering existing bounded byte ceilings')
            singleton(name,{**FIXED_BOUNDS,**kw})
    need({'application','validator','result','requirement'}<=set(declared),'E_TEXT','application, separate validator, result and requirement declarations required')
    result=declared['result'];need(result['check_port'] not in check_ports,'E_TEXT','validator result port cannot also receive input')
    files=[declared['application']['workspace'],declared['application']['pin'],declared['validator']['workspace'],declared['validator']['pin'],declared['requirement']]
    need(len(set(files))==len(files),'E_SCOPE','distinct declared app/validator/requirement files required')
    dirs=list(file_dirs)
    if result['emit']=='new-json-on-ok':
        d=result['directory']
        need(not any(overlap(d,z) for z in file_dirs),'E_SCOPE','separate reviewed report directory, no overlapping input directory')
        dirs.append(d)
    need(not any(overlap(f,d) for f in files for d in dirs),'E_SCOPE','separate declared authority/spec and IO path namespaces')
    bounds=declared.get('bounds',dict(FIXED_BOUNDS))
    need(bounds['input_bytes_per_file']<=bounds['input_bytes_total'],'E_RESOURCE','aggregate file bound cannot be lower than per-file bound')
    return {'schema':SCHEMA,'application':declared['application'],'validator':declared['validator'],'inputs':inputs,'result':result,'requirement':declared['requirement'],'bounds':{**bounds,'runtime_steps':15000000,'timeout_seconds':120}}
