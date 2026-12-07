"""Source-specific reconstructed handlers; reference data never used at runtime."""
from pathlib import Path
import numpy as np
import pandas as pd
from rebuild_verified import base,binary,numeric_codes

def copy(d,a,m):
    for dest,src in m.items():d[dest]=a[src].map(lambda v:'' if pd.isna(v) else str(v))

def nums(d,a,m):
    for dest,src in m.items():d[dest]=numeric_codes(a[src])

def mapped(d,a,dest,src,m):d[dest]=a[src].map(m).fillna('').astype(str)

def treatment(d,a,col,control=1):
    d['treatment_detail_code']=numeric_codes(a[col]);binary(d,a[col].ne(control),a[col].ne(control))

def scale(d,name,maxval):d[name+'_scale_max']=np.where(d[name+('_code' if name=='satisfaction' else '_value')].ne(''),str(maxval),'')

def lemken(root):
    from openpyxl.utils.datetime import to_excel
    name='Food_choices_clinic.xlsx';sheet='Weser_STATA';a=pd.read_excel(root/'1013_lemken'/name,sheet_name=sheet);d=base(a,4,276,1,'1013_lemken_unzipped/'+name,sheet)
    treatment(d,a,'Phase');d['study_phase_code']=d.treatment_detail_code;d['date_time']=a.Date_intervention.map(lambda t:str(int(to_excel(t))))
    mapped(d,a,'gender_code','Gender',{0:'2',1:'1',2:'3'});nums(d,a,{'record_id':'ID','portion_quantity_g':'Quantity_choice'})
    name='Data_survey.xlsx';sheet='Organized_valid_Weser_STATA';a=pd.read_excel(root/'1013_lemken'/name,sheet_name=sheet);e=base(a,4,276,2,'1013_lemken_unzipped/'+name,sheet);e['treatment_detail_code']=e['study_phase_code']='1';e['treatment_group_code']=e['intervention_active_code']='0'
    # Survey codes are from a different questionnaire than clinic sales. Raw survey and organised survey agree; use the survey gender codes, correcting 42 historical V12 records.
    mapped(e,a,'gender_code','Gender',{1:'1',2:'2',3:'3'});nums(e,a,{'record_id':'ID','location_code':'Region','age_years':'Age','income_code':'Income','education_code':'Education'})
    return pd.concat([d,e],ignore_index=True)

def berke(root):
    name='ff-master/data/cleaned-online-v1-prolific-sample.csv';a=pd.read_csv(root/'1096_berke'/name);d=base(a,6,840,2,'1096_berke_unzipped/'+name,'CSV');print('',end='')
    # Historical treatment-detail codes distinguish labelled and unlabelled versions in opposite order to binary active flag.
    active=a.Q_sandwich_1.isna();d['treatment_detail_code']=np.where(active,'1','2');binary(d,active,active)
    copy(d,a,{'record_id':'ResponseId','date_time':'RecordedDate'});nums(d,a,{'income_code':'Q_demos_income','hunger_value':'Q_current_hunger'});d['hunger_scale_max']='4'
    mapped(d,a,'gender_code','Q_demos_gender',{1:'2',2:'1',3:'3',4:'4'});d['race_code']=a.Q_demos_race.astype(str).map(lambda v:'7' if ',' in v else v if v in list('123456') else '')
    return d

def fatemi(root):
    path='1014_fatemi.xlsx';out=[]
    for phase,sheet in enumerate(['Sheet2','Sheet3'],1):
        a=pd.read_excel(root/path,sheet_name=sheet).iloc[:13];d=base(a,11,364,3,path,sheet);d['treatment_detail_code']=d['study_phase_code']=str(phase);d['intervention_active_code']=d['treatment_group_code']=str(phase-1);d['currency_code']='364'
        copy(d,a,{'date_time':'روز'});nums(d,a,{'price_value':'قیمت','co2e_g':'CO2','food_waste_g_per_person':'کل به ازازی فرد' if phase==1 else 'کل به ازای فرد','food_waste_total_g':'کل مقدار غذای تلف شده','participant_count':'تعداد کل غذای توزیع شده'});out.append(d)
    return pd.concat(out,ignore_index=True)

def guedes(root):
    path='1085_guedes/YNOT Institute - Data request/Data/data_clean.csv';a=pd.read_csv(root/path);d=base(a,12,620,3,'1085_guedes/data_clean.csv','sales');d['treatment_detail_code']=d['study_phase_code']=a.condicao.map({'pre':'1','durante':'2','pos':'3'});binary(d,a.condicao.eq('durante'),a.condicao.eq('durante'));copy(d,a,{'date_time':'date'});nums(d,a,{'sales_count':'ref','participant_count':'total_ref'});mapped(d,a,'meal_period_code','refeicao',{'ALMOÇO':'1','JANTAR':'2','SNACK':'3'});mapped(d,a,'food_choice_code','tipologia',{'CARNE':'7','PEIXE':'4','VEGETARIANO':'5'})
    path='1085_guedes/YNOT Institute - Data request/Data/data_questionnaires_clean.csv';a=pd.read_csv(root/path);e=base(a,12,620,2,'1085_guedes/data_questionnaires_clean.csv','questionnaire');e['treatment_detail_code']=e['study_phase_code']='2';e['intervention_active_code']=e['treatment_group_code']='1';copy(e,a,{'record_id':'ResponseId','date_time':'RecordedDate'});nums(e,a,{'age_years':'Idade','satisfaction_code':'Gostar'});scale(e,'satisfaction',5)
    mapped(e,a,'meal_period_code','Refeicao',{'Almoço':'1','Jantar':'2'});mapped(e,a,'food_choice_code','Prato',{'Outro. Qual?':'8','Prato de carne':'7','Prato de peixe':'4','Prato vegetariano':'5'});mapped(e,a,'gender_code','Genero',{'Feminino':'1','Masculino':'2','Outro. Qual?':'3','Prefiro não responder':'4'});return pd.concat([d,e],ignore_index=True)

def soma(root):
    path='112_soma/Toronto Food Waste De-identified Survey 1 and 2.xlsx';a=pd.read_excel(root/path,sheet_name='data');d=base(a,13,124,2,path,'data');mapped(d,a,'treatment_detail_code','Campaign',{'Control':'1','Info':'2','Game':'3','Comm':'4'});d['treatment_group_code']=np.where(a.Campaign.eq('Control'),'0','1');copy(d,a,{'record_id':'ID'});mapped(d,a,'gender_code','dem1s1',{'A':'2','B':'1'});mapped(d,a,'income_code','dem6s1',dict(zip('ABCDEFG','1234567')));mapped(d,a,'education_code','dem5s1',dict(zip('ABCD','1234')));d['household_size']=numeric_codes(a.dem3s1+a.dem4s1);return d

def lohmann2024(root):
    name='Replication package/Lohmann2024_analysis_data.dta';a=pd.read_stata(root/'1005_lohmann/5'/name,convert_categoricals=False);d=base(a,16,826,2,'1005_lohmann/'+name,'analysis_data');treatment(d,a,'condition');d['date_time']=pd.to_datetime(a.date).dt.strftime('%Y-%m-%d %H:%M:%S');d['currency_code']='826'
    nums(d,a,{'record_id':'pid','age_years':'age','purchase_quantity_count':'numberitems','income_code':'income','diet_code':'diet','satisfaction_code':'satisfaction','education_code':'edu'});d['price_value']=a.total_price.astype('float64').astype(str);d['co2e_g']=(a.total_ghg.astype('float64')*1000).astype(str);d['satisfaction_scale_max']='5'
    prot={'Chicken':'3','Vegetarian':'5','Beef':'1','Vegan':'5','Fish':'4','Seafood':'4','Pork':'2','Drink':'8'};mapped(d,a,'food_choice_code','item1_protein',prot);mapped(d,a,'food_choice_2_code','item2_protein',prot);mapped(d,a,'gender_code','female',{1:'1',0:'2'});mapped(d,a,'race_code','ethnicity',{8:'6',10:'1',6:'2',7:'7',1:'4',3:'4',2:'4',5:'4',9:'1',4:'4'});return d

def dannenberg(root):
    path=next((root/'1028_dannenberg').glob('*.dta'));a=pd.read_stata(path,convert_categoricals=False);d=base(a,17,276,2,'1028_dannenberg/Dataset Dannenberg, Klatt and Weinga\u0308rtner for YNOT project.dta','stata_data');treatment(d,a,'Treatment');nums(d,a,{'record_id':'SessionID','date_time':'date','age_years':'age'});mapped(d,a,'food_choice_code','voucher',{1:'5',2:'5',3:'7',4:'8'});mapped(d,a,'gender_code','male',{0:'1',1:'2'});mapped(d,a,'diet_code','diet_ordered',{1:'1',2:'2',3:'2',4:'4',5:'5',6:'6'});return d

def taillie(root):
    path='1070_taillie/merged data_public.dta';a=pd.read_stata(root/path,convert_categoricals=False);d=base(a,18,840,2,path,'stata_data');treatment(d,a,'arm');d['currency_code']='840';nums(d,a,{'age_years':'age','purchase_quantity_count':'quantity','income_code':'income','education_code':'education','total_meat_weight_g':'weight_rm','price_value':'totalprice'});mapped(d,a,'gender_code','gender',{1:'1',2:'2',3:'3',4:'3'});mapped(d,a,'race_code','race_eth',{3:'2',2:'1',4:'4'});mapped(d,a,'hispanic_code','ethnicity',{1:'0',2:'1',3:'1',4:'1'});return d

def reinders_menu(root):
    path='99_reinders/Dataset Menu Engineering_cleaned_paper.csv';a=pd.read_csv(root.parent/'_converted_sav'/path);d=base(a,20,528,2,path,'converted SAV');treatment(d,a,'Conditie');nums(d,a,{'record_id':'Resp_ID','food_choice_detail_code':'Gerecht','location_code':'Locatie','age_years':'Leeftijd','satisfaction_code':'V5_TevredenGerecht','education_code':'V13_Opleiding'});copy(d,a,{'date_time':'Datum'});mapped(d,a,'food_choice_code','Soort',{1:'7',2:'4'});mapped(d,a,'gender_code','V12_Geslacht',{1:'2',2:'1'});d['satisfaction_scale_max']='5';return d

def vanherpen(root):
    folder='123_vanherpen/';spec=[('originele data study1 doggy bag paper.csv','Respondent',None,None,'Geslacht','Leeftijd',{0:'2',1:'1'},None),('Data bestand doggy bag study2.csv','RespondentNr','Datum','Versie','Geslacht','Leeftijd',{0:'2',1:'1'},1),('cleaned data study3 doggy bag paper.csv',None,'RecordedDate','conditie','Q15','Q16',{1:'2',2:'1',3:'4'},1),('Data lebolunch study 4 doggy bags.csv','ppnr',None,'con','geslacht','leeftijd',{1:'2',2:'1'},1),('Doggy bag exp 5 cleaned data without flatliners.csv',None,'RecordedDate','c_serveerster','Q20','Q21',{1:'2',2:'1',3:'4'},3)]
    out=[]
    for i,(name,rec,date,cond,gender,age,gm,ctrl) in enumerate(spec,1):
        path=folder+name;a=pd.read_csv(root.parent/'_converted_sav'/path);d=base(a,23,528,2,path,f'Experiment {i}');d['source_row']=str(i)+':'+d.source_row;d['study_phase_code']=str(i);mapped(d,a,'gender_code',gender,gm);nums(d,a,{'age_years':age});
        if rec:nums(d,a,{'record_id':rec})
        if date:copy(d,a,{'date_time':date})
        if cond:d['treatment_detail_code']=numeric_codes(i*100+a[cond]);binary(d,a[cond].ne(ctrl),a[cond].ne(ctrl))
        out.append(d)
    return pd.concat(out,ignore_index=True)

ADDITIONAL={4:lemken,6:berke,11:fatemi,12:guedes,13:soma,16:lohmann2024,17:dannenberg,18:taillie,20:reinders_menu,23:vanherpen}

def reinholds(root):
    path='145_reinholds/Dataset 1.xlsx';a=pd.read_excel(root/path,header=None);rows=[];m={'Många väljer':'2','Känns bra':'3','Smakar bra':'4','Kontroll dag':'5','Position':'6'}
    for i,r in a.iterrows():
        if not isinstance(r[2],str) or '(' not in r[2]:continue
        date,label=r[2].split(' (',1);label=label.rstrip(')').split('/')[0];code=m[label]
        for j,col in [(1,3),(2,6)]:rows.append(dict(source_row=f'{i}.{j}',date_time=date,treatment_detail_code=code,intervention_active_code='0' if code=='5' else '1',treatment_group_code='0' if code=='5' else '1',location_code=str(j),sales_count=str(r[col])))
    a=pd.DataFrame(rows);d=base(a,14,752,3,path,'Blad1');d['study_phase_code']='2';d['food_choice_code']='5';d[a.columns]=a;return d

def gravert(root):
    path='40_gravert/Data for Nudging a la carte Gravert.xlsx';a=pd.read_excel(root/path,header=None);rows=[];phase=0
    for i,r in a.iterrows():
        if r[0]=='Pre-intervention':phase=1
        elif r[0]=='Intervention':phase=2
        elif r[0]=='Post-Intervention':phase=3
        if phase not in (1,2) or not str(r[1]).startswith('Week '):continue
        for menu in ([0] if phase==1 else [0,1]):
            for category,col in [('7',2),('4',4),('5',6)]:
                rows.append(dict(source_row=str(i+1) if phase==1 else f'{i+1}.{menu+2}',date_time=r[1],treatment_detail_code='1' if phase==1 else str(menu+2),study_phase_code=str(phase),intervention_active_code=str(phase-1),treatment_group_code='' if phase==1 else str(menu),food_choice_code=category,sales_count=str(r[col+menu])))
    a=pd.DataFrame(rows);d=base(a,15,752,3,path,'Ark1');d[a.columns]=a;return d

def lane(root):
    import datetime as dt
    a=pd.read_csv(root.parent/'_converted_xls/1051_lane/CO2ferry__2022-05-09_-_2022-05-22.csv',header=None);rows=[]
    for week,i in enumerate(a.index[a[5].eq('Passengers/Guests:')],1):
        assert a.iloc[i+1,1]=='Item nr';j=i+2
        while pd.notna(a.iloc[j,1]):
            r=a.iloc[j];item=int(r[1]);weight=float(r[0]);carbon=float(r[2]);category='4' if item in {1,2,4,586} else '5' if item in {26,171,600032} else '7'
            for day in range(7):
                date=dt.date(2022,5,9)+dt.timedelta(days=(week-1)*7+day)
                rows.append(dict(source_row=f'W{week}:item{item}:{date.strftime("%A")}',date_time=date.isoformat(),treatment_detail_code=str(week),study_phase_code=str(week),intervention_active_code=str(week-1),treatment_group_code=str(week-1),food_choice_code=category,food_choice_detail_code=str(item),price_value=str(r[5]),co2e_g=str(carbon*weight*1000),sales_count='0' if pd.isna(r[6+day]) else str(r[6+day]),portion_quantity_g=str(weight*1000),carbon_intensity_gco2e_per_kg=str(carbon*1000),passenger_count=str(a.iloc[i,6+day])))
            j+=1
    a=pd.DataFrame(rows);d=base(a,26,'',3,'1051_lane/CO2ferry.xls','2022-05-09 - 2022-05-22');d['currency_code']='752';d['location_code']='1';d['menu_options_count']='19';d[a.columns]=a;return d

def soregaroli(root):
    out=[]
    for cust,name,sheet,cn in [(1,'dataset_repeated','Dataset','returning_customers'),(2,'dataset_occasional','Sheet1','occasional_customers')]:
        a=pd.read_csv(root.parent/f'_converted_xls/1083_Soregaroli/{name}__{sheet}.csv');d=base(a,27,380,1,f'1083_Soregaroli/{name}.xls',cn);d['source_row']=cn+':'+d.source_row;d['treatment_detail_code']=d['study_phase_code']=numeric_codes(a.treatment+1);d['intervention_active_code']=d['treatment_group_code']=numeric_codes(a.treatment);d['meal_period_code']=a.lunch.map({1:'1',0:'2'});d['location_code']='1';d['customer_type_code']=str(cust);copy(d,a,{'date_time':'data'});nums(d,a,{'purchase_quantity_count':'order_size','carbon_label_selected_code':'presence','online_order_code':'online'});
        if cust==1:nums(d,a,{'record_id':'newid'})
        out.append(d)
    return pd.concat(out,ignore_index=True)

ADDITIONAL.update({14:reinholds,15:gravert,26:lane,27:soregaroli})

def stillman(root):
    # Historical treatment labels and self-described gender recoding, including
    # original spelling variants. The codebook retains the historical grouping;
    # this is not an inference of individual gender from other characteristics.
    folder=root/'1053_stillman/osfstorage-archive';prefix='1053_stillman/osfstorage-archive_unzipped/';out=[]
    def gender(x):
        female={'f','female','woman','women','femaaale','femail','femaile','femalle','femal','female`','female``','femsle','female (sex)','female - she/her','female/woman','fem'}
        male={'m','male','man','males','make','male.','male (born and identified as)','male/man','mal3'}
        other={'non binary','non-binary','nonbinary','trans female','transmasculine','transgender male','transient perverted fluid gender','trans male','trans-masculine (trans man/nonbinary)'}
        return x.str.strip().str.lower().map(lambda v:'1' if v in female else '2' if v in male else '3' if v in other else '')
    conds={'control':'1','globe':'2','numbers':'3','globe_numbers':'4','numbers_cars':'5','stoplight':'6','sn':'7','gn':'4','gold':'8','original':'9','fillwhite':'10','fillblack':'11','single':'12'}
    name='data_s1.xlsx';a=pd.read_excel(folder/name,sheet_name='clean',dtype=str).fillna('');d=base(a,5,'',2,prefix+name,'clean');mapped(d,a,'treatment_detail_code','cond_text',conds)
    d['intervention_active_code']=d['treatment_group_code']=np.where(d.treatment_detail_code.ne(''),'1','');d['gender_code']=gender(a.gender);d['age_years']=pd.to_numeric(a.age,errors='coerce').map(lambda x:'' if pd.isna(x) else str(x));d['satisfaction_code']=a.beliefs_satisfied;scale(d,'satisfaction',7);out.append(d)
    burger={'1':'1','2':'5','3':'6','4':'3','5':'3'}
    for n in (2,3,4,5):
        name='data_s5_anon.csv' if n==5 else f'data_s{n}.csv';a=pd.read_csv(folder/name,dtype=str,keep_default_na=False)
        if n!=5:
            # Qualtrics metadata rows are not observations.
            assert a.iloc[1].ResponseId.startswith('{');a=a.iloc[2:].reset_index(drop=True)
        d=base(a,5,'',2,prefix+name,'CSV');mapped(d,a,'treatment_detail_code','condition',conds);binary(d,a.condition.ne('control'),a.condition.ne('control'))
        if n!=5:
            copy(d,a,{'record_id':'ResponseId','date_time':'RecordedDate'});d['gender_code']=gender(a.Q42);d['age_years']=pd.to_numeric(a.Q44,errors='coerce').map(lambda x:'' if pd.isna(x) else str(x))
        if n in (2,3):
            cols=[c for c in a if c.startswith('protein_')];x=a[cols].replace('',np.nan).bfill(axis=1).iloc[:,0];d['food_choice_code']=x.map(burger if n==2 else {'2':'5','6':'6','7':'1','8':'3','9':'3'}).fillna('')
        if n==4:mapped(d,a,'food_choice_code','choice',{'1':'5','2':'1','3':'1','4':'3','5':'5','6':'3'})
        if n==5:
            copy(d,a,{'record_id':'subject'});d['food_choice_code']=a[['brgr_globe','brgr_control']].replace('',np.nan).bfill(axis=1).iloc[:,0].map(burger).fillna('');d['food_choice_2_code']=a[['stew_globe','stew_control']].replace('',np.nan).bfill(axis=1).iloc[:,0].map({'1':'1','2':'5','3':'2','4':'4','5':'3','6':'5'}).fillna('')
        d['satisfaction_code']=a['Q15' if n==2 else 'brgr_opinion' if n==5 else 'opinion_brgr'];scale(d,'satisfaction',7)
        if n>=3:d['hunger_value']=a.hunger;scale(d,'hunger',7)
        out.append(d)
    return pd.concat(out,ignore_index=True)

def reinders_portion(root):
    out=[]
    for i in range(1,5):
        name=f'APPETITE_Portioning meat & vegetables_Data Study {i}.csv';a=pd.read_csv(root.parent/'_converted_sav/100_reinders/APPETITE_Portioning meat & vegetables_Datasets'/name);d=base(a,21,528,2,'100_reinders/'+name,f'Study {i}');d['source_row']=str(i)+':'+d.source_row;d['study_phase_code']=str(i);treatment(d,a,'Conditie');mapped(d,a,'gender_code','Geslacht',{1:'2',2:'1',3:'3'});nums(d,a,{'record_id':['Uniek_nummer','Deelnemernummer','Nummer','Ppnr'][i-1],'age_years':'Leeftijd'})
        if i in (1,3):
            copy(d,a,{'date_time':'Datum'});nums(d,a,{'satisfaction_code':'Tevredenheid_hoofdgerecht','education_code':'Opleiding'});scale(d,'satisfaction',5)
        if i==1:
            nums(d,a,{'food_choice_detail_code':'Hoofdgerecht'});mapped(d,a,'food_choice_code','Hoofdgerecht',{11:'4',2:'7',3:'7',4:'7',5:'7',8:'7',9:'7',10:'7'});d['portion_quantity_g']=numeric_codes(a[['Vlees_geserveerd','Groente_geserveerd','Aardappel_geserveerd','Noodles_geserveerd','Puree_geserveerd','ANP_geserveerd','Salade_geserveerdpp','Friet_geserveerdpp']].sum(axis=1,min_count=1));d['consumption_g']=numeric_codes(a[[c for c in a if c.endswith('_consumptie')]].sum(axis=1,min_count=1))
        elif i==2:
            nums(d,a,{'food_choice_detail_code':'Soort_broodje','location_code':'Locatie'});mapped(d,a,'food_choice_code','Soort_broodje',{1:'4',2:'7',3:'7',4:'3',5:'7',6:'7'})
        elif i==3:
            d['portion_quantity_g']=numeric_codes(a[[c for c in a if c.startswith('Geserveerd_')]].sum(axis=1,min_count=1));d['consumption_g']=numeric_codes(a[['Consumptie_vleesvis','Consumptie_groente','Consumptie_starch','Consumptie_bijsalade','Consumptie_bijfriet','Consumptie_bijcaprese']].sum(axis=1,min_count=1))
        out.append(d)
    return pd.concat(out,ignore_index=True)

ADDITIONAL.update({5:stillman,21:reinders_portion})
