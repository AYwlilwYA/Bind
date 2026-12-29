"""Transport to existing real Bind semantic.connect. No duplicated type rules."""
from pathlib import Path
import hashlib,json,os,re,subprocess,tempfile
try:
    from .object_view import Error,need,canon
except ImportError:
    from object_view import Error,need,canon

class ConnectionGate:
    def __init__(self,lock,base=Path('.')):
        need(isinstance(lock,dict) and set(lock)=={'schema','graph','graph_sha256','runner','runner_sha256'} and lock['schema']=='bind-query-connection-lock-v1' and all(isinstance(lock[k],str) and lock[k] for k in ('graph','runner')) and all(isinstance(lock[k],str) and re.fullmatch(r'[0-9a-f]{64}',lock[k]) for k in ('graph_sha256','runner_sha256')),'E_GATE','invalid trusted connection lock')
        self.graph=(base/lock['graph']).resolve();self.runner=(base/lock['runner']).resolve()
        self.pins={k:lock[k] for k in ('graph_sha256','runner_sha256')};self.verify_pins()
    def verify_pins(self):
        def digest(p,limit):
            need(p.is_file() and p.stat().st_size<=limit,'E_GATE','invalid trusted connection component')
            return hashlib.sha256(p.read_bytes()).hexdigest()
        need(self.pins=={'graph_sha256':digest(self.graph,4*1024**2),'runner_sha256':digest(self.runner,16*1024**2)},'E_GATE','trusted connection component SHA changed')
        need(os.access(self.runner,os.X_OK),'E_GATE','connection runner not executable')
    def __call__(self,request):
        self.verify_pins()
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'request.json';p.write_bytes(canon(request))
            try:r=subprocess.run([str(self.runner),str(self.graph),str(p)],cwd=d,env=dict(os.environ,PATH='/nonexistent',BIND_ENTRY='semantic.connect'),capture_output=True,timeout=15)
            except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual semantic.connect timed out') from e
            need(r.returncode==0 and len(r.stdout)<=1024**2,'E_GATE','actual semantic.connect transport failed')
            try:x=json.loads(r.stdout)
            except ValueError as e:raise Error('E_GATE','invalid actual semantic.connect reply') from e
        self.verify_pins();result=x.get('result')
        need(isinstance(result,dict),'E_GATE','actual semantic.connect missing result')
        need(result.get('ok') is True,result.get('code','E_GATE'),str(result)[:400])
        need(result.get('authority')=='comparison_only_not_permission' and result.get('program_hash')==request['program_hash'] and all(result.get(k)==request[k] for k in ('actual_endpoint','formal_endpoint')) and result.get('status') in ('proven','rejected','unknown'),'E_GATE','semantic.connect receipt pin mismatch')
        return {'semantic_connection':result,'engine':{**self.pins,'dispatches':x.get('steps'),'mode':'actual_bind_semantic_connect_seed_runner'}}
