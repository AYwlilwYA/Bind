"""Strict read-only current local observation of a complete committed WAL.
Never writes, recovers, checkpoints, copies or reconstructs an authority.
"""
import os,stat,struct
from pathlib import Path
from flat_profile import need
CAP=64*1024*1024
def complete_frames(main,wal):
 need(main[:16]==b'SQLite format 3\0'and len(wal)>=32 and len(main)+len(wal)<=CAP,'E_STALE','bounded normal SQLite WAL family required')
 magic,version,ps,seq,salt1,salt2,c0,c1=struct.unpack('>8I',wal[:32])
 need(magic in (0x377f0682,0x377f0683)and version==3007000 and ps==4096 and ps==int.from_bytes(main[16:18],'big'),'E_SCOPE','exact supported normal SQLite 4096-page WAL format')
 order='<'if magic==0x377f0682 else'>';mask=(1<<32)-1
 def checksum(b,state=(0,0)):
  a,c=state
  for x,y in struct.iter_unpack(order+'II',b):a=(a+x+c)&mask;c=(c+y+a)&mask
  return a,c
 need(checksum(wal[:24])==(c0,c1),'E_STALE','WAL header checksum differs')
 step=24+ps;need((len(wal)-32)%step==0,'E_STALE','incomplete WAL frame')
 state=(c0,c1);nframe=0;last=0;pages=0
 for i in range(32,len(wal),step):
  fr=wal[i:i+24];data=wal[i+24:i+step];pg,n,s1,s2,f0,f1=struct.unpack('>6I',fr)
  need((s1,s2)==(salt1,salt2)and 0<pg<=CAP//ps,'E_STALE','WAL frame salt/page differs')
  state=checksum(fr[:8]+data,state);need(state==(f0,f1),'E_STALE','WAL frame checksum differs');nframe+=1
  if n:
   need(n<=CAP//ps,'E_RESOURCE','bounded committed WAL pages');last=nframe;pages=n
 need(nframe>0 and last==nframe,'E_STALE','WAL tail lacks complete terminal commit')
 return {'frames':nframe,'terminal_commit_frame':last,'database_pages':pages,'page_size':ps}
def admit(db,base,protected,ref,capture,digest):
 db=Path(db);wal=Path(str(db)+'-wal');shm=Path(str(db)+'-shm')
 need(not os.path.lexists(str(db)+'-journal'),'E_STALE','SQLite journal present; no recovery')
 mainstamp=ref.stamp(db,CAP);need(mainstamp[0]==digest(base[0])and mainstamp[1][:2]==base[1][:2],'E_STALE','exact main database capture differs')
 lim=CAP-len(base[0]);need(lim>0,'E_RESOURCE','bounded WAL aggregate')
 ws=ref.stamp(wal,lim);w=capture(wal,lim)
 need(ws==ref.stamp(wal,lim)and ws[0]==digest(w[0])and ws[1][:2]==w[1][:2]and ws[1][:2]not in protected,'E_STALE','exact independent WAL bytes and identity')
 protected=set(protected)|{ws[1][:2]}
 def shm_state():
  need(os.path.lexists(shm),'E_STALE','supported normal WAL SHM missing')
  s=shm.stat(follow_symlinks=False);z=(s.st_dev,s.st_ino,s.st_mode,s.st_size)
  need(shm.resolve()==shm and stat.S_ISREG(s.st_mode)and s.st_nlink==1 and z[:2]not in protected and 0<s.st_size<=64*1024 and s.st_blocks*512<=64*1024 and len(base[0])+len(w[0])+s.st_size<=CAP,'E_STALE','normal independent bounded SHM required')
  return z
 sh=shm_state();frames=complete_frames(base[0],w[0])
 def watch():
  need(not os.path.lexists(str(db)+'-journal')and ref.stamp(db,CAP)==mainstamp and ref.stamp(wal,lim)==ws and shm_state()==sh,'E_STALE','exact committed main/WAL or normal SHM identity changed')
 watch();return watch,{**frames,'main_sha256':mainstamp[0],'wal_sha256':ws[0]}
