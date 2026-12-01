"""P03/04/08 diagnostics: fair support, rejection waterfall and unknown semantics."""
from .common import *
from .audit import error
import xarray as xr
import shutil
from scipy.interpolate import RegularGridInterpolator
def washtreet():
    source=ROOT/'pilot_v01/references/washtreet/5_VelocityResults';xx=np.loadtxt(source/'5.0_X(m).csv',delimiter=';').ravel();yy=np.loadtxt(source/'5.0_Y(m).csv',delimiter=';').ravel();rows=[];support=[];waterfall=[];qualified=[];comparisons=[]
    for test in [1,4]:
        vx=next(source.glob(f'5.{test}_*vx*'));vy=next(source.glob(f'5.{test}_*vy*'));ref=np.stack([np.loadtxt(vx,delimiter=';').T,np.loadtxt(vy,delimiter=';').T],-1)
        for roi in cfg()['washtreet']['rois']:
            name=f'washtreet_test{test}_{roi}';folder=OUT/'velocity_fields'/name/'deformation_piv';ds=xr.open_zarr(folder/'pairs.zarr');valid=ds.valid.values;alive=np.ones(valid.shape,bool)
            for flag in ['correlation_failed','snr_failed','displacement_search_failed','backward_query_outside','backward_residual_failed','sigma_failed','normalized_median_failed']:
                rejected=ds[flag].values;before=int(alive.sum());alive&=~rejected;waterfall.append(dict(sequence=name,reason=flag,raw_count=int(rejected.sum()),exclusive_rejected=before-int(alive.sum()),remaining=int(alive.sum()),denominator=int(alive.size),raw_motion_only=True))
            for reason in ['input_unavailable','non_water','insufficient_tracers','geometry_unavailable']:
                waterfall.append(dict(sequence=name,reason=reason,raw_count=0 if reason=='input_unavailable' else None,exclusive_rejected=None,remaining=None,denominator=int(alive.size),status='NO_MISSING_INPUT' if reason=='input_unavailable' else 'UNKNOWN_SEMANTIC_NOT_AUTOMATICALLY_CLASSIFIED'))
            xy=np.stack([ds.world_x.values,ds.world_y.values],-1);reference=RegularGridInterpolator((yy,xx),ref,bounds_error=False,fill_value=np.nan)(xy[...,::-1]);ad=xr.open_zarr(folder/'window_60s.zarr');p=ad.velocity.values[0];m=error(p,reference);rows.append(dict(test=test,roi=roi,method='deformation_piv',**m,reference_type='B_AUTHOR_VISUAL_MEAN',pairing='S3_EXACT_REFERENCE_WINDOW_UNANCHORED',same_physical_quantity=True,same_spatial_grid='source mean interpolated to native new grid',same_time_interval_confirmed=False,passes_relative_15pct=m['relative_vector_error'] is not None and m['relative_vector_error']<=.15))
            np.savez_compressed(OUT/'references'/f'{name}_v03_mean.npz',prediction=p,reference=reference,world_xy=xy,valid=np.isfinite(p).all(-1)&np.isfinite(reference).all(-1))
            # Re-evaluate all three methods on v0.2 grid in a common physical domain and60s support.
            legacy=xr.open_zarr(OLD/'velocity_fields'/name/'openpiv/window_60s.zarr');query=np.stack([legacy.world_y.values,legacy.world_x.values],-1);new=RegularGridInterpolator((ds.world_y.values[:,0],ds.world_x.values[0]),p,bounds_error=False,fill_value=np.nan)(query);truth=RegularGridInterpolator((yy,xx),ref,bounds_error=False,fill_value=np.nan)(query);methods={'v03_deformation':new,'v02_openpiv':legacy.velocity.values[0],'v02_farneback':xr.open_zarr(OLD/'velocity_fields'/name/'farneback/window_60s.zarr').velocity.values[0]};common=np.logical_and.reduce([np.isfinite(v).all(-1) for v in methods.values()])&np.isfinite(truth).all(-1)
            for method,pp in methods.items():
                for scope,mask in [('own_valid',np.isfinite(pp).all(-1)),('common_all_methods',common)]:comparisons.append(dict(test=test,roi=roi,method=method,scope=scope,**error(pp,truth,mask),reference_pairing='S3_UNANCHORED_EXACT_WINDOW',common_grid='v02 native64 grid, bilinear finite stencil for v03'))
            for length in cfg()['windows_s']:
                ag=xr.open_zarr(folder/f'window_{length:g}s.zarr');sf=ag.support_fraction.values;finite=np.isfinite(ag.velocity.values).all(-1);cov=float(finite.mean());minsf=float(sf[finite].min()) if finite.any() else None
                support.append(dict(sequence=name,window_s=length,fields=len(ag.time),actual_start_s=float(ag.t_start.values[0]),actual_end_s=float(ag.t_end.values[-1]),minimum_actual_window_s=float(np.min(ag.t_end.values-ag.t_start.values)),analysis_domain_coverage=cov,verified_water_coverage=None,valid_reference_support_coverage=float((finite&np.isfinite(reference).all(-1)).sum()/max(len(ag.time)*np.isfinite(reference).all(-1).sum(),1)),common_comparison_coverage=float(common.mean()),minimum_accepted_time_support_fraction=minsf,support_algorithm='unique interval union',source_frames=1500,unique_source_intervals=1499,measurement_intervals=len(ds.time),stride=int(ds.attrs['stride']),independent_frequency_hz=None))
                qualified.append(dict(sequence=name,method='deformation_piv',window_s=length,analysis_coverage=cov,support_threshold=.8,meets_support=bool(not finite.any() or minsf>=.8-1e-6),meets_core_50pct=cov>=.5,certification_level='V1',short_window_physically_certified=False,visual_trajectory_gate='BLOCKED',qualified_for='conditional research estimate with explicit unknown water/geometry; no certified short-time water velocity',minimum_reliable_window_s=None))
    table(OUT/'validation/washtreet_v03_mean_reference_metrics.csv',rows);table(OUT/'validation/piv_reproduction_comparison.csv',comparisons);table(OUT/'quality/velocity_rejection_waterfall.csv',waterfall);table(OUT/'validation/time_support_validation.csv',support);table(OUT/'validation/qualified_time_windows.csv',qualified)
    final=yaml.safe_load((OUT/'metadata/frozen_velocity_config.yaml').read_text(encoding='utf8'));table(OUT/'metadata/source_method_parameter_registry.csv',[dict(dataset='Naves2021',method='LSPIV/LSPIVb/LSPIVu/BIV',source_section='2.2.1-3',fft=True,passes=2,window_halved=True,overlap=.5,sigma=4,median_epsilon=.15,median_threshold=3,replace_missing=False,source_2019_archive_equals2021_method=False)])
    dump(OUT/'validation/source_method_reproduction_report.json',dict(status='PASS_LIMITED',reproduction='SOURCE_INSPIRED_REPRODUCTION',actual_deformation=True,matlab='installed but actual license checkout failure; PIVlab not available',source_filters='preprocessed source TIFF inherited, not re-executed rawSLB/binary; original2020 paper givesSLB25%seeded/10%unseeded,IA128/64/32,temporal2D+spatialmedian; different from2021two-pass variants',source_mean_exact_reproduction=False,chosen=final['chosen'],mean_comparisons=rows,not_replaced_missing=True,full_time_production=True))
    dump(OUT/'validation/time_resolved_product_acceptance.json',dict(status='PASS_LIMITED_V1_CANDIDATES; G5_BLOCKED',minimum_reliable_short_window_s=None,actual_support_s=59.96,support_threshold=.8,human_reviewed_trajectories=0,author_mean_only_cannot_validate_instantaneous=True,records=len(qualified),exact_mean_window_unanchored=True))
def quality():
    rows=[]
    for p in sorted((OUT/'references').glob('bodart_fair_*_*.npz')):
        if p.stem.endswith('_1s'):continue
        z=np.load(p);pred=z['prediction'];ref=z['reference'];q=z['quality'];ends=z['t_end'];starts=z['t_start'];finite=np.isfinite(pred).all(-1)&np.isfinite(ref).all(-1)&np.isfinite(q);dev=starts<2;test=starts>=2;err=np.linalg.norm(pred-ref,axis=-1);bad=err*(ends-starts)[:,None]/float(z['scale_m_px'])>=1;higher=p.stem.endswith('_ncc');thresholds=np.unique(np.nanquantile(q[finite&dev[:,None]],np.linspace(0,1,21))) if (finite&dev[:,None]).any() else []
        devrows=[]
        for threshold in thresholds:
            accepted=finite&((q>=threshold) if higher else (q<=threshold));dm=accepted&dev[:,None];tm=accepted&test[:,None];dc=float(dm.sum()/max((finite&dev[:,None]).sum(),1));risk=float(bad[dm].mean()) if dm.any() else None
            result=dict(product=p.stem,threshold=float(threshold),development_coverage=dc,development_risk=risk,test_coverage=float(tm.sum()/max(np.broadcast_to(test[:,None],finite.shape).sum(),1)),test_risk=float(bad[tm].mean()) if tm.any() else None,test_epe=float(err[tm].mean()) if tm.any() else None,test_n=int(tm.sum()),selection='historical regression; dev risk<=.1, maximize development coverage');rows.append(result);devrows.append(result)
        acceptable=[r for r in devrows if r['development_risk'] is not None and r['development_risk']<=.1 and r['development_coverage']>=.1]
        selected=max(acceptable,key=lambda r:r['development_coverage'])['threshold'] if acceptable else None
        for row in devrows:row['selected_on_development']=selected is not None and row['threshold']==selected
    table(OUT/'quality/quality_risk_coverage.csv',rows)
    real=[]
    for name in ['tiber','bradano','noce']:
        p=OUT/f'validation/perks_{name}_validation.csv'
        if p.exists():
            df=pd.read_csv(p)
            if 'primary' in df:
                for r in df[df.primary].to_dict('records'):real.append(dict(**r,quality_interpretation='actual point/regional aggregate error, not per-vector probability calibration',city_shallow_water=False,probability_calibrated=False))
    table(OUT/'quality/real_domain_quality_validation.csv',real)
    # Reuse actual unchanged original-image proxies; do not claim new finer support.
    source=OLD/'uncertainty/image_features.zarr';dest=OUT/'quality/inherited_source_image_features.zarr'
    if source.exists() and not dest.exists():shutil.copytree(source,dest)
    for name in ['image_feature_tracking_consistency.csv','static_background_residual_motion.csv','quality_feature_dictionary.yaml']:
        src=OLD/'uncertainty'/name
        if src.exists():shutil.copy2(src,OUT/'quality'/('inherited_'+name))
    qcstore=OUT/'quality/native_vector_qc.zarr'
    for path in sorted((OUT/'velocity_fields').glob('washtreet*/*/pairs.zarr')):
        ds=xr.open_zarr(path);dims=('time','row','col');flag=np.zeros(ds.valid.shape,dtype='u2');names=['correlation_failed','snr_failed','displacement_search_failed','backward_query_outside','backward_residual_failed','sigma_failed','normalized_median_failed']
        for bit,key in enumerate(names):flag |= ds[key].values.astype('u2')<<bit
        flag|=np.uint16(1<<7);flag|=np.uint16(1<<8)
        q=xr.Dataset({'qc_flag':(dims,flag)},coords={k:ds.coords[k] for k in dims});q.attrs=dict(bit_meanings={str(i):k for i,k in enumerate(names+['geometry_not_certified','water_material_identity_unknown'])},motion_valid_distinct_from_metric_eligible=True,source_product=path.relative_to(OUT).as_posix());q.to_zarr(qcstore,group=path.parents[1].name,mode='a',zarr_format=2)
    dump(OUT/'quality/appearance_proxy_reuse.json',dict(status='READ_ONLY_SOURCE_FEATURE_REUSE',source='v02 actual3000-source-frame photometry and360trackingprobes',source_sha256=sha(OLD/'uncertainty/image_feature_tracking_consistency.csv'),spatial_support='source64px feature windows; not24px PIV IA; no false finer photometric resolution',static='v02 actual5raw-curb track intervals; not transferred as water-geometry evidence',not_human_material_trajectories=True,no_real_error_probability_calibration=True))
    dictionary={'encoding':{'unknown':-1,'rejected':0,'accepted_within_stated_scope':1},'in_analysis_domain':'rectangular processing domain only','projection_finite':'finite coordinate transform, not accuracy','water_mask_verified':'independent water label; -1 until verified','geometry_certified':'independent geometry scope passed, not ROI finite','motion_valid':'algorithm image-pattern QC only','metric_velocity_eligible':'certified geometry AND verified water AND accepted material motion','reference_comparable':'known support and physically same quantity; unknown distinct','temporal_support_valid':'unique valid interval union / actual window >=.8','observation_valid':'requires all physical prerequisites, unknown propagates','interpolation_mask':'0 native; explicit inference in reconstruction','uncertainty':'quality proxies/sensitivity only; no95%CI','topology':'no certified urban connectivity; Liège source wall-bound single street only'}
    (OUT/'metadata/final_observability_dictionary.yaml').write_text(yaml.safe_dump(dictionary,allow_unicode=True),encoding='utf8');dump(OUT/'uncertainty/geometry_and_motion_uncertainty.json',dict(geometry='rawWASHTREET9.308px,Liège3.376px; uncertified',water='UNKNOWN on background-subtracted mosaics; rectangles cannot verify water or walls',source_scale='conditional inherited1mm/px forW-A',motion='separate peak,SNR,FBoutside,FBresidual,4sigma,NMT flags; automatic features not verified particles',real_calibration='Perks aggregate comparisons do not calibrate city instantaneous vectors',confidence_interval=False))
def run():washtreet();quality()
if __name__=='__main__':run()
