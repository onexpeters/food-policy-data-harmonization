"""Rebuild all 28 studies from raw input; historical V12 is validation-only."""
import argparse, csv, json
from pathlib import Path
import numpy as np
import pandas as pd
from rebuild_verified import HANDLERS, validate, KEY
from remaining_handlers import ADDITIONAL
from original_pipeline import CANONICAL_COLUMNS
from convert_inputs import convert
from prepare_inputs import extract

ALL={**HANDLERS,**ADDITIONAL}
META=Path(__file__).resolve().parent

def build(root):
    assert set(ALL)==set(range(1,29))
    frames=[]
    for k,f in sorted(ALL.items()):
        d=f(root).fillna('').astype(str);assert list(d)==CANONICAL_COLUMNS
        assert d.study_code.eq(str(k)).all()
        frames.append(d)
    d=pd.concat(frames,ignore_index=True)
    assert d.shape==(240985,56),d.shape
    key=d[KEY].copy();key['_category_key']=d.food_choice_code.where(d.study_code.eq('15'),'');assert not key.duplicated().any()
    manifest=pd.read_csv(META/'source_manifest.csv',dtype=str)
    expected=manifest.assign(expected_rows=manifest.expected_rows.astype(int)).groupby('study_code').expected_rows.sum().to_dict()
    assert d.study_code.value_counts().to_dict()==expected
    return d

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path);p.add_argument('--convert',action='store_true');p.add_argument('--archival-conversions',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.convert:convert(a.root,a.archival_conversions).to_csv(a.output/'conversion_validation.csv',index=False)
    d=build(a.root);d.to_csv(a.output/'food_standardized_numeric_v12_1.csv',index=False)
    if a.reference:
        report=validate(d,a.reference);report.to_csv(a.output/'validation_results.csv',index=False);print(report.to_string(index=False))
        bad=report[report.status!='PASS'];assert len(bad)==1 and str(bad.iloc[0].study_code)=='4' and bad.iloc[0].mismatched_fields=='gender_code:42',bad
    print('Complete reconstruction:',d.shape)
if __name__=='__main__':main()
