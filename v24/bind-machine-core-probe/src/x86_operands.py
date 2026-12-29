"""Reusable low-level x86 operand/instruction encoding, direct bytes.

No parser/assembler, no Linux business logic, no ELF writer. This layer knows
physical x86 operand encodings, not source-level memory authority or types.
The target legalizer must prove checked arithmetic/shift/bounds/effects and
supply explicit relocations and ABI placements.
"""
from dataclasses import dataclass
import re,struct
class EncodeError(ValueError):pass
def need(ok,message):
 if not ok:raise EncodeError('E_X86_ENCODING: '+message)
def isint(n):return type(n)is int
def rawint(v,bits):
 need(isint(v)and bits in (8,16,32,64)and -(1<<(bits-1))<=v<(1<<bits),'immediate out of specified width')
 return int(v&((1<<bits)-1)).to_bytes(bits//8,'little')
@dataclass(frozen=True)
class Reg:
 code:int
 bits:int
@dataclass(frozen=True)
class Imm:
 value:int
 bits:int
@dataclass(frozen=True)
class Mem:
 bits:int
 base:Reg|None=None
 index:Reg|None=None
 scale:int=1
 disp:int=0
 symbol:str|None=None
@dataclass(frozen=True)
class Fixup:
 offset:int
 kind:str
 symbol:str
 width_bits:int
 addend:int
@dataclass(frozen=True)
class Encoding:
 data:bytes
 fixups:tuple[Fixup,...]=()
 def __add__(self,other):
  n=len(self.data);return Encoding(self.data+other.data,self.fixups+tuple(Fixup(x.offset+n,x.kind,x.symbol,x.width_bits,x.addend)for x in other.fixups))
def B(*xs):return Encoding(bytes(xs))
def raw(x):return Encoding(x)
def R(code,bits=32):return Reg(code,bits)
def I(value,bits=32):return Imm(value,bits)

class X86:
 """Single operand encoding structure projected to legacy32 or long64.
 General-purpose regs only; no AH/CH/DH/BH, segment, SIMD or lock prefixes.
 In long64 low-byte registers SPL/BPL/SIL/DIL require REX; i386 rejects
 those non-existing low-byte encodings rather than silently writing AH.
 """
 _binary={'add':(0x00,0),'or':(0x08,1),'adc':(0x10,2),'sbb':(0x18,3),
          'and':(0x20,4),'sub':(0x28,5),'xor':(0x30,6),'cmp':(0x38,7)}
 _shift={'shl':4,'shr':5,'sar':7}
 def __init__(self,mode):
  need(mode in (32,64),'only i386 and x86-64 long mode');self.mode=mode
 def reg(self,r,bits=None):
  need(isinstance(r,Reg)and isint(r.code)and r.bits in (8,16,32,64),'invalid physical register')
  need(0<=r.code<(8 if self.mode==32 else 16)and (r.bits!=64 or self.mode==64),'register unavailable on target')
  need(bits is None or r.bits==bits,'physical register width mismatch')
  if self.mode==32 and r.bits==8:need(r.code<4,'i386 low-byte register unavailable (high byte not implicit)')
  return r
 def mem(self,m):
  need(isinstance(m,Mem)and m.bits in (8,16,32,64)and (m.bits!=64 or self.mode==64),'invalid memory operand width')
  if m.base is not None:self.reg(m.base,self.mode)
  if m.index is not None:
   self.reg(m.index,self.mode);need(m.index.code!=4,'ESP/RSP cannot be SIB index')
  need(m.scale in (1,2,4,8) and (m.index is not None or m.scale==1),'invalid SIB scale')
  need(isint(m.disp)and -(1<<31)<=m.disp<(1<<31),'displacement out of signed 32-bit range')
  if m.symbol is None:
   need(m.base is not None,'raw absolute address unsupported; use typed address register or symbolic relocation')
  else:
   need(isinstance(m.symbol,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.$:]*',m.symbol) is not None,'invalid stable linker symbol')
   need(m.base is None,'mixed symbolic displacement + base not implemented')
   # New target profile must define RIP-relative addend/trailing immediate
   # handling explicitly; do not confuse raw abs32 with RIP-relative long mode.
   need(self.mode==32,'symbolic memory currently only i386 absolute relocation')
  return m
 def operand(self,x):
  if isinstance(x,Reg):return self.reg(x)
  if isinstance(x,Mem):return self.mem(x)
  raise EncodeError('register or memory operand required')
 def _rex(self,bits,reg=None,rm=None,opreg=None):
  if self.mode==32:return b''
  w=int(bits==64);r=int(reg is not None and reg.code>=8);x=0;b=0;force=False
  if reg is not None and reg.bits==8 and reg.code>=4:force=True
  if isinstance(rm,Reg):
   b=int(rm.code>=8)
   if rm.bits==8 and rm.code>=4:force=True
  elif isinstance(rm,Mem):
   b=int(rm.base is not None and rm.base.code>=8)
   x=int(rm.index is not None and rm.index.code>=8)
  if opreg is not None:
   b=int(opreg.code>=8)
   if opreg.bits==8 and opreg.code>=4:force=True
  return bytes([0x40|(w<<3)|(r<<2)|(x<<1)|b])if (w or r or x or b or force)else b''
 def _prefix(self,bits,reg=None,rm=None,opreg=None):
  return (b'\x66'if bits==16 else b'')+self._rex(bits,reg,rm,opreg)
 def _modrm(self,field,x):
  need(isint(field)and 0<=field<8,'invalid opcode/register field')
  self.operand(x)
  if isinstance(x,Reg):return B(0xc0|(field<<3)|(x.code&7))
  base=x.base.code&7 if x.base else None;index=x.index.code&7 if x.index else 4;scale={1:0,2:1,4:2,8:3}[x.scale]
  if base is None:
   # i386 disp32 symbolic relocation; no graph-chosen numeric absolute address.
   rm=4 if x.index is not None else 5
   a=B((field<<3)|rm)
   if rm==4:a=a+B((scale<<6)|(index<<3)|5)
   pos=len(a.data)
   return Encoding(a.data+rawint(x.disp,32),(Fixup(pos,'abs32-data',x.symbol,32,x.disp),))
  if x.disp==0 and base!=5:mod=0;disp=b''
  elif -128<=x.disp<=127:mod=1;disp=rawint(x.disp,8)
  else:mod=2;disp=rawint(x.disp,32)
  rm=4 if base==4 or x.index is not None else base
  a=B((mod<<6)|(field<<3)|rm)
  if rm==4:a=a+B((scale<<6)|(index<<3)|base)
  return a+raw(disp)
 def _reg_rm(self,opcode,bits,r,x):
  self.reg(r);self.operand(x)
  return raw(self._prefix(bits,reg=r,rm=x)+bytes(opcode))+self._modrm(r.code&7,x)
 def _group(self,opcode,bits,digit,x):
  self.operand(x)
  return raw(self._prefix(bits,rm=x)+bytes(opcode))+self._modrm(digit,x)
 def _imm(self,bits,i,signext32=False):
  need(isinstance(i,Imm)and i.bits==bits,'immediate type width mismatch')
  if signext32 and bits==64:
   full=int.from_bytes(rawint(i.value,64),'little')
   low=full&0xffffffff;sign=low if low<0x80000000 else low-(1<<32)
   need(full==(sign&0xffffffffffffffff),'64-bit sign-extended imm32 would change value; materialize register')
   return raw(rawint(sign,32))
  return raw(rawint(i.value,bits))
 def mov(self,dst,src):
  self.operand(dst);bits=dst.bits
  if isinstance(src,Imm):
   if isinstance(dst,Reg):
    return raw(self._prefix(bits,opreg=dst)+bytes([(0xb0 if bits==8 else 0xb8)+(dst.code&7)]))+self._imm(bits,src)
   return self._group([0xc6 if bits==8 else 0xc7],bits,0,dst)+self._imm(bits,src,True)
  self.operand(src);need(bits==src.bits,'move width mismatch')
  if isinstance(dst,Reg):return self._reg_rm([0x8a if bits==8 else 0x8b],bits,dst,src)
  need(isinstance(src,Reg),'memory-to-memory move requires explicit register temp')
  return self._reg_rm([0x88 if bits==8 else 0x89],bits,src,dst)
 def extend(self,dst,src,signed):
  self.reg(dst);self.operand(src);need(type(signed)is bool and dst.bits in (32,64)and src.bits<dst.bits,'invalid widening move')
  if src.bits==32:
   need(self.mode==64 and dst.bits==64,'no single-register i386 64-bit result')
   if signed:return self._reg_rm([0x63],64,dst,src)
   # A 32-bit destination write in long mode zeroes the high 32 bits.
   return self.mov(Reg(dst.code,32),src)
  need(src.bits in (8,16),'unsupported extension source width')
  return self._reg_rm([0x0f,(0xbe if signed else 0xb6)+(1 if src.bits==16 else 0)],dst.bits,dst,src)
 def lea(self,dst,src):
  self.reg(dst,self.mode);self.mem(src);need(src.bits==self.mode,'LEA address width mismatch')
  return self._reg_rm([0x8d],dst.bits,dst,src)
 def binary(self,op,dst,src):
  need(op in self._binary,'unsupported binary instruction')
  self.operand(dst);bits=dst.bits;base,digit=self._binary[op]
  if isinstance(src,Imm):
   return self._group([0x80 if bits==8 else 0x81],bits,digit,dst)+self._imm(bits,src,True)
  self.operand(src);need(bits==src.bits,'binary operand width mismatch')
  if isinstance(dst,Reg):return self._reg_rm([base+(2 if bits==8 else 3)],bits,dst,src)
  need(isinstance(src,Reg),'memory-to-memory binary needs explicit temp')
  return self._reg_rm([base+(0 if bits==8 else 1)],bits,src,dst)
 def unary(self,op,x):
  need(op in ('not','neg'),'unsupported unary instruction')
  self.operand(x)
  return self._group([0xf6 if x.bits==8 else 0xf7],x.bits,2 if op=='not'else 3,x)
 def shift(self,op,dst,count,*,dynamic_count_checked=False):
  need(op in self._shift,'unsupported shift')
  self.operand(dst);digit=self._shift[op]
  if isinstance(count,Imm):
   need(count.bits==8 and isint(count.value)and 0<=count.value<dst.bits,'out of range checked shift immediate')
   return self._group([0xc0 if dst.bits==8 else 0xc1],dst.bits,digit,dst)+raw(rawint(count.value,8))
  self.reg(count,8);need(count.code==1,'variable shift count must be CL after legalization')
  need(dynamic_count_checked is True,'x86 masks register counts: explicit source range guard/proof required')
  return self._group([0xd2 if dst.bits==8 else 0xd3],dst.bits,digit,dst)
 def imul_low(self,dst,src):
  # Low product is modular for either interpretation; OF/CF describe
  # signed full-product overflow, not unsigned overflow.
  self.reg(dst);self.operand(src)
  need(dst.bits in (16,32,64)and dst.bits==src.bits,'invalid two-operand IMUL width')
  return self._reg_rm([0x0f,0xaf],dst.bits,dst,src)
 def accumulator_mul(self,src,*,signed):
  self.operand(src);need(type(signed)is bool,'MUL signedness explicit')
  return self._group([0xf6 if src.bits==8 else 0xf7],src.bits,5 if signed else 4,src)
 def accumulator_div(self,src,*,signed,prechecked=False):
  # DIV/IDIV hardware faults on zero or unrepresentable quotient; target
  # legalization must explicitly handle them before emitting the opcode.
  self.operand(src);need(type(signed)is bool and prechecked is True,'division requires explicit prior fault guard')
  return self._group([0xf6 if src.bits==8 else 0xf7],src.bits,7 if signed else 6,src)
 def accumulator_sign_extend(self,bits):
  need(bits in (16,32,64)and (bits!=64 or self.mode==64),'unsupported CWD/CDQ/CQO width')
  return raw(self._prefix(bits)+b'\x99')
 def setcc(self,condition,dst):
  conditions={'overflow':0,'carry':2,'eq':4,'ne':5,'ult':2,'ule':6,'ugt':7,'uge':3,
              'slt':12,'sle':14,'sgt':15,'sge':13,'sign':8}
  self.operand(dst);need(dst.bits==8 and condition in conditions,'SETcc requires explicit condition and byte output')
  return self._group([0x0f,0x90+conditions[condition]],8,0,dst)
 def ret(self):return B(0xc3)
