"""Standalone scientific verifier. No production metric/interpolation imports.

Copied verbatim into the candidate ZIP as verify_release.py.
"""
from pathlib import Path
import sys,json,hashlib,csv,math
import numpy as np
import pandas as pd
import xarray as xr

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def independent_error(p,r,mask):
 finite=np.isfinite(p).all(-1)&np.isfinite(r).all(-1)&mask
 n=int(finite.sum());e=p[finite].astype(float)-r[finite].astype(float)
 return dict(n=n,epe=float(np.sqrt(np.sum(e*e,axis=-1)).mean()) if n else None,coverage=n/max(int(mask.sum()),1),rmse=np.sqrt((e*e).mean(0)).tolist() if n else [None,None],mae=np.abs(e).mean(0).tolist() if n else [None,None])

def verify(root,check_manifest=True):
 root=Path(root).resolve();failures=[];counts={}
 def check(value,label):
  counts[label.split(':')[0]]=counts.get(label.split(':')[0],0)+1
  if not bool(value):failures.append(label)
 def close(a,b,tol=2e-5):return (a is None and (b is None or pd.isna(b))) or (a is not None and b is not None and np.isfinite(b) and abs(a-float(b))<=tol*max(1,abs(a)))
 if check_manifest:
  manifest=json.loads((root/'release_manifest.json').read_text(encoding='utf8'));listed={f['path'] for f in manifest['files']};actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
  check(actual==listed|{'release_manifest.json'},'manifest:exact_file_set')
  for entry in manifest['files']:
   p=(root/entry['path']).resolve();check(p.is_relative_to(root),'manifest:safe_path:'+entry['path']);check(p.exists() and p.stat().st_size==entry['bytes'] and digest(p)==entry['sha256'],'manifest:hash:'+entry['path'])
 reference_cache={};mask_cache={}
 metrics_file=root/'reconstruction/sparse_metrics.csv'
 if metrics_file.exists():
  for row in pd.read_csv(metrics_file).itertuples():
   name=row.context
   if name not in reference_cache:reference_cache[name]=dict(np.load(root/'reconstruction'/(name+'_context.npz')))
   context=reference_cache[name];stem=f'{name}_{row.seed}_{row.target_retention:g}_{row.task}';mp=root/'reconstruction'/(stem+'_mask.npz')
   if stem not in mask_cache:mask_cache[stem]=dict(np.load(mp))
   mask=mask_cache[stem];data=np.load(root/row.prediction_file);p=data['prediction'];ref=context['reference'];hold=mask['holdout'];obs=mask['observed'];m=independent_error(p,ref,hold)
   check(not (hold&obs).any(),'sparse:no_overlap:'+stem);check(np.all(np.isnan(mask['observed_values'][~obs])),'sparse:hidden_values_removed:'+stem);check(np.all(context['development_t_end']<=context['development_end_s']) and np.all(context['test_start']>=context['development_end_s']),'sparse:time_split:'+name)
   check(np.allclose(mask['observed_values'][obs],context['inputs'][obs],equal_nan=True),'sparse:actual_observations:'+stem)
   if row.method=='historical_mean':
    values=context['development_values'];finite=np.isfinite(values);count=finite.sum(0);expected=np.divide(np.where(finite,values,0).astype(float).sum(0),count,out=np.full(values.shape[1:],np.nan),where=count>0);check(np.allclose(expected,context['history'],rtol=1e-5,atol=1e-6,equal_nan=True),'sparse:independently_recomputed_development_history:'+name)
   check(m['n']==row.n and close(m['epe'],row.epe) and close(m['coverage'],row.roi_coverage),'sparse:recomputed_error:'+row.prediction_file)
   if m['n']:check(np.allclose(m['rmse'],json.loads(row.component_rmse),atol=2e-5,rtol=2e-5) and np.allclose(m['mae'],json.loads(row.component_mae),atol=2e-5,rtol=2e-5),'sparse:independent_components:'+row.prediction_file)
   if row.method=='historical_mean':check(np.allclose(p[hold],np.broadcast_to(context['history'],p.shape)[hold],equal_nan=True),'sparse:history_only:'+row.prediction_file)
   if row.method in ('idw','nearest','rbf'):
    no_obs=~obs.any(1);check(np.isnan(p[no_obs]).all(),'sparse:spatial_cannot_fill_entire_time_gap:'+row.prediction_file)
  diversity=root/'reconstruction/mask_diversity.csv';check(diversity.exists(),'sparse:mask_diversity_report_present')
  if diversity.exists():
   for row in pd.read_csv(diversity).itertuples():
    paths=list((root/'reconstruction').glob(row.context+'_*_'+row.task+'_mask.npz'));hashes=[]
    for p in paths:
     with np.load(p) as z:hashes.append(hashlib.sha256(z['observed'].tobytes()).hexdigest())
    check(len(paths)==row.masks and len(set(hashes))==row.distinct_masks,'sparse:recomputed_mask_diversity:'+row.context+':'+row.task)
 if (root/'validation/washtreet_author_mean_comparison.csv').exists():
  for row in pd.read_csv(root/'validation/washtreet_author_mean_comparison.csv').itertuples():
   z=np.load(root/'references'/f'washtreet_test{row.test}_{row.roi}_{row.method}_mean_reference.npz');m=independent_error(z['prediction'],z['reference'],z['valid']);check(m['n']==row.n and close(m['epe'],row.epe),'mean:recomputed:'+str(row.Index));check(close(float(z['valid'].mean()),row.roi_coverage),'mean:area_coverage:'+str(row.Index))
 if (root/'references/v01_audit/original_simulation_reference.npz').exists():
  from scipy.interpolate import RegularGridInterpolator
  source=np.load(root/'references/v01_audit/original_simulation_reference.npz');xy=source['xy'];xx=np.unique(xy[:,0]);yy=np.unique(xy[:,1]);order=np.lexsort((xy[:,1],xy[:,0]));fields=source['velocity'][:,order].reshape(len(source['velocity']),len(xx),len(yy),2)
  for row in pd.read_csv(root/'audit/v01_recomputed_metrics.csv').itertuples():
   z=np.load(root/'references/v01_audit'/(row.sequence+'_'+row.method+'.npz'));points=z['xy'];ref=np.stack([RegularGridInterpolator((xx,yy),f,bounds_error=False,fill_value=np.nan)(points) for f in fields]);test=z['t_start']>=2;mask=z['valid'][test]&z['roi'];m=independent_error(z['prediction'][test],ref[test],mask);check(m['n']==row.n and close(m['epe'],row.epe),'legacy:independent_original_reference:'+row.sequence+':'+row.method);check(close(m['n']/max(int(np.broadcast_to(z['roi'],mask.shape).sum()),1),row.roi_coverage),'legacy:roi_denominator:'+row.sequence+':'+row.method)
 if (root/'validation/bodart_source_parameter_baseline.csv').exists():
  for row in pd.read_csv(root/'validation/bodart_source_parameter_baseline.csv').itertuples():
   z=np.load(root/'references/bodart_source_baseline'/(row.case+'.npz'));p=z['prediction'];ref=z['reference'] if row.reference_alignment=='forward_i' else z['next_reference'] if row.reference_alignment=='next_i_plus_1' else .5*(z['reference']+z['next_reference']);selection=z['t_start']<2 if row.scope=='development' else z['t_start']>=2 if row.scope=='held_out_test' else np.ones(len(p),bool);mask=z['valid'][selection];m=independent_error(p[selection],ref[selection],mask);check(m['n']==row.n and close(m['epe'],row.epe),'bodart_baseline:independent:'+str(row.Index))
   check(z['xy'].shape[0]==750 and np.array_equal(z['valid'],(z['normalized_peak']>.85)&np.isfinite(z['prediction']).all(-1)),'bodart_baseline:source_case1_filter_and_grid:'+str(row.Index))
 if (root/'validation/perspective_source_height_sensitivity.csv').exists():
  for row in pd.read_csv(root/'validation/perspective_source_height_sensitivity.csv').itertuples():
   z=np.load(root/'references/perspective_source_height_prior'/f'{row.case}_{row.method}_z{row.assumed_water_plane_z_m:g}.npz');test=z['t_start']>=2;m=independent_error(z['prediction'][test],z['reference'][test],z['valid'][test]);check(m['n']==row.n and close(m['epe'],row.epe),'perspective:conditional_height_numeric:'+str(row.Index));check(float(z['assumed_z_m']) in [.407,.428,.447],'perspective:frozen_source_height_prior:'+str(row.Index))
 if (root/'validation/bodart_raw_filtered_time_mean_metrics.csv').exists():
  for row in pd.read_csv(root/'validation/bodart_raw_filtered_time_mean_metrics.csv').itertuples():
   if row.evaluation.startswith('time_mean'):
    z=np.load(root/'references/bodart_source_baseline'/f'{row.case}_{row.scope}_time_mean.npz');mask=z['support_fraction']>=.8 if '80percent' in row.evaluation else z['support_fraction']>0;m=independent_error(z['prediction'],z['reference_common_support'],mask)
   else:
    z=np.load(root/'references/bodart_source_baseline'/(row.case+'.npz'));selection=z['t_start']<2 if row.scope=='development' else z['t_start']>=2 if row.scope=='held_out_test' else np.ones(len(z['t_start']),bool);mask=z['valid'][selection] if row.evaluation=='filtered_corr085' else np.isfinite(z['prediction'][selection]).all(-1);m=independent_error(z['prediction'][selection],z['reference'][selection],mask)
   check(m['n']==row.n and close(m['epe'],row.epe),'bodart_levels:independent:'+str(row.Index))
 if (root/'validation/short_window_support_error.csv').exists():
  for row in pd.read_csv(root/'validation/short_window_support_error.csv').itertuples():
   z=np.load(root/row.input_file);selected=z['held_out_window'] if row.scope=='held_out_windows_start_ge_2s' else np.ones(len(z['t_start']),bool)
   if row.windows==0:check(not selected.any(),'temporal:no_fabricated_heldout_error:'+str(row.Index));continue
   reference=z['reference_common'] if row.reference_support=='matched_contributing_intervals' else z['reference_full'];mask=np.isfinite(z['prediction'][selected]).all(-1)&np.isfinite(reference[selected]).all(-1);m=independent_error(z['prediction'][selected],reference[selected],mask);check(m['n']==row.n and close(m['epe'],row.epe),'temporal:independent_window_error:'+str(row.Index))
 catalog=pd.read_csv(root/'metadata/product_catalog.csv') if (root/'metadata/product_catalog.csv').exists() else None
 for path in sorted((root/'velocity_fields').glob('*/*/pairs.zarr')):
  ds=xr.open_zarr(path).load();valid=ds.valid.values;velocity=ds.velocity.values;check(np.isnan(velocity[~valid]).all(),'field:invalid_is_nan:'+str(path.relative_to(root)));check(np.all(ds.t_end.values>ds.t_start.values),'field:positive_time:'+str(path.relative_to(root)));check(ds.attrs.get('evidence_class')=='D','field:new_estimate_evidence_D:'+str(path.relative_to(root)))
  if catalog is not None:
   record=catalog[(catalog.sequence_id==ds.attrs['sequence'])&(catalog.method==ds.attrs['method'])];check(len(record)==1,'catalog:unique_product:'+str(path.relative_to(root)))
   if len(record)==1:check(record.iloc[0].reference_time_status==ds.attrs['reference_time_status'] and record.iloc[0].velocity_unit==ds.attrs['velocity_units'] and record.iloc[0].reference_pairing==ds.attrs['pairing_class'],'catalog:time_units_pairing_match_actual_field:'+str(path.relative_to(root)))
  if 'washtreet' in path.as_posix():check(np.allclose((ds.pixel_x.values+1)*.001,ds.world_x.values) and np.allclose((ds.pixel_y.values+1)*.001,ds.world_y.values),'coordinates:source_global_one_based_grid:'+str(path.relative_to(root)))
  if ds.attrs['sequence'].startswith('01'):
   cp=root/'calibration/bodart_source_cameras.json';check(cp.exists(),'coordinates:source_camera_packaged')
   if cp.exists():
    c=json.loads(cp.read_text(encoding='utf8'))['01'];camera=np.array(c['matrix']);homogeneous=np.c_[ds.world_x.values.ravel(),ds.world_y.values.ravel(),np.zeros(ds.world_x.size),np.ones(ds.world_x.size)]@camera.T;pixel_x=c['width']/2*(1+homogeneous[:,0]/homogeneous[:,3]);pixel_y=c['height']/2*(1-homogeneous[:,1]/homogeneous[:,3]);check(np.allclose(pixel_x,ds.pixel_x.values.ravel()) and np.allclose(pixel_y,ds.pixel_y.values.ravel()),'coordinates:bodart_source_global_pixels:'+str(path.relative_to(root)))
  if 'liege' in path.as_posix() and (root/'calibration/liege_camera_projection.json').exists():
   p=np.array(json.loads((root/'calibration/liege_camera_projection.json').read_text(encoding='utf8'))['projection_matrix']);world=np.c_[ds.world_y.values.ravel(),ds.world_x.values.ravel(),np.full(ds.world_x.size,.1),np.ones(ds.world_x.size)];projected=world@p.T;projected=projected[:,:2]/projected[:,2,None];check(np.allclose(projected[:,0],ds.pixel_x.values.ravel()) and np.allclose(projected[:,1],ds.pixel_y.values.ravel()),'coordinates:liege_camera_global_pixels:'+str(path.relative_to(root)))
  for agpath in sorted(path.parent.glob('window_*s.zarr')):
   ag=xr.open_zarr(agpath).load();start=ds.t_start.values;end=ds.t_end.values
   # Recompute every temporal window at a frozen central spatial point.
   row=ds.sizes['row']//2;col=ds.sizes['col']//2;v=velocity[:,row,col];finite=np.isfinite(v)
   for j,(a,b) in enumerate(zip(ag.t_start.values,ag.t_end.values)):
    w=np.maximum(0,np.minimum(end,b)-np.maximum(start,a));support=np.sum(w[:,None]*finite,axis=0);coverage=support/(b-a);numerator=np.sum(w[:,None]*np.where(finite,v,0),axis=0);mean=np.divide(numerator,support,out=np.full(2,np.nan),where=support>0);mean[coverage<.8]=np.nan
    check(np.allclose(mean,ag.velocity.values[j,row,col],rtol=1e-5,atol=1e-6,equal_nan=True) and np.allclose(coverage,ag.support_fraction.values[j,row,col],atol=1e-5),'window:duration_weighted:'+str(agpath.relative_to(root))+':'+str(j))
  if 'washtreet' in path.as_posix():check(ds.sizes['time']==1499 and abs(float(ds.t_end.max())-59.96)<1e-8,'field:full_washtreet_support:'+str(path.relative_to(root)))
  store=root/'masks/observability_masks.zarr'
  if store.exists():
   masks=xr.open_zarr(store,group=ds.attrs['sequence']+'/'+ds.attrs['method']).load()
   for name in ['water_mask','static_background_mask','tracer_mask','reflection_mask','occlusion_mask','valid_geometry_mask','raw_motion_valid_mask','velocity_valid_mask','reference_valid_mask','interpolation_mask']:
    check(name in masks,'masks:distinct_layer_present:'+ds.attrs['sequence']+':'+name)
    if name in masks:check(np.isin(masks[name].values,[-1,0,1]).all(),'masks:unknown_encoding_preserved:'+ds.attrs['sequence']+':'+name)
   if 'raw_motion_valid_mask' in masks:check(np.array_equal(masks.raw_motion_valid_mask.values,ds.valid.values.astype('i1')),'masks:visual_QC_not_physical_truth:'+str(path.relative_to(root)))
   if not ds.attrs['sequence'].startswith('01') and 'velocity_valid_mask' in masks:check(not (masks.velocity_valid_mask.values==1).any(),'masks:no_false_real_physical_validation:'+str(path.relative_to(root)))
   if ds.attrs['sequence'].startswith('01') and 'velocity_valid_mask' in masks:check(np.all((masks.velocity_valid_mask.values!=1)|ds.valid.values),'masks:accepted_velocity_requires_valid_visual_observation:'+str(path.relative_to(root)))
 for p in (root/'uncertainty').glob('*_quality.npz'):
  z=np.load(p);check(not (z['development']&z['test']).any(),'quality:disjoint_development_test:'+p.name);threshold=float(z['selected_threshold']);expected=z['finite']&(z['score']<=threshold) if np.isfinite(threshold) else np.zeros_like(z['finite']);check(np.array_equal(expected,z['calibrated_mask']),'quality:frozen_threshold_mask:'+p.name)
 control=root/'calibration/washtreet/test4_cam1_candidate_controls.csv'
 if control.exists():
  d=pd.read_csv(control);report=json.loads((root/'calibration/washtreet/test4_cam1_control_hypothesis.json').read_text(encoding='utf8'));h=np.linalg.inv(np.array(report['homography_photo_to_world']));world=np.c_[d.world_X_m,d.world_Y_m,np.ones(len(d))];q=world@h.T;q=q[:,:2]/q[:,2,None];error=np.linalg.norm(q-d[['pixel_col','pixel_row']].values,axis=-1);rmse=float(np.sqrt(np.mean(error[d.heldout]**2)));check(close(rmse,report['heldout_reprojection_rmse_px']),'geometry:independent_holdout_rmse');check(not report.get('certified',False),'geometry:no_false_certification')
 if (root/'validation/liege_mean_comparison.csv').exists():
  for row in pd.read_csv(root/'validation/liege_mean_comparison.csv').itertuples():
   z=np.load(root/'references/liege'/(row.method+'_mean_comparison.npz'));m=independent_error(z['prediction'],z['reference'],z['valid']);check(m['n']==row.n and close(m['epe'],row.epe),'liege:independent_visual_mean_error:'+row.method)
  calibration=json.loads((root/'calibration/liege_camera_projection.json').read_text(encoding='utf8'));d=pd.read_csv(root/'calibration/liege_BU_P1_GRP.csv');p=np.array(calibration['projection_matrix']);xyz=np.c_[d.X_fudaa,d.Y_fudaa,d.Z,np.ones(len(d))];q=xyz@p.T;q=q[:,:2]/q[:,2,None];residual=np.linalg.norm(q-d[['pixel_column','pixel_row']].values,axis=-1);holdout_rmse=float(np.sqrt(np.mean(residual[d.heldout]**2)));check(close(holdout_rmse,calibration['heldout_rmse_px']),'liege:independent_geometry_holdout')
 image_store=root/'uncertainty/image_features.zarr'
 if image_store.exists():
  for test in [1,4]:
   for roi in ['regression','upstream','downstream']:
    ds=xr.open_zarr(image_store,group=f'test{test}_{roi}').load();check(ds.sizes['source_frame']==1500,'features:full_frame_appearance_support:'+str(test)+roi)
    for variable in ['local_brightness','laplacian_variance','saturated_fraction']:check(np.isfinite(ds[variable]).all(),'features:finite_'+variable+':'+str(test)+roi)
 return dict(engineering_status='PASS' if not failures else 'FAIL',checks=sum(counts.values()),check_groups=counts,failures=failures,physical_validation_passed=False,physical_status='Read scientific gates; numerical reproducibility does not establish physical validity.',standalone=True)

if __name__=='__main__':
 result=verify(sys.argv[1],check_manifest='--no-manifest' not in sys.argv);print(json.dumps(result,ensure_ascii=True,indent=2));sys.exit(0 if result['engineering_status']=='PASS' else 1)
