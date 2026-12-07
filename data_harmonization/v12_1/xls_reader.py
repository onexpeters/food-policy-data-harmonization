"""Restricted independent reader for the archived input format; not a general-purpose parser."""
import struct,collections
from pathlib import Path
class CFB:
 def __init__(self,p):
  self.b=p.read_bytes();assert self.b[:8]==bytes.fromhex('d0cf11e0a1b11ae1');self.ss=1<<struct.unpack_from('<H',self.b,30)[0];self.ms=1<<struct.unpack_from('<H',self.b,32)[0]
  num,first,_,mini,firstmini,nmini,firstdif,ndif=struct.unpack_from('<8I',self.b,44);fatids=list(struct.unpack_from('<109I',self.b,76));fatids=[x for x in fatids if x<0xfffffffa];d=firstdif
  for _ in range(ndif):
   ar=struct.unpack('<'+'I'*(self.ss//4),self.sec(d));fatids+=list(x for x in ar[:-1] if x<0xfffffffa);d=ar[-1]
  assert len(fatids)==num
  self.fat=[]
  for id in fatids:self.fat.extend(struct.unpack('<'+'I'*(self.ss//4),self.sec(id)))
  directory=self.chain(first,self.fat,self.sec);self.entries={};self.root=None
  for i in range(0,len(directory),128):
   e=directory[i:i+128];l=struct.unpack_from('<H',e,64)[0];typ=e[66]
   if not l:continue
   name=e[:l-2].decode('utf-16-le');start=struct.unpack_from('<I',e,116)[0];size=struct.unpack_from('<Q',e,120)[0];self.entries[name]=(start,size)
   if typ==5:self.root=(start,size)
  self.mini_cutoff=mini;self.minifat=[]
  if nmini:
   self.minifat=list(struct.unpack('<'+'I'*(nmini*self.ss//4),self.chain(firstmini,self.fat,self.sec)[:nmini*self.ss]));self.minidata=self.chain(self.root[0],self.fat,self.sec)[:self.root[1]]
 def sec(self,id):return self.b[(id+1)*self.ss:(id+2)*self.ss]
 def chain(self,start,fat,read):
  out=[];seen=set();i=start
  while i<0xfffffffa:
   assert i not in seen and i<len(fat);seen.add(i);out.append(read(i));i=fat[i]
  return b''.join(out)
 def stream(self,name):
  start,size=self.entries[name]
  if size<self.mini_cutoff:return self.chain(start,self.minifat,lambda i:self.minidata[i*self.ms:(i+1)*self.ms])[:size]
  return self.chain(start,self.fat,self.sec)[:size]
def records(b,start=0):
 i=start
 while i+4<=len(b):
  t,n=struct.unpack_from('<HH',b,i);yield i,t,b[i+4:i+4+n];i+=4+n
  if t==0xa:break
class SST:
 def __init__(self,blocks):self.blocks=blocks;self.k=0;self.i=8
 def advance(self):self.k+=1;self.i=0;assert self.k<len(self.blocks)
 def read(self,n):
  out=b''
  while len(out)<n:
   if self.i==len(self.blocks[self.k]):self.advance()
   b=self.blocks[self.k];j=min(n-len(out),len(b)-self.i);out+=b[self.i:self.i+j];self.i+=j
  return out
 def string(self):
  n,flag=struct.unpack('<HB',self.read(3));rich=struct.unpack('<H',self.read(2))[0] if flag&8 else 0;ext=struct.unpack('<I',self.read(4))[0] if flag&4 else 0;wide=flag&1;out=''
  while n:
   if self.i==len(self.blocks[self.k]):self.advance();wide=self.read(1)[0]&1
   b=self.blocks[self.k];k=min(n,(len(b)-self.i)//(1+wide));assert k>0;out+=self.read(k*(1+wide)).decode('utf-16-le' if wide else 'latin1');n-=k
  self.read(rich*4+ext);return out

def rk(v):
 if v&2:x=struct.unpack('<i',struct.pack('<I',v))[0]>>2
 else:x=struct.unpack('<d',struct.pack('<II',0,v&0xfffffffc))[0]
 return x/100 if v&1 else x

def read_xls(p):
 c=CFB(p);b=c.stream('Workbook' if 'Workbook' in c.entries else 'Book');rs=list(records(b));sst=[];out={};xf=[];formats={}
 for i,(_,t,x) in enumerate(rs):
  if t==0xe0:xf.append(struct.unpack_from('<H',x,2)[0])
  if t==0xfc:
   blocks=[x];j=i+1
   while j<len(rs) and rs[j][1]==0x3c:blocks.append(rs[j][2]);j+=1
   n=struct.unpack_from('<I',x,4)[0];reader=SST(blocks);sst=[reader.string() for _ in range(n)]
 for _,t,x in rs:
  if t!=0x85:continue
  pos,state,typ,n,flag=struct.unpack_from('<IBBBB',x);name=x[8:].decode('utf-16-le' if flag else 'latin1');data={}
  for _,t,x in records(b,pos):
   if t in [0xfd,0x203,0x27e,0x6,0x205]:
    row,col,style=struct.unpack_from('<HHH',x)
    if t==0xfd:v=sst[struct.unpack_from('<I',x,6)[0]]
    elif t==0x203:v=struct.unpack_from('<d',x,6)[0]
    elif t==0x27e:v=rk(struct.unpack_from('<I',x,6)[0])
    elif t==0x205:v=None if x[7] else bool(x[6])
    else:
     # Formula cached results are read, not re-evaluated.
     v=struct.unpack_from('<d',x,6)[0] if x[12:14]!=b'\xff\xff' else None
    data[row,col]=(v,xf[style])
   elif t==0xbd:
    row,col=struct.unpack_from('<HH',x);n=(len(x)-6)//6
    for j in range(n):
     style,v=struct.unpack_from('<HI',x,4+6*j);data[row,col+j]=(rk(v),xf[style])
  out[name]=data
 return out
