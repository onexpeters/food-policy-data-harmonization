"""Restricted independent reader for the archived input format; not a general-purpose parser."""
from pathlib import Path
import struct, numpy as np,pandas as pd

def read_sav(p):
 b=p.read_bytes(); assert b[:4]==b'$FL2'; layout,width,compression,weight,n,bias=struct.unpack_from('<5id',b,64); assert layout==2 and compression==1;pos=176;vs=[];ext={}
 def ints(n):
  nonlocal pos
  v=struct.unpack_from('<'+'i'*n,b,pos);pos+=4*n;return v
 while True:
  code,=ints(1)
  if code==2:
   typ,label,missing,pf,wf=ints(5);name=b[pos:pos+8].decode('latin1').strip();pos+=8
   if label:
    l,=ints(1);pos+=(l+3)//4*4
   miss=struct.unpack_from('<'+'d'*abs(missing),b,pos);pos+=abs(missing)*8
   vs.append((typ,name,pf,missing,miss))
  elif code==3:
   k,=ints(1)
   for _ in range(k):
    pos+=8;l=b[pos];pos+=(1+l+7)//8*8
  elif code==4:
   k,=ints(1);pos+=k*4
  elif code==6:
   k,=ints(1);pos+=80*k
  elif code==7:
   sub,sz,k=ints(3);ext[sub]=b[pos:pos+sz*k];pos+=sz*k
  elif code==999:
   ints(1);break
  else:raise ValueError((p,code,pos))
 assert len(vs)==width,(len(vs),width)
 names={}
 if 13 in ext:
  for pair in ext[13].decode('utf8','replace').split('\t'):
   if '=' in pair:
    s,l=pair.split('=',1);names[s.lower()]=l.rstrip('\x00')
 enc=ext.get(20,b'UTF-8').decode('ascii','ignore').strip('\0') or 'UTF-8'
 cells=[]
 while len(cells)<n*width:
  inst=b[pos:pos+8];pos+=8
  if len(inst)<8:raise ValueError('EOF')
  for c in inst:
   if c==0:continue
   if c==252:break
   if c==253:v=b[pos:pos+8];pos+=8
   elif c==254:v=b' '*8
   elif c==255:v=struct.pack('<d',float('nan'))
   else:v=struct.pack('<d',c-bias)
   cells.append(v)
   if len(cells)==n*width:break
 assert len(cells)==n*width
 ar=np.array(cells,dtype='S8').reshape(n,width)
 out={};numeric={}
 # use raw bytes, not numpy string conversion (trailing NULs matter).
 for i,(typ,name,pf,miss,missvals) in enumerate(vs):
  if typ==-1:continue
  name=names.get(name.lower(),name)
  if typ==0:
   val=np.array([struct.unpack('<d',cells[r*width+i])[0] for r in range(n)])
   val[(val < -1e307)| (val > 1e307)] = np.nan
   if miss>0:
    for m in missvals:val[val==m]=np.nan
   elif miss<0:
    val[(val>=missvals[0])&(val<=missvals[1])]=np.nan
    if miss==-3:val[val==missvals[2]]=np.nan
   numeric[name]=(val,(pf>>16)&255)
  else:
   # long-string physical continuations can span logical variables; only basic strings here.
   count=(typ+7)//8
   val=[b''.join(cells[r*width+i:r*width+i+count])[:typ].decode(enc,'replace').rstrip(' \x00') for r in range(n)]
   out[name]=val
 return n,numeric,out,enc
