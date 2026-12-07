"""Restricted independent conversions for the archived research inputs."""
import argparse, datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd
from sav_reader import read_sav
from xls_reader import read_xls
from rds_reader import Xdr
from openpyxl.utils.datetime import from_excel

def sav_frame(p):
    n,nums,strings,enc=read_sav(p);out={}
    for name,(v,fmt) in nums.items():
        if fmt in (20,21,22):
            def fmtval(x):
                if not np.isfinite(x):return ''
                if fmt==21:return str(dt.timedelta(seconds=float(x))).zfill(8)
                date=dt.datetime(1582,10,14)+dt.timedelta(seconds=float(x))
                return date.strftime('%Y-%m-%d' if fmt==20 else '%Y-%m-%d %H:%M:%S')
            out[name]=[fmtval(x) for x in v]
        else:out[name]=v
    out.update(strings)
    return pd.DataFrame(out)

def xls_frames(p):
    for name,data in read_xls(p).items():
        nr=max(k[0] for k in data)+1;nc=max(k[1] for k in data)+1
        def cell(r,c):
            v,fmt=data.get((r,c),(None,0))
            if isinstance(v,(int,float)) and fmt==14:return from_excel(v).strftime('%Y-%m-%d')
            return v
        names=[]
        for c in range(nc):
            v=cell(0,c);s=f'Unnamed: {c}' if v is None or v=='' else str(v);base=s;i=1
            while s in names:s=f'{base}.{i}';i+=1
            names.append(s)
        yield name,pd.DataFrame([[cell(r,c) for c in range(nc)] for r in range(1,nr)],columns=names)

def rds_frame(p):
    x=Xdr(p);t,v,a=x.read();assert x.i==len(x.b);out={}
    for name,(typ,values,attrs) in zip(a['names'][1],v):
        cls=attrs.get('class',(None,[]))[1]
        if 'Date' in cls:values=[(dt.date(1970,1,1)+dt.timedelta(days=float(q))).isoformat() for q in values]
        elif typ==10:values=[bool(q) if q!=-2147483648 else None for q in values]
        elif typ==13:values=[int(q) if q!=-2147483648 else None for q in values]
        out[name]=values
    return pd.DataFrame(out)

def compare(a,b):
    assert len(a)==len(b),(len(a),len(b));bad=[];missing=[]
    a=a.fillna('').astype(str)
    for c in b:
        if c not in a:missing.append(c);continue
        u=a[c];v=b[c];match=u.eq(v);un=pd.to_numeric(u,errors='coerce');vn=pd.to_numeric(v,errors='coerce');match|=un.notna()&vn.notna()&np.isclose(un,vn,rtol=1e-10,atol=1e-9)
        if not match.all():bad.append(f'{c}:{int((~match).sum())}')
    return ';'.join(bad),';'.join(missing)

def convert(root,reference=None):
    reports=[]
    for kind in ['sav','xls','rds']:
        for p in sorted(root.rglob('*.'+kind)):
            rel=p.relative_to(root);frames=[(None,sav_frame(p))] if kind=='sav' else list(xls_frames(p)) if kind=='xls' else [('data',rds_frame(p))]
            for sheet,df in frames:
                filename=p.stem+('__'+sheet.replace(' ','_') if sheet else '')+'.csv';dest=root.parent/('_converted_'+kind)/rel.parent/filename;dest.parent.mkdir(parents=True,exist_ok=True);df.to_csv(dest,index=False)
                diff,missing=('','')
                if reference:
                    b=pd.read_csv(reference/('_converted_'+kind)/rel.parent/filename,dtype=str,keep_default_na=False);diff,missing=compare(df,b)
                reports.append(dict(format=kind,source=str(rel),sheet=sheet or '',rows=len(df),columns=len(df.columns),differences=diff,missing_columns=missing))
    return pd.DataFrame(reports)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);p.add_argument('--archival-conversions',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report=convert(a.root,a.archival_conversions);report.to_csv(a.report,index=False);print(report.to_string(index=False))
