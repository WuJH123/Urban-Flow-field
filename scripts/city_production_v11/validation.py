"""Measured diagnostics and explicit non-identifiability, not invented precision."""
from .common import *
from .image_math import homography_points
import xarray as xr
from scipy.spatial import cKDTree
from shapely.geometry import box
from shapely.ops import unary_union
import zipfile

def geometry_sensitivity():
    data=json.loads((OUT/'validation/field_geometry_diagnostics.json').read_text(encoding='utf8'));rows=[]
    for project,g in data.items():
        source=xr.open_zarr(OUT/'references/source_verified_velocity.zarr',group=project);xy=source.world_xy.values;P=np.array(g['projection']);height=g['water_plane_m'];plane=np.c_[P[:,0],P[:,1],P[:,2]*height+P[:,3]];pixels=homography_points(xy,plane);inv=np.linalg.inv(plane);origin=homography_points(pixels,inv);jx=homography_points(pixels+[1,0],inv)-origin;jy=homography_points(pixels+[0,1],inv)-origin;J=np.stack([jx,jy],axis=2);sing=np.linalg.svd(J,compute_uv=False);fullfit=g['full_control_RMSE_px'];held=g['historical_leaveout_RMSE_px']
        for dz in [-.1,-.05,0,.05,.1]:
            pert=np.c_[P[:,0],P[:,1],P[:,2]*(height+dz)+P[:,3]];iv=np.linalg.inv(pert);o=homography_points(pixels,iv);a=homography_points(pixels+[1,0],iv)-o;b=homography_points(pixels+[0,1],iv)-o;D=np.stack([a,b],axis=2);shift=np.linalg.norm(o-origin,axis=1);delta=np.linalg.norm(D-J,axis=(1,2))/np.maximum(np.linalg.norm(J,axis=(1,2)),1e-12);rows.append(dict(project_id=project,water_plane_perturbation_m=dz,control_fullfit_RMSE_px=fullfit,historical_holdout_RMSE_px=held,median_position_difference_m=float(np.median(shift)),median_local_scale_tensor_fraction=float(np.median(delta)),p95_scale_tensor_fraction=float(np.quantile(delta,.95)),median_min_singular_value_m_px=float(np.median(sing[:,1])),median_max_singular_value_m_px=float(np.median(sing[:,0])),median_velocity_change_for_1px_30Hz_m_s=float(np.median(np.linalg.norm(D-J,axis=(1,2)))*30),physical_distance_independent_validation='UNAVAILABLE',uncertainty_status='ASSUMPTION_SENSITIVITY_NOT_MEASURED_UNCERTAINTY',pixel_residual_is_displacement_error=False))
    table(OUT/'validation/geometry_uncertainty_budget.csv',rows)

def field_diagnostics():
    videos=pd.read_csv(OUT/'field/full_video_registry.csv');products=pd.read_csv(OUT/'validation/field_full_video_products.csv');counts=[];stats=[];temporal=[];rejection=[]
    for p in videos.video_id:
        for branch in ['A_AUTHOR_INHERITED','B_NEW_DLT_CONDITIONAL']:
            ds=xr.open_zarr(OUT/'field/field_full_metric_velocity.zarr',group=f'{p}/{branch}');v=ds.velocity.values;valid=np.isfinite(v).all(2);speed=np.linalg.norm(v,axis=2);counts.append(dict(project_id=p,branch=branch,valid_intervals=int(valid.sum()),analysis_domain_coverage=float(valid.mean()),verified_water_coverage=None,common_reference_coverage=None,time_support_s=float(np.diff(np.r_[ds.t_start.values,ds.t_end.values[-1]])[valid.any(1)].sum()),maximum_speed_m_s=float(np.nanmax(speed)) if valid.any() else None,physical_uncertainty='UNKNOWN',certification='V1' if valid.any() and branch=='A_AUTHOR_INHERITED' else 'Q',source_mean_visual_comparison='validation/field_source_comparison.csv',not_independent_instrument=True));stats.append(dict(project_id=p,street_id=p.split('_')[0],branch=branch,nominal_filename_clock=int(videos.loc[videos.video_id==p,'nominal_filename_clock'].iloc[0]),utc=None,valid_vector_intervals=int(valid.sum()),median_speed_m_s=float(np.nanmedian(speed)) if valid.any() else None,p95_speed_m_s=float(np.nanquantile(speed,.95)) if valid.any() else None,statistic_scope='all accepted vector intervals, not area-weighted full street velocity',clock_uncertainty_s=None))
            for w in config()['field']['windows_s']:
                z=xr.open_zarr(OUT/'field/field_full_time_resolved.zarr',group=f'{p}/{branch}/window_{w}s');fraction=z.time_support_fraction.values;sv=z.velocity.values;finite=np.isfinite(sv).all(2)
                for q in [0,.5,.7,.8,.9]:temporal.append(dict(project_id=p,branch=branch,nominal_window_s=w,support_filter=q,retained_nodes_windows=int((finite&(fraction>=q)).sum()),analysis_nodes_windows=int(finite.size),retained_fraction=float((finite&(fraction>=q)).mean()),mean_interpretation='conditional on observed intervals; missingness may be flow dependent',filter_selected_from_reference=False))
                # No made-up effective independent N for irregular, missing, nonstationary samples.
                d=z[['t_start','t_end','valid_count','maximum_missing_gap_s','valid_duration_s','time_support_fraction']].copy();d['effective_sample_size']=xr.full_like(d.valid_count,np.nan,dtype=float);d.attrs.update(effective_sample_size_status='UNKNOWN: irregular informative missingness, no verified stationarity',mean_random_uncertainty='UNKNOWN',missingness_bias_risk='POSSIBLE_NON_RANDOM',temporal_resolution_status='conditional sample statistic over stated support');d.to_zarr(OUT/'quality/temporal_uncertainty.zarr',group=f'{p}/{branch}/{w}s',mode='a',zarr_format=2)
        q=xr.open_zarr(OUT/'quality/field_geometry_quality.zarr',group=p)
        for name in ['new_mapping_unavailable','endpoint_outside_source_analysis_support','spatial_interpolation_unavailable']:rejection.append(dict(project_id=p,reason=name,count=int(q[name].values.sum()),mutually_exclusive=False,interpretation='overlapping diagnostic flags, counts must not be added as an exclusive waterfall'))
    table(OUT/'validation/field_technical_validation.csv',counts);table(OUT/'validation/street_event_velocity_statistics.csv',stats);table(OUT/'validation/temporal_support_sensitivity.csv',temporal);table(OUT/'quality/velocity_rejection_counts.csv',rejection)
    # Exact unions of actual source IA supports, never a nearest-neighbour fraction called area.
    supports=[]
    for p in videos.video_id:
        d=xr.open_zarr(OUT/'references/source_verified_velocity.zarr',group=p);xy=d.world_xy.values;gsd=float(d.attrs['scale_m_px'])
        with zipfile.ZipFile(OLD/'sources/field'/(p+'.lspiv.zip')) as z:
            lines=z.read('outputs.dir/PIV_param.dat').decode().splitlines();text='\n'.join(lines)
        # Grid cell footprint is declared separately: IA semantics require source window record.
        step=float(np.min(cKDTree(xy).query(xy,k=2)[0][:,1]));union=unary_union([box(x-step/2,y-step/2,x+step/2,y+step/2) for x,y in xy]);supports.append((p,xy,union,step))
    pairs=[]
    for i,(a,x,pa,sa) in enumerate(supports):
        for b,y,pb,sb in supports[i+1:]:
            if a.split('_')[0]!=b.split('_')[0]:continue
            inter=pa.intersection(pb).area;di,ji=cKDTree(y).query(x);dj,jj=cKDTree(x).query(y);ids=np.arange(len(x));mutual=(jj[ji]==ids)&(di<=min(sa,sb)/2);pairs.append(dict(first=a,second=b,local_grid_intersection_area_m2=inter,local_grid_union_area_m2=pa.union(pb).area,intersection_over_union=inter/max(pa.union(pb).area,1e-12),unique_mutual_pairs=int(mutual.sum()),matching_radius_m=min(sa,sb)/2,domain_definition='declared local grid-cell supports, not true water polygon or exact IA footprint',coordinate_compatibility='same published street-local system assumed; no EPSG transform or surveyed cross-video registration',time_relation='discrete nominal filename clocks, uncertainty UNKNOWN; not simultaneous dense GT'))
    table(OUT/'spatial/local_support_overlap.csv',pairs);table(OUT/'field/event_timeline.parquet',stats)

def motion_diagnostics():
    reg=pd.read_parquet(OUT/'motion/video_registry.parquet');risk=[];budget=[]
    for row in reg.to_dict('records'):
        folder=OUT/'motion'/row['clip_id'];r=load(folder/'reference.npz');e=load(folder/'image_estimates.npz');v=load(folder/'evaluation_arrays.npz');good=v['reference_valid']&np.isfinite(v['AUTO_MAP_POSE']).all(2);errors=np.linalg.norm(v['AUTO_MAP_POSE']-v['reference_velocity'],axis=2)
        for q in [0,.4,.5,.6,.7,.8,.9]:
            keep=good&(e['correlation']>=q);risk.append(dict(clip_id=row['clip_id'],correlation_threshold=q,n=int(keep.sum()),coverage_fraction=float(keep.sum()/max(v['reference_valid'].sum(),1)),EPE_m_s=float(errors[keep].mean()) if keep.any() else None,reference_type='RENDERED_MOTION_REFERENCE',threshold_selection='sensitivity only, no test-selected production optimum'))
        for name,key,dims in [('apparent_flow','apparent_displacement',('time','particle','component')),('camera_induced_motion','camera_induced_displacement_px',('time','particle','component')),('material_motion_reference','material_world_displacement',('time','particle','xyz'))]:
            xr.Dataset(dict(values=(dims,r[key]),t_start=('time',r['times'][:-1]),t_end=('time',r['times'][1:])),attrs=dict(reference_type='RENDERED_MOTION_REFERENCE',counterfactual_components_not_naively_additive=True)).to_zarr(OUT/'motion'/f'{name}.zarr',group=row['clip_id'],mode='a',zarr_format=2)
        depth=load(folder/'depth_visibility.npz')
        for name,key in [('visibility_masks','water'),('occlusion_masks','occlusion')]:xr.Dataset(dict(mask=(('frame','row','column'),depth[key])),attrs=dict(semantics='true rendered scene mask, supplied geometry not unsupervised real segmentation')).to_zarr(OUT/'motion'/f'{name}.zarr',group=row['clip_id'],mode='a',zarr_format=2)
        budget.append(dict(clip_id=row['clip_id'],displacement_uncertainty_px=None,scale_uncertainty_fraction=None,timing_uncertainty_s=0.,geometry_uncertainty_m=None,velocity_uncertainty_m_s=None,uncertainty_status='UNKNOWN: diagnostic sensitivity not calibrated measurement distribution',timing_scope='exact synthetic timestamps only; not real field uncertainty'))
    table(OUT/'quality/risk_coverage_curves.csv',risk);table(OUT/'quality/velocity_uncertainty_budget.csv',budget)
    from .motion import project
    first=reg.iloc[0].clip_id;r=load(OUT/'motion'/first/'reference.npz');p=r['particle_xyz'][0];base,_=project(p,r['R'][0],r['t'][0]);scale_rows=[]
    for scale in [.5,1.,2.]:
        uv,_=project(scale*p,r['R'][0],scale*r['t'][0]);finite=np.isfinite(base).all(1)&np.isfinite(uv).all(1);scale_rows.append(dict(joint_geometry_translation_scale=scale,maximum_pixel_difference=float(np.max(abs(uv[finite]-base[finite]))),physical_velocity_scale=scale))
    dump(OUT/'motion/monocular_scale_identifiability.json',dict(actual_city_clip=first,tests=scale_rows,unknown_metric_scale='NOT_IDENTIFIABLE without supplied map/scale',automatic_baseline='known INITIAL metric static map supplied explicitly, no unknown-scale physical claim'))

def cross_input_support():
    metrics=pd.read_csv(OUT/'validation/reconstruction_metrics.csv');rows=[]
    for (scenario,mechanism,mode),group in metrics.groupby(['scenario','mechanism','mode']):
        target=load(OUT/group.target_file.iloc[0]);files=group.prediction_file.unique();arrays={name:load(OUT/name) for name in files};mask=np.logical_and.reduce([z['common_mask'] for z in arrays.values()])
        for file,z in arrays.items():
            if 'cross_input_common_mask' not in z or not np.array_equal(z['cross_input_common_mask'],mask):z['cross_input_common_mask']=mask;np.savez_compressed(OUT/file,**z)
        for i,r in group.iterrows():
            p=arrays[r.prediction_file][r['method']];value=float(np.linalg.norm(p-target['reference'],axis=2)[mask].mean()) if mask.any() else None;metrics.loc[i,'cross_input_common_n']=int(mask.sum());metrics.loc[i,'cross_input_common_EPE_m_s']=value;rows.append(dict(scenario=scenario,mechanism=mechanism,mode=mode,input_type=r.input_type,method=r['method'],cross_input_common_n=int(mask.sum()),cross_input_common_EPE_m_s=value,scope='same target nodes and exact times, intersection across both input types and all methods; small support explicitly counted'))
    table(OUT/'validation/reconstruction_metrics.csv',metrics);table(OUT/'validation/cross_input_common_metrics.csv',rows)

def run():
    init();geometry_sensitivity();field_diagnostics();motion_diagnostics();cross_input_support();r=pd.read_csv(OUT/'validation/reconstruction_metrics.csv');table(OUT/'validation/reconstruction_error_decomposition.csv',r[['task','mode','method','input_type','EPE_m_s','common_EPE_m_s','common_n','cross_input_common_n','cross_input_common_EPE_m_s']].assign(decomposition='oracle/image and background/interpolation contrasts are controlled comparisons; nonadditive error terms'))
    registry=pd.read_csv(OUT/'transient/hydraulic_scenario_registry.csv');registry.loc[registry.hydraulic_scenario_id=='C_H01','split']='failed_static_initialization_diagnostic';registry.loc[registry.hydraulic_scenario_id=='C_H01_CENTROID','split']='corrected_static_control';table(OUT/'transient/hydraulic_scenario_registry.csv',registry)
    rootcause=OUT/'validation/lake_initialization_root_cause.json'
    if rootcause.exists():
        report=json.loads((OUT/'validation/transient_hydro_validation_report.json').read_text(encoding='utf8'));report['lake_control_initialization']=json.loads(rootcause.read_text(encoding='utf8'));report['actual_scenarios']=registry.to_dict('records');dump(OUT/'validation/transient_hydro_validation_report.json',report)
    frozen=OUT/'metadata/reconstruction_frozen_before_static_repair.json'
    if frozen.exists():
        rows=json.loads(frozen.read_text(encoding='utf8'));bad=[row['path'] for row in rows if sha(OUT/row['path'])!=row['sha256']];dump(OUT/'validation/static_repair_reconstruction_reuse.json',dict(files=len(rows),unchanged=len(rows)-len(bad),changed=bad,main_hydraulic_scenarios_and_reconstruction_rerun=False,reason='only static-control initialization/rendering affected'))
    neg=[]
    for row in pd.read_csv(OUT/'validation/hydro_convergence_metrics.csv').to_dict('records'):neg.append(dict(module='C05',case=row['kind'],issue='numerical sensitivity',value=row['velocity_EPE_m_s'],unit='m/s',consequence='limits interpretation of finer image errors'))
    for row in pd.read_csv(OUT/'validation/field_source_comparison.csv').to_dict('records'):neg.append(dict(module='C03',case=row['project_id'],issue='new versus source visual discrepancy, not instrument error',value=row.get('EPE_m_s'),unit='m/s',consequence='conditional V1 only, no true short-time verification'))
    neg.append(dict(module='C05',case='C_H01_ORIGINAL_VERTEX_CLIP',issue='initial wet centroid free-surface not constant; not a static camera reference',value=float(np.linalg.norm(load(OUT/'transient/C_H01_dx3_dt1_cfl0.9.npz')['values'][:,:,2:4],axis=2).max()),unit='m/s maximum numerical wet speed',consequence='preserved diagnostic; corrected C_H01_CENTROID controls used for actual static evaluation'))
    table(OUT/'validation/negative_results_registry.csv',neg);dump(OUT/'validation/field_visual_reference_status.json',dict(new_city_human_review='BLOCKED',reason='No new Claude Drivon/Republic independently reviewed material tracks supplied',published_author_tracks_file='references/published_manual_tracks.parquet',published_tracks_not_new_review=True,historical_Liege_review_not_same_acquisition=True,real_city_short_time_accuracy='NOT_ESTABLISHED',manual_task='Choose visible material, annotate image positions/times with reviewer identity and repeat-check; no automatic track counted as human'))
if __name__=='__main__':run()
