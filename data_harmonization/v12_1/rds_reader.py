"""Restricted independent reader for the archived input format; not a general-purpose parser."""
import struct,gzip,numpy as np
from pathlib import Path
class Xdr:
 def __init__(self,p):
  self.b=gzip.decompress(p.read_bytes());self.i=2;self.refs=[];assert self.b[:2]==b'X\n';version=self.int();self.int();self.int();assert version==3;self.take(self.int())
 def take(self,n):
  x=self.b[self.i:self.i+n];assert len(x)==n;self.i+=n;return x
 def int(self):return struct.unpack('>i',self.take(4))[0]
 def read(self):
  flag=self.int();typ=flag&255;att=bool(flag&512);tag=bool(flag&1024)
  if typ==254:return None
  if typ==255:
   r=flag>>8 or self.int();return self.refs[r-1]
  if typ==1:
   val=self.read();self.refs.append(val);return val
  if typ==2:
   a=self.read() if att else None;t=self.read() if tag else None;car=self.read();cdr=self.read();return (t,car,cdr)
  if typ==9:
   n=self.int();return None if n==-1 else self.take(n).decode('utf8')
  if typ in (10,13,14,16,19,24):
   n=self.int();assert n>=0
   if typ in (10,13):v=np.frombuffer(self.take(4*n),dtype='>i4').astype('int64')
   elif typ==14:v=np.frombuffer(self.take(8*n),dtype='>f8').astype('float64')
   elif typ==24:v=self.take(n)
   else:v=[self.read() for _ in range(n)]
   a=self.read() if att else None;attrs={}
   while a is not None:
    t,car,a=a;attrs[t]=car
   return (typ,v,attrs)
  raise ValueError((typ,flag,self.i))
