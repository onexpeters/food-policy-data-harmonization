"""Reconstructed study handlers. V12 is only read by validate(), never by build().
This module implements the initial 12 handlers; reproduce.py combines all 28.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from original_pipeline import CANONICAL_COLUMNS, harmonize_antonschmidt

def base(raw, study, country, unit, path, sheet):
    d = pd.DataFrame('', index=raw.index, columns=CANONICAL_COLUMNS)
    for k,v in dict(study_code=study,country_code=country,unit_type_code=unit,source_file=path,source_sheet=sheet).items(): d[k]=str(v)
    d['source_row']=(raw.index+2).astype(str)
    return d

def csv(root,path): return pd.read_csv(root/path,dtype=str,keep_default_na=False)

def binary(d,active,group):
    d['intervention_active_code']=np.where(active,'1','0');d['treatment_group_code']=np.where(group,'1','0')

def lohmann(root):
    path='70_lohmann/Lohmann_et_al_2022_data.csv'; a=csv(root,path); d=base(a,1,826,1,path,'CSV')
    d['treatment_detail_code']=a.treat.map({'1':'1','0':'2'});d['study_phase_code']=a.post.map({'Pre':'1','Post':'2'})
    binary(d,a.treat.eq('1')&a.post.eq('Post'),a.treat.eq('1'))
    d['food_choice_code']=a.type_choice.map({'Vegan':'5','Vegetarian':'5','Fish':'4','Poultry':'3','Pork':'2','Ruminant':'1'}).fillna('')
    d['food_choice_detail_code']=a.type_choice.map({'Vegan':'1','Vegetarian':'2','Fish':'3','Poultry':'4','Pork':'5','Ruminant':'6'}).fillna('')
    d['location_code']=a.cafe.map(dict(zip('ABCDE','12345')));d['currency_code']='826';d['diet_code']=np.where(a.type_choice.eq('Vegan'),'5','')
    for k,v in {'record_id':'id','date_time':'datetime','price_value':'price_choice','co2e_g':'footprint','menu_options_count':'meals','sales_count':'totalsales'}.items():d[k]=a[v]
    return d

def sasaki(root):
    path='1046_sasaki/data_est.csv';a=csv(root,path);d=base(a,2,392,1,path,'CSV')
    flags=['control','tr_A','tr_B_less','tr_B_mean','tr_B_more']; assert a[flags].eq('1').sum(axis=1).eq(1).all()
    d['treatment_detail_code']=a[flags].eq('1').idxmax(axis=1).map(dict(zip(flags,'12345')))
    d['study_phase_code']=a.round2;binary(d,a.Treat.eq('1')&a['round'].ne('0'),a.Treat.eq('1'))
    d['food_choice_code']=a.item_cat.map({'meat':'7','vegetables':'5'});d['currency_code']='392';d['gender_code']=a.SEX.map({'Female':'1','Male':'2'})
    for k,v in {'record_id':'monitor_ID','date_time':'year_week','price_value':'spend','age_years':'AGE','purchase_quantity_count':'quant','income_code':'Hincome','household_size':'Familysize'}.items():d[k]=a[v]
    return d

def zhang(root):
    path='1004_zhang/combined_data.csv';a=csv(root,path);d=base(a,7,840,2,path,'CSV')
    d['treatment_detail_code']=a.default_meal.map({'meat':'1','veg':'2'});binary(d,a.default_meal.eq('veg'),a.default_meal.eq('veg'))
    for k,v,m in [('food_choice_code','selected_meal',{'meat':'7','veg':'5'}),('diet_code','diet',{'omnivore':'1','pescatarian':'3','vegetarian':'4','vegan':'5'}),('gender_code','gender',{'female':'1','male':'2'}),('age_band_code','age',dict(zip(['Under 18','18-24','25-34','35-44','45-54','55-64','65-74'],'1234567'))),('hispanic_code','ethnicity',{'not hispanic or latinx':'0','hispanic or latinx':'1'}),('satisfaction_code','is_satisfied',dict(zip(['disagree','neutral','agree','strongly_agree','very_strongly_agree'],'12345')))]:d[k]=a[v].map(m).fillna('')
    d['satisfaction_scale_max']=np.where(d.satisfaction_code.ne(''),'5','');return d

def schaufele(root):
    path='1077_schaufele.xlsx';sheet='Tabelle1';a=pd.read_excel(root/path,sheet_name=sheet);d=base(a,9,380,3,path,sheet)
    # Three consecutive seven-day experimental blocks, identified by source design labels.
    assert len(a)==21 and a['experimental design'].dropna().tolist()==['control: no intervention','Intervention 1','Intervention 2']
    d['study_phase_code']=(a.index//7+1).astype(str);d['treatment_detail_code']=d.study_phase_code;binary(d,a.index>=7,a.index>=7)
    for k,v in {'participant_count':'number of persons','food_waste_total_g':'plate waste (in grams)','food_waste_g_per_person':'plate waste per person (in grams)'}.items():d[k]=a[v].astype(str)
    return d

def marcone(root):
    path='1082_marcone/PLATES__data.xlsx';sheet='Data_MayaFormat';a=pd.read_excel(root/path,sheet_name=sheet);d=base(a,10,840,3,path,sheet)
    d['treatment_detail_code']=a.treat.astype(str);binary(d,a.treat.eq(2),a.treat.eq(2))
    d['food_choice_code']=a.meat.str.split().str[-1].map({'beef':'1','pork':'2','chicken':'3','salmon':'4'});d['food_choice_detail_code']=d.food_choice_code
    d['serving_station_code']=a.station.map({'A':'1','B':'2'});d['sales_count']=a.tallies.astype(str);d['total_meat_weight_g']=(a.meatWeight*1000).astype(str);return d

def anton(root):
    d=harmonize_antonschmidt(root/'3_antonschmidt',CANONICAL_COLUMNS)
    for c in ['party_size','hotel_days']:d[c]=d[c].replace('99','')
    return d

def numeric_codes(a):
    return a.map(lambda x: '' if pd.isna(x) else str(int(x)) if float(x).is_integer() else str(x))

def plamondon(root):
    path='93_plamondon.xlsx';sheet='BD';a=pd.read_excel(root/path,sheet_name=sheet);d=base(a,8,124,2,path,sheet)
    d['treatment_detail_code']=a.TX.map({1:'2',2:'3',3:'4',4:'1'});binary(d,a.TX.ne(4),a.TX.ne(4));d['gender_code']=a.SEXE.map({1:'2',2:'1'})
    d['food_choice_code']=a.CHOIX.map({'poulet':'3','burrito':'8'});d['food_choice_detail_code']=a.CHOIX.map({'poulet':'1','burrito':'2'})
    for k,v in {'record_id':'NOMAT','income_code':'revenue_fam','consumption_g':'CONSO_g','consumption_kcal':'CONSO_kcal','education_code':'scolar'}.items():d[k]=numeric_codes(a[v])
    return d

def converted(root,path):return pd.read_csv(root.parent/'_converted_sav'/path)

def kaiser(root):
    path='55_kaiser.csv';a=converted(root,path);d=base(a,19,276,2,path,'converted SAV')
    d['treatment_detail_code']=a.group.map({0:'1',1:'2'}).fillna('');d['treatment_group_code']=numeric_codes(a.group);d['intervention_active_code']=d.treatment_group_code
    d['gender_code']=a.sex.map({1:'2',2:'1'}).fillna('');d['record_id']=a.CODE1.fillna('')
    for k,v in {'date_time':'Wave','age_years':'age','purchase_quantity_count':'receipts'}.items():d[k]=numeric_codes(a[v])
    return d

def reinders_chefs(root):
    path='1024_reinders/JEP_Chefs Menu_s sales_Dataset.csv';a=converted(root,path);d=base(a,22,528,1,path,'converted SAV')
    d['treatment_detail_code']=numeric_codes(a.Condition);binary(d,a.Condition.ne(1),a.Condition.ne(1));d['food_choice_code']=a.ChefsMenuV2.map({0:'7',1:'5'}).fillna('');d['food_choice_detail_code']=numeric_codes(a.ChefsMenu);return d

def lange(root):
    path='148_lange/Dataset_prosocial_incentives_vegetarian_pasta.csv';a=converted(root,path);d=base(a,24,56,1,path,'primary field experiment')
    d['treatment_detail_code']=numeric_codes(a.Condition_Numeric);d['study_phase_code']=np.where(a.Condition_Numeric.eq(1),'1','2');binary(d,a.Condition_Numeric.ne(1),a.PSConditionNumeric.eq(1))
    d['gender_code']=a.GenderEstimate.map({'V':'1','M':'2'}).fillna('');d['food_choice_code']=a.Veggie.map({0:'7',1:'5'});d['meal_period_code']=a.Timeoftheday.map({'Lunch':'1','Dinner':'2'});d['date_time']=a.Date;d['age_years']=numeric_codes(a.AgeEstimate);return d

def beyer(root):
    # Reproduce the historical converted-RDS input, not the narrower published sample.
    source=root.parent/'_converted_rds'/'1104_beyer';a=pd.read_csv(source/'dish_choices__data.csv');plan=pd.read_csv(root/'1104_beyer'/'dish_plan.csv');times=pd.read_csv(source/'tment_data__data.csv')
    assert a.time.eq(0).all(), 'Unexpected transaction time conversion; use a separate release for corrected times'
    a['source_row']=a.index+2
    # The authors approximate each plate as half main dish and half side dish;
    # side dish intensity = median of all dish-plan intensities (before day-9 exclusion).
    side=plan.co2e100g.median()
    codebook=pd.read_csv(Path(__file__).with_name("code_definitions.csv"),dtype=str,keep_default_na=False)
    codebook=codebook[(codebook.study=="1104_beyer")&(codebook.feature=="food_choice_detail_code")]
    details=dict(zip(codebook.meaning,codebook.code))
    a=a.merge(plan,on=['eday','dish'],how='inner',validate='many_to_one').query('eday != 9').sort_values('source_row').reset_index(drop=True)
    path='1104_beyer/dish_choices.rds';d=base(a,28,276,1,path,'dish_choices; main-dish rows; eday 9 excluded')
    d['source_row']=numeric_codes(a.source_row);d['study_phase_code']=numeric_codes(a.eday);d['record_id']=numeric_codes(a.pcard_id);d['date_time']=a.eday.map(times.set_index('eday').cday)
    d['food_choice_detail_code']=a.dish.map(details)
    # Meat/fish flag establishes plant choices; historical codebook distinguishes meat species by dish name.
    codes={1:[6,7,8,9,14,49,50],2:[43,51,64,66],3:[15,32,47,53,60],4:[11,41,42],7:[37]}
    meat={str(i):str(k) for k,items in codes.items() for i in items}
    d['food_choice_code']=np.where(a.mtfsh,d.food_choice_detail_code.map(meat),'5');assert d.food_choice_code.notna().all()
    d['location_code']='1';d['serving_station_code']=a.counter.map({'red':'1','yellow':'2'});d['purchase_quantity_count']='1'
    d['co2e_g']=((a.co2e100g+side)*a.weight/200).round(6).astype(str);d['portion_quantity_g']=numeric_codes(a.weight)
    d['customer_group_code']=a.customer_group.map({'Studierende':'1','Bedienstete':'2','Gäste':'3'});d['takeaway_code']=a.to_go.map({False:'0',True:'1'});return d

def brunner(root):
    from openpyxl.utils.datetime import to_excel
    out=[]
    for phase in ['Label','Reference']:
        path=f'10_brunner/all/Consumption {phase}_consolidated.xlsx';sheet=f'Consumption {phase} Phase';a=pd.read_excel(root/path,sheet_name=sheet);d=base(a,3,752,1,path,sheet)
        flag=phase=='Label';d['treatment_detail_code']='2' if flag else '1';d['intervention_active_code']=d['treatment_group_code']='1' if flag else '0'
        d['date_time']=a.Date.map(lambda t: str(int(to_excel(t))))
        group='Product group' if flag else 'Produt Group';amount='Amount purchased' if flag else 'Amount'
        d['food_choice_code']=a[group].map({'Classic Kött':'7','Classic Fisk':'4','Classic Vegetarisk':'5','Classic Salad':'5','Veckans Soppa':'8'})
        d['gender_code']=a.Gender.map({'M':'2','K':'1'});d['diet_code']=a['Dietary Habit'].map({'meat&fish':'1','carnivore':'1','mixed':'2','pesco-vegetarian':'3'}).fillna('')
        for k,v in {'record_id':'ID','location_code':'Place','age_years':'Age','purchase_quantity_count':amount}.items():d[k]=numeric_codes(a[v])
        d['co2e_g']=numeric_codes(a.Footprint*1000);out.append(d)
    path='10_brunner/aggregates/aggregated_data_20200616_CarbonLabelPaper_Question effect size on sales_FB.xlsx';sheet='data';a=pd.read_excel(root/path,sheet_name=sheet);d=base(a,3,752,3,path,sheet)
    d['date_time']=a.Date.map(lambda t: str(int(to_excel(t))));d['treatment_detail_code']=numeric_codes(a.treat+1);binary(d,a.treat.eq(1),a.treat.eq(1));out.append(d)
    return pd.concat(out,ignore_index=True)

HANDLERS={1:lohmann,2:sasaki,7:zhang,9:schaufele,10:marcone,25:anton,8:plamondon,19:kaiser,22:reinders_chefs,24:lange,28:beyer,3:brunner}
KEY=['study_code','source_file','source_sheet','source_row']

def validate(d,reference):
    ref=pd.read_csv(reference,dtype=str,keep_default_na=False);ref=ref[ref.study_code.isin(d.study_code.unique())]
    a=d.fillna('').astype(str).copy();b=ref.copy()
    # Gravert reshapes one source row into three food-category records.
    for frame in [a,b]:frame['_category_key']=frame.food_choice_code.where(frame.study_code.eq('15'),'')
    a=a.set_index(KEY+['_category_key']);b=b.set_index(KEY+['_category_key'])
    if not a.index.is_unique or not b.index.is_unique:raise ValueError('Nonunique provenance')
    if set(a.index)!=set(b.index):raise ValueError('Provenance mismatch')
    b=b.reindex(a.index);rows=[]
    for k in d.study_code.unique():
        x=a.loc[k];y=b.loc[k];bad=[]
        for c in x:
            u=x[c];v=y[c];match=u.eq(v)
            # Numeric equivalence only for non-key, nonmissing finite numbers.
            un=pd.to_numeric(u,errors='coerce');vn=pd.to_numeric(v,errors='coerce')
            match|=un.notna()&vn.notna()&np.isclose(un,vn,rtol=1e-10,atol=1e-9)
            if not match.all():bad.append(f'{c}:{int((~match).sum())}')
        rows.append({'study_code':k,'rows':len(x),'status':'PASS' if not bad else 'FAIL','mismatched_fields':';'.join(bad)})
    return pd.DataFrame(rows)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path);args=p.parse_args()
    d=pd.concat([f(args.root) for f in HANDLERS.values()],ignore_index=True).fillna('');d.to_csv(args.output,index=False)
    if args.reference:
        report=validate(d,args.reference);print(report.to_string(index=False));report.to_csv(args.output.with_suffix('.validation.csv'),index=False)
        if (report.status!='PASS').any():raise SystemExit(1)
if __name__=='__main__':main()
