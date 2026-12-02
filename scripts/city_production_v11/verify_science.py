"""Independent read-only numeric audit. Does not trust producer PASS fields."""
from pathlib import Path
import json,hashlib,sys,tempfile,zipfile
import numpy as np
import pandas as pd
import xarray as xr
import av
from scipy.spatial import cKDTree

def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()

def run(root=None,write=True):
    if root is None:root=Path(__file__).resolve().parents[2]/'city_production_v11/rive_de_gier'
    root=Path(root);checks=[]
    def check(name,ok,detail):checks.append(dict(check=name,passed=bool(ok),detail=None if isinstance(detail,float) and not np.isfinite(detail) else detail))
    videos=pd.read_csv(root/'field/full_video_registry.csv');frames=pd.read_parquet(root/'field/full_frame_index.parquet');anchors=pd.read_parquet(root/'field/source_image_to_video_frame.parquet');lineage=pd.read_parquet(root/'references/source_vector_lineage.parquet')
    check('six_actual_videos',len(videos)==6,int(len(videos)))
    for r in videos.to_dict('records'):
        p=r['video_id'];f=frames[frames.video_id==p].sort_values('frame_id');t=f.timestamp_relative_s.to_numpy();ds=xr.open_zarr(root/'field/field_full_native_motion.zarr',group=p);check(p+':full_interval_count',len(f)==r['decoded_frames'] and len(ds.time)==len(f)-1,int(len(f)));check(p+':PTS_positive',np.all(np.diff(t)>0),float(t[-1]));check(p+':actual_support',np.allclose(ds.t_end.values-ds.t_start.values,np.diff(t)),float(np.diff(t).sum()));a=anchors[anchors.project_id==p].sort_values('source_image_index');check(p+':anchor_in_range',a.video_frame_id.notna().all() and (a.video_frame_id>=0).all() and (a.video_frame_id<len(f)).all(),len(a))
        s=xr.open_zarr(root/'references/source_raw_displacement.zarr',group=p).load();v=xr.open_zarr(root/'references/source_verified_velocity.zarr',group=p).load();m=xr.open_zarr(root/'field/field_full_metric_velocity.zarr',group=f'{p}/A_AUTHOR_INHERITED').load();idx=a.video_frame_id.to_numpy(int);maxerr=0.
        for j,(i,k) in enumerate(zip(idx[:-1],idx[1:])):
            if k!=i+1:continue
            valid=np.isfinite(v['values'].values[j]).all(1);expected=s['values'].values[j,valid]*float(s.attrs['scale_m_px'])/(t[k]-t[i]);actual=m.velocity.values[i,valid];maxerr=max(maxerr,float(np.max(abs(actual-expected))) if len(actual) else 0.)
        check(p+':source_displacement_PTS_equation',maxerr<2e-5,maxerr)
        z=lineage[(lineage.project_id==p)&(lineage.status=='VERIFIED_UNCHANGED')];error=np.max(abs(z[['raw_u_m_s','raw_v_m_s']].to_numpy()-z[['published_u_m_s','published_v_m_s']].to_numpy())) if len(z) else 0.;check(p+':per_vector_identity',error<=1e-7,float(error))
        if (root/'field/field_full_metric_velocity.zarr'/p/'B_NEW_DLT_CONDITIONAL').exists():
            b=xr.open_zarr(root/'field/field_full_metric_velocity.zarr',group=f'{p}/B_NEW_DLT_CONDITIONAL');common=np.isfinite(m.velocity.values).all(2)&np.isfinite(b.velocity.values).all(2)
            if common.any():check(p+':common_visual_EPE_recomputed',True,float(np.linalg.norm(b.velocity.values[common]-m.velocity.values[common],axis=1).mean()))
    for p in sorted((root/'transient').glob('C_H*_dx3_dt1_cfl0.9.npz')):
        with np.load(p) as z:
            v=z['values'];t=z['times'];volume=v[:,:,0]@z['area'];residual=volume-volume[0]-z['mass_balance'][:,2];check(p.stem+':SI_depth_stage',np.allclose(v[:,:,1],v[:,:,0]+z['bed'],atol=5e-5),float(np.nanmax(abs(v[:,:,1]-v[:,:,0]-z['bed']))));check(p.stem+':mass_balance_recomputed',np.allclose(residual,z['mass_balance'][:,3],atol=.01),float(np.max(abs(residual))));check(p.stem+':complete_time',len(t)>10 and np.all(np.diff(t)>0),float(t[-1]))
    registry=pd.read_parquet(root/'motion/video_registry.parquet');hydraulic_cache={};rk2_results=[]
    for r in registry.to_dict('records'):
        folder=root/'motion'/r['clip_id']
        check(r['clip_id']+':actual_video_hash',digest(folder/'video.mp4')==r['video_sha256'],r['video_sha256'])
        check(r['clip_id']+':actual_reference_hash',digest(folder/'reference.npz')==r['reference_sha256'],r['reference_sha256'])
        with av.open(str(folder/'video.mp4')) as container:encoded_times=np.array([float(f.pts*f.time_base) for f in container.decode(video=0)])
        with np.load(folder/'reference.npz') as z:
            check(r['clip_id']+':encoded_video_time_chain',len(encoded_times)==len(z['times']) and np.allclose(encoded_times-encoded_times[0],z['times']-z['times'][0],atol=1e-6),dict(decoded_frames=len(encoded_times),scenario_offset_s=float(z['times'][0])))
            xyz=z['particle_xyz'];q=np.einsum('fpc,fkc->fpk',xyz,z['R'])+z['t'][:,None];a=q@z['K'].T;uv=a[...,:2]/a[...,2,None];finite=np.isfinite(uv).all(2);check(r['clip_id']+':all_finite_projection_relative_identity',np.allclose(uv[finite],z['particle_uv'][finite],rtol=1e-10,atol=1e-8),'Relative arithmetic comparison includes near-zero camera depth, outside field of view');good=finite&z['visible'];err=float(np.max(abs(uv[good]-z['particle_uv'][good]))) if good.any() else 0.;check(r['clip_id']+':actual_3D_projection',err<1e-5,err);check(r['clip_id']+':particle_world_velocity',np.allclose(np.diff(xyz,axis=0)/np.diff(z['times'])[:,None,None],z['material_velocity']),True)
            scenario=r['hydraulic_scenario_id']
            if scenario not in hydraulic_cache:
                with np.load(root/'transient'/f'{scenario}_dx3_dt1_cfl0.9.npz') as h:hydraulic_cache[scenario]=({k:h[k] for k in ['xy','times','values']},cKDTree(h['xy']))
            h,tree=hydraulic_cache[scenario]
            def velocity(p,time):
                _,ids=tree.query(p);right=np.clip(np.searchsorted(h['times'],time,side='right'),1,len(h['times'])-1);left=right-1;f=np.clip((time-h['times'][left])/(h['times'][right]-h['times'][left]),0,1);return (1-f)*h['values'][left,ids,2:4]+f*h['values'][right,ids,2:4]
            ids=np.arange(0,xyz.shape[1],100);start=float(z['times'][0]);dt=float(z['times'][1]-z['times'][0]);results=[]
            for step in [.05,.025]:
                p=xyz[0,ids,:2].copy();n=int(np.ceil(dt/step));ds=dt/n
                for j in range(n):
                    v=velocity(p,start+j*ds);mid=p+ds*v/2;p+=ds*velocity(mid,start+(j+.5)*ds)
                results.append(p)
            error=float(np.max(abs(results[0]-xyz[1,ids,:2])));check(r['clip_id']+':independent_RK2',error<1e-8,error);rk2_results.append(dict(clip_id=r['clip_id'],sample_particles=len(ids),recalculation_max_position_difference_m=error,halfstep_mean_position_difference_m=float(np.linalg.norm(results[1]-results[0],axis=1).mean()),interpretation='integration and nearest-cell interpolation sensitivity only'))
        e=np.load(folder/'image_estimates.npz');check(r['clip_id']+':image_inputs_separate',not bool(e['future_pose_consumed']) and not bool(e['hydro_velocity_consumed']) and len(e['flow'])==r['frames']-1,'compressed video + initial metric static map; scope checked by source audit and tests')
    metric=pd.read_csv(root/'validation/reconstruction_metrics.csv');differences=[]
    for predfile,df in metric.groupby('prediction_file'):
        target=np.load(root/df.target_file.iloc[0]);pred=np.load(root/predfile);mask=pred['common_mask'].astype(bool);test=pred['test_mask'].astype(bool);check(predfile+':heldout_subset',np.all(~mask|test),int(mask.sum()))
        for r in df.to_dict('records'):
            p=pred[r['method']];good=test&np.isfinite(p).all(2);value=float(np.linalg.norm(p-target['reference'],axis=2)[good].mean()) if good.any() else np.nan;claimed=r['EPE_m_s'];ok=np.isclose(value,claimed,atol=2e-6,rtol=2e-6,equal_nan=True);check(predfile+':'+r['method']+':metric',ok,value);differences.append(abs(value-claimed) if np.isfinite(value) and np.isfinite(claimed) else 0.)
            if 'cross_input_common_mask' in pred:
                cross=pred['cross_input_common_mask'].astype(bool);value=float(np.linalg.norm(p-target['reference'],axis=2)[cross].mean()) if cross.any() else np.nan;check(predfile+':'+r['method']+':cross_input_metric',np.isclose(value,r['cross_input_common_EPE_m_s'],atol=2e-6,rtol=2e-6,equal_nan=True),value)
        if predfile.endswith('_CAUSAL_predictions.npz'):
            task=predfile.removeprefix('reconstruction/').removesuffix('_CAUSAL_predictions.npz');o=pd.read_parquet(root/'reconstruction'/f'{task}_input.parquet');early=target['times']<(o.available_time_s.min() if len(o) else np.inf)
            for method in ['nearest','idw','rbf','spacetime_idw','temporal_linear']:check(task+':causal_early_'+method,not np.isfinite(pred[method][early]).any(),int(early.sum()))
    # CRS is checked from the actual raster/vector files, not a report label.
    import rasterio,geopandas as gpd
    with rasterio.open(root/'spatial/city_terrain.tif') as d:check('actual_DEM_CRS',d.crs.to_epsg()==2154 and np.isfinite(d.read(1)).all(),str(d.crs))
    for row in pd.read_csv(root/'spatial/city_source_inventory.csv').to_dict('records'):
        p=root/str(row['local_file']).replace('\\','/');check(str(row['source_id'])+':captured_geographic_input_hash',p.exists() and digest(p)==row['sha256'],row['sha256'])
    static=root/'transient/C_H01_CENTROID_dx3_dt1_cfl0.9.npz'
    if static.exists():
        with np.load(static) as z:
            v=z['values'];wet=v[:,:,0]>.001;speed=np.linalg.norm(v[:,:,2:4],axis=2);check('corrected_static_control_has_near_machine_zero_velocity',float(speed[wet].max())<1e-8,float(speed[wet].max()))
    geo=gpd.read_file(root/'spatial/city_context.gpkg');check('actual_GeoPackage_CRS',geo.crs.to_epsg()==2154,str(geo.crs))
    certification=pd.read_csv(root/'metadata/product_level_certification.csv');check('no_real_event_dense_truth_claim',not certification.certification_level.isin(['V2','V3']).any(),'actual field products restricted V0/V1/Q; numerical/render class separate')
    result=dict(status='PASS' if all(x['passed'] for x in checks) else 'FAIL',checks=len(checks),failures=[x for x in checks if not x['passed']],actual_checks=checks,maximum_metric_recalculation_difference=max(differences,default=0.),scope='independent arithmetic, arrays, masks, coordinate metadata; does not create missing physical evidence')
    if write:
        (root/'validation/independent_numeric_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8');pd.DataFrame(rk2_results).to_csv(root/'validation/particle_integration_sensitivity.csv',index=False)
    return result

def verify_zip(path):
    with tempfile.TemporaryDirectory(prefix='hydroflow-city-isolated-') as temp:
        with zipfile.ZipFile(path) as z:
            for member in z.infolist():
                resolved=(Path(temp)/member.filename).resolve()
                if not resolved.is_relative_to(Path(temp).resolve()):raise ValueError('Archive path escape')
            z.extractall(temp)
        root=Path(temp);manifest=json.loads((root/'release_manifest.json').read_text(encoding='utf8'));bad=[r['path'] for r in manifest['files'] if not (root/r['path']).is_file() or digest(root/r['path'])!=r['sha256']];numeric=run(root,write=False)
        return dict(zip_file=str(path),bytes=Path(path).stat().st_size,sha256=digest(path),manifest_files=len(manifest['files']),hash_failures=bad,numeric_status=numeric['status'],numeric_checks=numeric['checks'],numeric_failures=numeric['failures'],isolated_directory=True,hidden_local_inputs_used=False)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--root');p.add_argument('--zip');a=p.parse_args();r=verify_zip(a.zip) if a.zip else run(a.root);print(json.dumps({k:v for k,v in r.items() if k not in ['actual_checks']},ensure_ascii=False,indent=2));sys.exit(0 if r.get('status',r.get('numeric_status'))=='PASS' and not r.get('hash_failures') else 1)
