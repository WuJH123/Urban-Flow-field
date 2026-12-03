"""Source-table validation; sampling units are surveys, never individual pixels."""
from .common import *
import zipfile,xml.etree.ElementTree as ET

def metrics(y,r):
    y=np.asarray(y,float);r=np.asarray(r,float);m=np.isfinite(y)&np.isfinite(r);d=y[m]-r[m]
    return dict(n=int(m.sum()),bias_m_s=float(d.mean()) if len(d) else None,MAE_m_s=float(abs(d).mean()) if len(d) else None,RMSE_m_s=float(np.sqrt(np.mean(d*d))) if len(d) else None)

def tweed():
    root=DATA/'River_Tweed'; pairs=[];inventory=[];raw=[];widths=[]
    for survey in ['I','II','III','IV','V']:
        p=root/f'Survey_{survey}_1TO1_VELOCITIES.csv';d=pd.read_csv(p)
        for i,row in d.iterrows():
            for col in ['Oblique_height','Oblique_Floor','Nadir_Scale']:
                val=pd.to_numeric(row.get(col),errors='coerce')
                if pd.notna(val) and pd.notna(row.Current_meter):pairs.append(dict(dataset_id='TWEED',survey=survey,source_row=int(i),software=row.Software,condition=col.lower(),width_m=row.Width_m,visual_m_s=val,reference_m_s=row.Current_meter,reference_id=f'TWEED_{survey}_width{row.Width_m}',reference_type='A_NEAR_SURFACE_CURRENT_METER',pairing_level='author_assumed_cross_section_width; recordings_within_10min',instrument_depth='within_0.05m_of_free_surface',source_file=str(p.relative_to(ROOT)),source_sha256=sha(p),velocity_type='surface_visual_vs_near_surface_meter',synchronous=False))
        for kind in ['1TO1_VELOCITIES','ALL_VELOCITIES','VELOCITIES_WIDTHS']:
            p=root/f'Survey_{survey}_{kind}.csv';d=pd.read_csv(p);inventory.append(dict(survey=survey,kind=kind,rows=len(d),bytes=p.stat().st_size,sha256=sha(p),file=str(p.relative_to(ROOT))))
            if kind=='ALL_VELOCITIES':
                if 'Velocity' in d:
                    long=d.rename(columns={'Software':'software','Velocity':'velocity_m_s','Condition':'condition'})
                else:long=d.melt(id_vars='Software',var_name='condition',value_name='velocity_m_s').rename(columns={'Software':'software'})
                for keys,g in long.groupby(['software','condition']):
                    a=pd.to_numeric(g.velocity_m_s,errors='coerce').dropna();raw.append(dict(survey=survey,software=keys[0],condition=keys[1],n=len(a),negative_fraction=float((a<0).mean()),above_source_filter_1_25_fraction=float((a>1.25).mean()),p05=a.quantile(.05),median=a.median(),p95=a.quantile(.95)))
            if kind=='VELOCITIES_WIDTHS':
                d.columns=d.columns.str.strip().str.lower()
                for keys,g in d.groupby(['software','condition']):
                    a=pd.to_numeric(g.v_velocity_ms,errors='coerce');widths.append(dict(survey=survey,software=keys[0],condition=keys[1],n=len(g),width_min_m=g.x_width_m.min(),width_max_m=g.x_width_m.max(),speed_median_m_s=a.median()))
    q=table(OUT/'data_processed/tweed_reference_pairs.parquet',pairs)
    table(OUT/'data_registry/tweed_inventory.csv',inventory);table(OUT/'tables/tweed_raw_distribution.csv',raw);table(OUT/'tables/tweed_width_support.csv',widths)
    rows=[]
    for keys,g in q.groupby(['survey','software','condition']):rows.append(dict(survey=keys[0],software=keys[1],condition=keys[2],**metrics(g.visual_m_s,g.reference_m_s)))
    summary=table(OUT/'tables/tweed_survey_metrics.csv',rows)
    # Leave-one-survey-out scalar bias correction: all other surveys only.
    cv=[]
    for keys,g in q.groupby(['survey','software','condition']):
        train=q[(q.survey!=keys[0])&(q.software==keys[1])&(q.condition==keys[2])];bias=float((train.visual_m_s-train.reference_m_s).median())
        for _,r in g.iterrows():cv.append(dict(survey=keys[0],software=keys[1],condition=keys[2],source_row=r.source_row,reference_id=r.reference_id,reference_m_s=r.reference_m_s,raw_m_s=r.visual_m_s,predicted_m_s=r.visual_m_s-bias,training_surveys=';'.join(sorted(train.survey.unique())),training_bias_m_s=bias))
    cv=table(OUT/'experiments/vision/tweed_survey_holdout_predictions.parquet',cv)
    cross=[]
    for keys,g in cv.groupby(['survey','software','condition']):cross.append(dict(survey=keys[0],software=keys[1],condition=keys[2],**metrics(g.predicted_m_s,g.reference_m_s)))
    table(OUT/'tables/tweed_survey_holdout_metrics.csv',cross)
    dup=root/'Survey_IV_1TO1_VELOCITIES1.csv'
    dump(OUT/'validation/tweed_reference_audit.json',dict(status='PASS_LIMITED',surveys=5,paired_visual_records=len(q),unique_meter_positions=len(q[['survey','reference_id']].drop_duplicates()),duplicate_IV_identical=sha(dup)==sha(root/'Survey_IV_1TO1_VELOCITIES.csv'),support_document='supporting_docs/supporting-documents/data_summary.docx',source_filter='WIDTHS remove negative and >1.25m/s; ALL retains unfiltered values',reference_limits=['current meter within 5cm, not exact surface','videos within 10 minutes; not synchronous frame truth','author assumes width correspondence; spatial support uncertain','raw software outputs correlated within survey'],independence_unit='survey',correction='LOS survey bias, no held-out survey in fit'))
    print('TWEED',len(q),'pairs',len(summary),'groups',flush=True)

def fagour():
    rows=[];measurements=[]
    for i in range(1,6):
        p=DATA/'fagour'/f'Velocity_distribution_S{i}.tab';d=pd.read_csv(p,sep=None,engine='python');d.columns=d.columns.str.strip();d['h(m)']=d['h(m)'].ffill()
        for y,g in d.groupby('y(m)'):
            g=g.sort_values('z(m)');z=g['z(m)'].to_numpy();u=g['U(m)'].to_numpy();h=float(g['h(m)'].iloc[0]);top=float(u[-1]);slope=(u[-1]-u[-2])/(z[-1]-z[-2]);surface_linear=top+slope*(h-z[-1]);means=[]
            for surface in [top,surface_linear]:means.append(float(np.trapezoid(np.r_[0,u,surface],np.r_[0,z,h])/h))
            rows.append(dict(section=f'S{i}',transverse_y_m=y,depth_m=h,n_levels=len(z),top_z_over_h=z[-1]/h,top_measured_m_s=top,surface_extrapolated_m_s=surface_linear,depth_average_constant_top_m_s=means[0],depth_average_linear_top_m_s=means[1],alpha_constant=top/means[0] if abs(means[0])>1e-6 else None,alpha_linear=surface_linear/means[1] if abs(means[1])>1e-6 else None,definition='conditional top extrapolation / trapezoidal vertical integral with no-slip bed',not_direct_surface_measurement=True,source_sha256=sha(p)))
            for a,b in zip(z,u):measurements.append(dict(section=f'S{i}',y_m=y,z_m=a,u_m_s=b,h_m=h))
    r=table(OUT/'tables/fagour_profile_alpha.csv',rows);table(OUT/'data_processed/fagour_profiles.parquet',measurements)
    dump(OUT/'validation/surface_depth_relation.json',dict(status='PASS_LIMITED',profiles=len(r),sections=5,alpha_median=r.alpha_constant.median(),alpha_p05=r.alpha_constant.quantile(.05),alpha_p95=r.alpha_constant.quantile(.95),limits=['measured U header says U(m), source readme describes velocity','steady profiles only','bed-to-first-level and top extrapolation assumptions','not transferable universal conversion; no exact free-surface measurement','no alpha=1 for real city validation']))
    print('FAGOUR',len(r),'profiles',flush=True)

def vgc_extract():
    z=zipfile.ZipFile(DATA/'vgc2020/VGC2020 (dataset).zip');base=DATA/'vgc2020/extracted';base.mkdir(exist_ok=True)
    for n in z.namelist():
        target=(base/n).resolve()
        if not target.is_relative_to(base.resolve()):raise ValueError('Unsafe archive path')
        if not n.endswith('/') and not target.exists():z.extract(n,base)
    with (OUT/'logs/vgc_document_text.txt').open('w',encoding='utf8') as f:
        for p in base.rglob('*'):
            if p.suffix.lower() in ['.txt','.csv']:f.write('\nFILE '+str(p)+'\n'+p.read_text(encoding='utf8',errors='replace')[:6000])
            if p.suffix.lower()=='.docx':
                rt=ET.fromstring(zipfile.ZipFile(p).read('word/document.xml'));f.write('\nDOCX '+str(p)+'\n'+'\n'.join(''.join(t.itertext()) for t in rt.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p')))

def run():
    init();tweed();fagour();vgc_extract()
if __name__=='__main__':run()
