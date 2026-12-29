"""Bounded native activation arena, same checked scalar CFG; no DAG restriction.
Only the machine frame layout is derived here, no source interpretation."""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-scalar-next/src'))
sys.path.insert(0,str(R/'bind-freestanding-i386-probe/src'))
from i386 import need,align
from abi64 import MAX_PORTS,stack_bytes
from legacy_recursive_admission import analyze as legacy
from mixed_recursive_admission import decode_checked_ir as mixed
MAX_FRAMES=65536
# The current finite scalar local/operand / ABI argument bounds imply
# <=1184 per activation. Account actual layout instead of relying on that.
MAX_ACTIVATION_BYTES=4096
PAGE=4096
def parse_plan(raw):
 need(isinstance(raw,bytes) and len(raw)<=4*1024*1024,'checked IR transport bound')
 def uniq(xs):
    d={}
    for k,v in xs:need(k not in d,'duplicate IR field');d[k]=v
    return d
 p=json.loads(raw,object_pairs_hook=uniq)
 need(isinstance(p,dict)and type(p.get('schema'))is int and p['schema'] in (1,4),'recursive direct admits schema1 or mixed scalar schema4 only; no schema2 bypass')
 if p['schema']==1:states,peaks=legacy(p)
 else:p,(states,peaks)=mixed(raw,'amd64')
 fs=p['functions'];need(all(len(f['ports'])<=MAX_PORTS for f in fs),'scalar port bound')
 plan=[]
 for f,st,peak in zip(fs,states,peaks):
    # Exact Frame.enter() subtract plus saved RBP and actual CALL return.
    local=align(8*(len(f['locals'])+peak+3),16)
    outgoing=max((stack_bytes(row['b']) for row in f['code'] if row['pc'] in st and row['op']=='call'),default=0)
    total=local+16+outgoing
    need(0<total<=MAX_ACTIVATION_BYTES,'native activation byte bound')
    plan.append({'definition':f['id'],'local_frame_bytes':local,'return_and_saved_rbp_bytes':16,
                 'maximum_live_outgoing_argument_bytes':outgoing,'activation_bytes':total})
 return p,states,peaks,plan
def arena(plan,entry_ports,frames):
 need(type(frames)is int and 1<=frames<=MAX_FRAMES,'VM frame limit must be 1..65536')
 peak=max(x['activation_bytes'] for x in plan)
 root=stack_bytes(entry_ports)
 # Every live activation is counted even if currently running a child;
 # failed next call can push one unadmitted return address, included here.
 usable=align(frames*peak+root+16,PAGE)
 return {'max_frames':frames,'maximum_activation_bytes':peak,'root_outgoing_bytes':root,
         'unadmitted_return_slack_bytes':16,'usable_stack_bytes':usable,'lower_guard_bytes':PAGE,'mapping_bytes':usable+PAGE}
