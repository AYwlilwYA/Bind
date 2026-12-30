"""Trusted isolated Python source-module loader (no ambient module aliases or pyc)."""
import sys,os,types,pathlib,hashlib
from anchored import checked,recheck,need
P=pathlib.Path;A=P(__file__).resolve().parent;D=A.parent
OLD=D/'bind-v140-aggregate-loop-c-roundtrip'
CLANG=D/'bind-c-structured-control-project-v136/clang_meta.py'
LIB=P('/usr/lib/x86_64-linux-gnu/libclang-19.so.19')
M=A/'multi_metadata.py'
PINS={
 'clang_meta':(CLANG,'48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'),
 'metadata':(OLD/'metadata.py','43c9c70956f44a37860e27c2ee62b19b315b981fc5abd5677d83d2ada6c8caed'),
 'lower':(OLD/'lower.py','19c86495999ad6bffceb006fd41759769efc4ec8968e6fdeb28ad4224a2ef6fc'),
 'actual_multi_metadata':(M,'10ca0ba08c336e2d57dad30ea20437f740b62a3693532b0fb1790aa55ece8fc2')}
loaded={}; captured={}
def launch():
 need(sys.flags.isolated==1 and sys.flags.no_site==1 and sys.flags.dont_write_bytecode==1 and sys.flags.optimize==0,'require env -i /usr/bin/python3.13 -I -S -B')
 need(sys.executable=='/usr/bin/python3.13' and set(os.environ)<={'PATH','LANG','LC_ALL','TMPDIR'},'exact clean trusted Python launch')
def load(name):
 need(name not in sys.modules and name in PINS,'no ambient module alias '+name)
 p,d=PINS[name];b,i=checked(p,131072,d);captured[name]=(b,i)
 m=types.ModuleType(name);m.__file__=str(p);m.__package__='';sys.modules[name]=m
 exec(compile(b,str(p),'exec',dont_inherit=True,optimize=0),m.__dict__)
 need(sys.modules.get(name)is m and m.__file__==str(p),'exact loaded module identity');loaded[name]=m
 return m
def bootstrap():
 launch()
 need(checked(P('/usr/bin/python3.13'),16*1024*1024,'889c603f0d17cb54060951bcf4c4f9b8c9ebd9e52b392c70209bbb9755d797d9')[0] is not None,'exact trusted Python executable') 
 need(not set(PINS)&set(sys.modules),'refuse preloaded dependency aliases')
 lib=checked(LIB,64*1024*1024,'a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d')
 c=load('clang_meta');o=load('metadata');l=load('lower');m=load('actual_multi_metadata')
 need(o.L is c and m.L is c and l.need is o.need and c.LIB==LIB,'exact transitive module identities')
 return l,m,lib
def verify(lib):
 for name,(p,d) in PINS.items():
  need(sys.modules.get(name)is loaded[name] and loaded[name].__file__==str(p),'exact module remains '+name)
  recheck(p,131072,captured[name])
 c=loaded['clang_meta'];need(loaded['metadata'].L is c and loaded['actual_multi_metadata'].L is c and loaded['lower'].need is loaded['metadata'].need and c.LIB==LIB,'exact transitive dependency remains')
 recheck(LIB,64*1024*1024,lib)
