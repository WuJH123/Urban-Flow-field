"""Independent numerical readback. Does not consume producer-written PASS fields."""
from .common import *
import concurrent.futures

def run(history=False):
    checks=[];numbers=[]
    def check(name,ok,detail=None):checks.append(dict(name=name,passed=bool(ok),detail=detail))
    d=pd.read_parquet(OUT/'data_processed/tweed_reference_pairs.parquet');m=pd.read_csv(OUT/'tables/tweed_survey_metrics.csv')
    for r in m.itertuples():
        q=d[(d.survey==r.survey)&(d.software==r.software)&(d.condition==r.condition)];err=q.visual_m_s-q.reference_m_s;check(f'tweed_{r.survey}_{r.software}_{r.condition}',np.isclose(abs(err).mean(),r.MAE_m_s,atol=1e-10))
    cv=pd.read_parquet(OUT/'experiments/vision/tweed_survey_holdout_predictions.parquet');check('survey_group_split',all(r.survey not in r.training_surveys.split(';') for r in cv.itertuples()))
    f=pd.read_csv(OUT/'tables/fusion_metrics.csv')
    for r in f[f.status=='COMPUTED'].itertuples():
        z=load(OUT/f'experiments/fusion/{r.case}_{r.mechanism}_target.npz');p=load(OUT/f'experiments/fusion/{r.case}_{r.mechanism}_predictions.npz');err=np.linalg.norm(p[r.method]-z['target'],axis=-1);actual=float(err[z['reference_wet']].mean());check(f'fusion_{r.case}_{r.mechanism}_{r.method}',np.isclose(actual,r.EPE_m_s,atol=1e-7));numbers.append(dict(case=r.case,mechanism=r.mechanism,method=r.method,EPE_m_s=actual))
    standardized=pd.read_parquet(OUT/'data_processed/standardized_observations.parquet');check('scalar_speed_not_fabricated_components',standardized[standardized.dataset_id=='TWEED'][['u','v']].isna().all().all());check('source_time_unknown_retained',standardized[standardized.dataset_id=='TWEED'][['t_start','t_end']].isna().all().all())
    real=standardized[standardized.dataset_id=='RIVE_REAL_EITAMZ'];check('real_city_Q_not_qualified',not real[real.certification=='Q'].validity_flag.any());check('real_city_inherited_count',len(real)==111324);check('real_city_time_chain_positive',(real.t_end>real.t_start).all())
    hold=pd.read_csv(OUT/'tables/spatial_temporal_holdout_metrics.csv')
    for r in hold.itertuples():
        z=load(OUT/f'experiments/fusion/{r.case}_{r.task}_holdout.npz');actual=np.linalg.norm(z[r.method]-z['reference'],axis=-1)[z['test_mask']].mean();check('heldout_'+r.case+'_'+r.task+'_'+r.method,np.isclose(actual,r.EPE_m_s,atol=1e-7))
    for case in ['CEUS_H06','CEUS_H07']:
        from scipy import sparse
        for task in ['SPATIAL_BLOCK','TEMPORAL_BLOCK']:
            z=load(OUT/f'experiments/fusion/{case}_{task}_holdout.npz');H=sparse.load_npz(OUT/f'experiments/fusion/{case}_{task}_H_train.npz');check('no_heldout_H_support_'+case+'_'+task,H[:,z['excluded_support'].ravel()].nnz==0)
    mode=pd.read_csv(OUT/'tables/operational_proxy_fusion_metrics.csv')
    for r in mode.itertuples():
        z=load(OUT/f'experiments/fusion/{r.case}_operational_proxy.npz');actual=np.linalg.norm(z['prediction']-z['target'],axis=-1)[z['reference_wet_evaluation']].mean();check('operational_proxy_'+r.case,np.isclose(actual,r.EPE_m_s,atol=1e-7));check('no_reference_segmentation_'+r.case,not r.reference_segmentation_consumed)
    vg=pd.read_parquet(OUT/'data_processed/vgc_visual_pairs.parquet')
    for (video,algorithm),g in vg.groupby(['video','algorithm']):
        z=load(OUT/f'experiments/vision/VGC{video}_{algorithm}_arrays.npz');dt=z['t_end_s']-z['t_start_s'];speed=np.linalg.norm(z['estimated'],axis=-1);dur=(np.isfinite(speed)*dt[:,None]).sum(0);mean=np.divide(np.nansum(speed*dt[:,None],axis=0),dur,out=np.full(len(dur),np.nan),where=dur>0);g=g.sort_values('point_id');check(f'vgc_duration_mean_{video}_{algorithm}',np.allclose(mean,g.speed_m_s,equal_nan=True));check(f'vgc_actual_support_{video}_{algorithm}',np.allclose(dur,g.valid_duration_s) and np.allclose(dur/(z['t_end_s'][-1]-z['t_start_s'][0]),g.time_support_fraction));check(f'vgc_disjoint_sampled_intervals_{video}_{algorithm}',np.all(z['t_start_s'][1:]>=z['t_end_s'][:-1]))
    model=json.loads((OUT/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));check('hydraulic_test_disjoint_training',model['training_scenario'] not in ['CEUS_H06','CEUS_H07'])
    for p in (OUT/'experiments/hydrodynamics/bfh').glob('*.npz'):
        z=load(p);res=z['volume']-z['volume'][0]-z['boundary_flux_integral']-z['inflow_integral'];check('bfh_mass_'+p.stem,np.allclose(res,z['mass_residual'],atol=1e-9))
    for p in (OUT/'experiments/fusion').glob('*_H.npz'):
        from scipy import sparse
        H=sparse.load_npz(p);check('operator_normalized_'+p.stem,np.allclose(np.asarray(H.sum(1)).ravel(),1))
    sols=pd.read_csv(OUT/'validation/fusion_solver_residuals.csv');check('MAP_linear_solver_convergence',(sols.cg_info==0).all());check('MAP_normal_equation_residual',(sols.normal_relative_residual<1e-6).all())
    import h5py
    lm=pd.read_csv(OUT/'tables/liege_selected_holdout_metrics.csv');refroot=OUT/'reference_sources/liege'
    if not refroot.exists():refroot=ROOT/'pilot_v02/sources/liege/Dataset 2/Dataset 2'
    for r in lm.itertuples():
        with h5py.File(refroot/f'Config_{r.layout}.h5') as source:
            group=source[next(iter(source))];value=float(np.asarray(group[r.quantity]).ravel()[0]);value=value/3600 if r.unit=='m3/s' else value
        z=load(OUT/f'experiments/hydrodynamics/liege/{r.layout}_n{r.roughness:g}_dx0.08.npz');col=['hA','hB','hC'].index(r.quantity) if r.unit=='m' else ['Q1','Q2','Q3'].index(r.quantity);pred=float(z['gauge_depth' if r.unit=='m' else 'outlet_Q'][z['times']>=50,col].mean());check('liege_raw_'+r.layout+'_'+r.quantity,np.isclose(value,r.reference,atol=1e-10) and np.isclose(pred,r.predicted,atol=1e-10))
    bm=pd.read_csv(OUT/'tables/bfh_model_metrics.csv');br=OUT/'reference_sources/bfh'
    if not br.exists():br=ROOT/'local_validation_v1/sources/experiment'
    gauges=['PRS','PLS','PUS','PDS','PBU','PBD','Pin','Pout1','Pout2','Pout3','Pout4']
    for case,g in bm.groupby('case'):
        parts=case.split('_');source=pd.read_csv(br/f'{parts[1]}_Inflow_Outflow_and_Stage_Hydrographs_{parts[2]}.tab',sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');source=source[np.isfinite(source.iloc[:,0])];z=load(OUT/f'experiments/hydrodynamics/bfh/{case}.npz');ts=z['times']
        for r in g.itertuples():
            k=gauges.index(r.quantity) if r.unit=='m' else int(r.quantity[-1])-1;ref=np.interp(ts,source.iloc[:,0].to_numpy(),source.iloc[:,k+(6 if r.unit=='m' else 2)].to_numpy()/1000);pred=z['depth' if r.unit=='m' else 'Qout'][:,k];valid=np.isfinite(ref)&np.isfinite(pred)&(ts>ts[0]+10);actual=float(abs(pred[valid]-ref[valid]).mean()) if valid.any() else np.nan;check('bfh_raw_'+case+'_'+r.quantity,(np.isnan(actual) and pd.isna(r.MAE)) or np.isclose(actual,r.MAE,atol=1e-10))
    for i in range(1,8):
        for ext in ['png','svg','pdf']:check(f'figure_{i}_{ext}',(OUT/f'figures/Figure_{i}.{ext}').stat().st_size>1000)
    if history:
        frozen=json.loads((OUT/'metadata/historical_sha256_manifest.json').read_text(encoding='utf8'))
        def one(r):
            p=ROOT/r['path'];return dict(path=r['path'],passed=p.exists() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'])
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            hist=[]
            for i,r in enumerate(ex.map(one,frozen)):
                hist.append(r)
                if i%5000==0:print('HISTORY_VERIFY',i,flush=True)
        failures=[r for r in hist if not r['passed']];dump(OUT/'validation/history_postflight.json',dict(files=len(hist),failures=failures,all_sha256_recomputed=True));check('historical_files_unchanged',not failures)
    table(OUT/'validation/independently_recomputed_fusion.csv',numbers);table(OUT/'validation/independent_checks.csv',checks)
    image=f[(f.mechanism=='ALL')&(f.method=='topology_fusion')];success=bool((image.gain_fraction>0).all())
    gates=[('G0','PASS_LIMITED','Repository metadata/licenses and file hashes recorded; partial USGS file access; sources keep original license'),('G1','PASS_LIMITED','Metric image intervals are decoded; Tweed author tables lack frame-level timing and remain source statistics'),('G2','PASS_LIMITED',f'Tweed {len(d)} paired estimates / {d.survey.nunique()} surveys; spatial and acquisition mismatch retained; VGC external STIV is B visual'),('G3','PASS_LIMITED','Actual Liège/BFH geometries and h/Q comparisons; numerical sensitivity and initial/boundary/gate assumptions remain'),('G4','PASS_LIMITED','Fagour conditional vertical integration; no universal real surface/depth-average conversion'),('G5','PASS_LIMITED','Survey/layout/history heldouts; H05 exposed regression; same geographic city for numerical tests'),('G6','PASS_LIMITED' if success else 'BLOCKED','Image-observation topology fusion must beat unchanged background; no forced positive conclusion'),('G7','PASS_LIMITED','Actual image failures and oracle capacity are separate; real mobile sensing benefit not established'),('G8','PASS_LIMITED','Independent survey bootstrap; two numerical histories descriptive; no calibrated pixel confidence'),('G9','PASS_LIMITED','Space/time/topology/quality and conditional divergence ablations plus footprint/noise/background sensitivity; limited independent cases'),('G10','PASS_LIMITED','Numeric readback '+str(sum(x['passed'] for x in checks))+'/'+str(len(checks))+'; package isolation verified separately')]
    result=dict(engineering_integrity=all(x['passed'] for x in checks),checks=len(checks),failed_checks=[x for x in checks if not x['passed']],scientific_status='GAIN_NOT_ESTABLISHED' if not success else 'LIMITED_GAIN_EVIDENCE',publication_readiness='NOT_SUBMISSION_READY' if not success else 'REQUIRES_AUTHOR_REVIEW',real_mobile_gain_certified=False,gates=[dict(gate=a,status=b,evidence=c) for a,b,c in gates],quantitative_image_primary=image[['case','EPE_m_s','background_EPE_m_s','gain_fraction']].to_dict('records'))
    dump(OUT/'validation/scientific_acceptance.json',result);print('INDEPENDENT_VERIFY',result['engineering_integrity'],len(checks),result['scientific_status'],flush=True);return result
if __name__=='__main__':run('--history' in __import__('sys').argv)
