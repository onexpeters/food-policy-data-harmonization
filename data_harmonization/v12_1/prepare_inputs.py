"""Extract original historical archives locally, retaining the archival conversion outputs."""
from pathlib import Path
import argparse
import zipfile
import shutil

ARCHIVES=['food.zip','_converted_sav.zip','_converted_xls.zip','_converted_rds.zip']
def extract(archive, destination):
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            parts=Path(info.filename).parts
            if '__MACOSX' in parts or '.DS_Store' in parts:continue
            target=(destination/info.filename).resolve()
            if not target.is_relative_to(destination.resolve()):raise ValueError(f'Unsafe archive member {info.filename}')
            if info.is_dir():target.mkdir(parents=True,exist_ok=True);continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as source,target.open('wb') as dest:shutil.copyfileobj(source,dest)
def main():
    p=argparse.ArgumentParser();p.add_argument('--archives',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument("--raw-only",action="store_true");a=p.parse_args()
    if a.output.exists() and any(a.output.iterdir()):raise ValueError('Use a new, empty output directory')
    a.output.mkdir(parents=True,exist_ok=True)
    for name in (ARCHIVES[:1] if a.raw_only else ARCHIVES):extract(a.archives/name,a.output)
    for f in sorted((a.output/'food').rglob('*.zip')):extract(f,f.parent/f.stem)
if __name__=='__main__':main()
