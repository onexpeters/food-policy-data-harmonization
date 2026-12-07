"""Stream the canonical CSV into an Excel workbook, then verify every data cell."""
import argparse,csv,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
import xlsxwriter

META=Path(__file__).resolve().parent
SHEETS={'feature_definitions':'Feature_Definitions','code_definitions':'Code_Definitions','country_mapping':'Country_Mapping','paper_resolved_changes':'Paper_Resolved_Changes','studies_added_v9_v11':'Studies_Added_v9_v11','studies_added_v12':'Studies_Added_v12','remaining_studies':'Remaining_Studies','still_unresolved':'Still_Unresolved','studies_added_v6':'Studies_Added_v6','study_status':'Study_Status','validation_results':'Validation','conversion_validation':'Conversion_Validation'}

def export(source,dest):
    # Original workbook stored the canonical values as text. Preserve that representation.
    w=xlsxwriter.Workbook(str(dest),{'constant_memory':True,'strings_to_formulas':False,'strings_to_urls':False})
    header=w.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#235367','text_wrap':True,'valign':'vcenter'})
    def table(name,rows):
        ws=w.add_worksheet(name);ws.freeze_panes(1,0);nr=0;nc=0
        for i,row in enumerate(rows):
            nr=i+1;nc=max(nc,len(row))
            for j,value in enumerate(row):
                if value!='':ws.write_string(i,j,str(value),header if i==0 else None)
        ws.set_row(0,32);ws.set_column(0,max(nc-1,0),20)
        if nr and nc:ws.autofilter(0,0,nr-1,nc-1)
        return ws
    with source.open(newline='',encoding='utf8') as f:table('Data',csv.reader(f))
    table('README',[
      ['Food policy harmonised dataset V12.1','Description'],['Records','240985'],['Studies','28'],['Variables','56'],['Version','Source-backed reconstruction; 42 Lemken gender values corrected against original survey and codebook.'],['Reproducibility','Generated from original research archive without historical merged CSV or conversion files.'],['Limitations','Historical Beyer time flattening intentionally retained; review source licences before redistribution.'],['Data types','Canonical values stored as text, as in the historical workbook. Blank represents missing/not applicable.'],['Validation','27 studies match V12 in every field; Lemken differs only in 42 gender codes.']])
    for filename,sheet in SHEETS.items():
        with (META/(filename+'.csv')).open(newline='',encoding='utf8') as f:table(sheet,csv.reader(f))
    with (META/'study_status.csv').open(newline='',encoding='utf8') as f:table('Summary',csv.reader(f))
    w.close()

def verify(source,dest):
    # Direct OOXML check, independent of the workbook writer. No type inference or numeric tolerance.
    ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with source.open(newline='',encoding='utf8') as f,zipfile.ZipFile(dest) as z,z.open('xl/worksheets/sheet1.xml') as xml:
        rows=csv.reader(f);count=0
        for _,e in ET.iterparse(xml,events=('end',)):
            if e.tag!=ns+'row':continue
            expected=next(rows);actual=['']*len(expected)
            for cell in e.findall(ns+'c'):
                col=0
                for c in cell.attrib['r']:
                    if c.isdigit():break
                    col=col*26+ord(c)-64
                actual[col-1]=''.join(t.text or '' for t in cell.iter(ns+'t'))
            assert expected==actual,(count,'Workbook value mismatch')
            count+=1;e.clear()
        assert next(rows,None) is None and count==240986,count
    print(f'PASS: {count-1:,} data rows, 56 columns, all values exactly match regenerated CSV')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv',type=Path,required=True);p.add_argument('--xlsx',type=Path,required=True);a=p.parse_args();export(a.csv,a.xlsx);verify(a.csv,a.xlsx)
