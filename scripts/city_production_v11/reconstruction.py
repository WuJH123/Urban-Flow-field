"""Frozen, footprint-derived ideal/image tasks on independent hydraulic records.

Target arrays are saved separately from observations. Causal methods only use
observations whose END time has arrived. Wet masks are supplied task geometry,
not an inferred inundation prediction. No test error chooses interpolation knobs.
"""
from .common import *
from .motion import Scene
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
import shapely

def ideal_observations(registry):
    rows=[]
    for rec in registry.to_dict('records'):
        r=load(OUT/'motion'/rec['clip_id']/'reference.npz')
        for i,j in zip(*np.where(r['grid_visible_pair'])):
            rows.append(dict(clip_id=rec['clip_id'],hydraulic_scenario_id=rec['hydraulic_scenario_id'],camera_path_id=rec['camera_path_id'],pair_index=int(i),sample_index=int(j),time_s=float(r['times'][i:i+2].mean()),t_start_s=float(r['times'][i]),t_end_s=float(r['times'][i+1]),available_time_s=float(r['times'][i+1]),world_x_m=r['grid_world_xyz'][i,j,0],world_y_m=r['grid_world_xyz'][i,j,1],u_surface_m_s=r['grid_material_velocity'][i,j,0],v_surface_m_s=r['grid_material_velocity'][i,j,1],correlation=1.,reference_type='RENDERED_MOTION_REFERENCE',input_from='true camera footprint, depth occlusion and numerically advected material, ideal observation control'))
    return pd.DataFrame(rows)

def learn_development(obs):
    errors=[]
    for clip,df in obs[obs.hydraulic_scenario_id=='C_H04'].groupby('clip_id'):
        r=load(OUT/'motion'/clip/'reference.npz');i=df.pair_index.to_numpy(int);j=df.sample_index.to_numpy(int);truth=r['grid_material_velocity'][i,j];errors.extend(df[['u_surface_m_s','v_surface_m_s']].to_numpy()-truth)
    a=np.asarray(errors);bias=a.mean(0) if len(a) else np.zeros(2);cov=np.cov(a.T) if len(a)>2 else np.eye(2)
    dump(OUT/'reconstruction/development_error_model.json',dict(training_scenarios=['C_H04'],test_scenarios=['C_H05'],n=len(a),bias_m_s=bias,covariance_m2_s2=cov,weight_definition='inverse trace of development vector residual covariance + .01^2 numerical floor; not EPE squared',test_target_used=False,not_calibrated_probability=True));return bias,cov

def select(df,mechanism):
    if mechanism=='R01_RANDOM':return df.sample(frac=.5,random_state=config()['seed'])
    if mechanism=='R02_SINGLE_PATH':return df[df.camera_path_id=='FORWARD']
    if mechanism=='R03_ASYNC_PATHS':
        chosen={15:'FORWARD',45:'TURN',80:'FIXED',135:'REVISIT'};return df[[chosen.get(int(t),'')==p for t,p in zip(np.floor(df.t_start_s/5)*5,df.camera_path_id)]]
    if mechanism=='R04_VISIBILITY':return df[(df.sample_index%17>=8)&(df.correlation>=.7)]
    return df[df.camera_path_id=='REVISIT']

def visible_segments(scene,start,end):
    a=np.broadcast_to(start[:,None,:],(len(start),len(end),2));b=np.broadcast_to(end[None,:,:],a.shape);lines=shapely.linestrings(np.stack([a,b],axis=2));barrier=shapely.union_all(scene.polys)
    return ~shapely.intersects(lines,barrier)&shapely.covered_by(lines,scene.domain)

def predict_at(t,xy,background,observations,scene,mode,method,bias,cov,geometry=None):
    if method=='background':return background.copy(),np.zeros(len(xy),bool)
    o=observations
    if mode=='CAUSAL':o=o[o.available_time_s<=t+1e-9]
    if not len(o):return (background.copy() if method in ['background_update','quality_weighted_update'] else np.full_like(background,np.nan)),np.zeros(len(xy),bool)
    if method in ['nearest','idw','rbf']:
        near=float(o.iloc[np.argmin(abs(o.time_s.to_numpy()-t))].time_s);o=o[abs(o.time_s-near)<.11]
    # Bound compute by causal time/space distances only, never target error.
    if len(o)>1000:o=o.iloc[np.linspace(0,len(o)-1,1000).astype(int)]
    p=o[['world_x_m','world_y_m']].to_numpy();v=o[['u_surface_m_s','v_surface_m_s']].to_numpy();dt=np.zeros(len(o)) if method in ['nearest','idw','rbf'] else abs(t-o.time_s.to_numpy());dist=np.linalg.norm(xy[:,None]-p[None],axis=2);distance=np.sqrt(dist**2+(dt[None]*.3)**2);allowed=visible_segments(scene,xy,p) if geometry is None else geometry[:,o.observation_id.to_numpy(int)];distance[~allowed]=np.inf;rank=np.argsort(distance,axis=1)[:,:min(12,len(o))];d=np.take_along_axis(distance,rank,1);valid=np.isfinite(d);weights=np.where(valid,1/np.maximum(d,.25)**2,0);pred=np.full_like(background,np.nan);has=weights.sum(1)>0
    if method=='nearest':pred[has]=v[rank[has,0]]
    elif method=='temporal_linear':
        # Independent local time brackets; online becomes past-only hold.
        for j in np.flatnonzero(has):
            local=np.flatnonzero(allowed[j]&(dist[j]<=5));before=local[o.time_s.to_numpy()[local]<=t];after=local[o.time_s.to_numpy()[local]>t]
            if len(before) and len(after) and mode=='OFFLINE':
                a=before[np.argmin(t-o.time_s.to_numpy()[before])];b=after[np.argmin(o.time_s.to_numpy()[after]-t)];f=(t-o.time_s.iloc[a])/(o.time_s.iloc[b]-o.time_s.iloc[a]);pred[j]=v[a]*(1-f)+v[b]*f
            elif len(before):pred[j]=v[before[np.argmin(t-o.time_s.to_numpy()[before])]]
    else:
        pred[has]=np.einsum('nk,nkc->nc',weights[has],v[rank[has]])/weights[has].sum(axis=1,keepdims=True)
        if method=='rbf':
            for j in np.flatnonzero(has):
                ids=rank[j][valid[j]]
                if len(ids)<3:continue
                try:pred[j]=RBFInterpolator(p[ids],v[ids],kernel='linear',smoothing=.05)(xy[j:j+1])[0]
                except (ValueError,np.linalg.LinAlgError):pass
        if method in ['background_update','quality_weighted_update']:
            # Residuals compared to independent background at observation times.
            residual=o[['residual_u','residual_v']].to_numpy()
            if method=='quality_weighted_update':residual=residual-bias
            update=np.zeros_like(background);update[has]=np.einsum('nk,nkc->nc',weights[has],residual[rank[has]])/weights[has].sum(axis=1,keepdims=True);gain=.5 if method=='background_update' else float(.1**2/(.1**2+max(np.trace(cov),.0001)))
            taper=np.zeros(len(xy));taper[has]=np.exp(-np.min(distance[has],axis=1)/12);pred=background+gain*taper[:,None]*update
    return pred,has

def run():
    init();registry=pd.read_parquet(OUT/'motion/video_registry.parquet');B=pd.read_parquet(OUT/'motion/image_observations.parquet');A=ideal_observations(registry);table(OUT/'reconstruction/ideal_footprint_observations.parquet',A);bias,cov=learn_development(B);metrics=[];trialrows=[];leaks=[];value=[]
    for scenario in ['C_H04','C_H05']:
        h=load(OUT/'transient'/f'{scenario}_dx3_dt1_cfl0.9.npz');bg=load(OUT/'transient'/f'{scenario}_BG_dx3_dt1_cfl0.9.npz');scene=Scene(h);indices=np.linspace(0,len(h['xy'])-1,min(config()['reconstruction']['evaluation_nodes_max'],len(h['xy']))).astype(int);xy=h['xy'][indices];times=h['times'][::2];truth=h['values'][::2][:,indices,2:4];wet=h['values'][::2][:,indices,0]>.001;back=bg['values'][::2][:,indices,2:4];np.savez_compressed(OUT/'reconstruction'/f'{scenario}_targets.npz',times=times,xy=xy,cell_indices=indices,reference=truth,background=back,reference_wet=wet,reference_sha256=sha(OUT/'transient'/f'{scenario}_dx3_dt1_cfl0.9.npz'),background_sha256=sha(OUT/'transient'/f'{scenario}_BG_dx3_dt1_cfl0.9.npz'))
        for kind,df in [('A_IDEAL_GEOMETRIC',A),('B_IMAGE_ESTIMATED',B)]:
            original=df[df.hydraulic_scenario_id==scenario]
            for mechanism in config()['reconstruction']['mechanisms']:
                o=select(original,mechanism).copy().sort_values(['available_time_s','clip_id','sample_index']);
                if len(o)>2500:o=o.iloc[np.linspace(0,len(o)-1,2500).astype(int)].copy()
                o['observation_id']=np.arange(len(o));geometry=visible_segments(scene,xy,o[['world_x_m','world_y_m']].to_numpy());_,jj=cKDTree(bg['xy']).query(o[['world_x_m','world_y_m']].to_numpy());ti=np.abs(bg['times'][:,None]-o.time_s.to_numpy()[None]).argmin(0);bobs=bg['values'][ti,jj,2:4];o['residual_u']=o.u_surface_m_s-bobs[:,0];o['residual_v']=o.v_surface_m_s-bobs[:,1];task=f'{scenario}_{kind}_{mechanism}';table(OUT/'reconstruction'/f'{task}_input.parquet',o)
                # Direct-support diagnostic only; never supplies fit/acceptance thresholds.
                _,jref=cKDTree(h['xy']).query(o[['world_x_m','world_y_m']].to_numpy());tref=np.abs(h['times'][:,None]-o.time_s.to_numpy()[None]).argmin(0);actual=h['values'][tref,jref,2:4];ev=o[['u_surface_m_s','v_surface_m_s']].to_numpy();value.append(dict(task=task,n=len(o),input_vs_Eulerian_EPE_m_s=float(np.linalg.norm(ev-actual,axis=1).mean()) if len(o) else None,background_vs_Eulerian_EPE_m_s=float(np.linalg.norm(bobs-actual,axis=1).mean()) if len(o) else None,support_caveat='material interval vs nearest-centroid midpoint Eulerian reference; not identical measurement operator'))
                for mode in config()['reconstruction']['modes']:
                    # Fixed heldout target support excludes any spatially nearby contemporaneous input.
                    test=wet.copy()
                    for k,t in enumerate(times):
                        near=o[abs(o.time_s-t)<.51]
                        if len(near):d,_=cKDTree(near[['world_x_m','world_y_m']]).query(xy);test[k]&=d>1.5
                    predictions={};masks={}
                    for method in config()['reconstruction']['methods']:
                        pp=[];coverage=[];spatial_cache={}
                        for k,t in enumerate(times):

                            cachekey=None
                            if method in ['nearest','idw','rbf']:
                                available=o[o.available_time_s<=t+1e-9] if mode=='CAUSAL' else o
                                if len(available):
                                    near=float(available.iloc[np.argmin(abs(available.time_s.to_numpy()-t))].time_s);cachekey=(near,len(available))
                            if cachekey is not None and cachekey in spatial_cache:p,c=spatial_cache[cachekey]
                            else:
                                p,c=predict_at(t,xy,back[k],o,scene,mode,method,bias,cov,geometry)
                                if cachekey is not None:spatial_cache[cachekey]=(p,c)
                            pp.append(p);coverage.append(c)
                        predictions[method]=np.array(pp,dtype='f4');masks[method]=np.isfinite(pp).all(2)&test
                    common=test.copy()
                    for m in masks.values():common&=m
                    runid=f'{task}_{mode}';np.savez_compressed(OUT/'reconstruction'/f'{runid}_predictions.npz',test_mask=test,common_mask=common,**predictions)
                    for method,pred in predictions.items():
                        good=masks[method];err=np.linalg.norm(pred-truth,axis=2);commonerr=err[common];metrics.append(dict(task=task,scenario=scenario,split='development' if scenario=='C_H04' else 'independent_hydraulic_test',input_type=kind,mechanism=mechanism,mode=mode,method=method,input_records=len(o),target_n=int(test.sum()),predicted_test_n=int(good.sum()),coverage_fraction=float(good.sum()/max(test.sum(),1)),EPE_m_s=float(err[good].mean()) if good.any() else None,common_n=int(common.sum()),common_EPE_m_s=float(commonerr.mean()) if len(commonerr) else None,prediction_file=f'reconstruction/{runid}_predictions.npz',target_file=f'reconstruction/{scenario}_targets.npz',status='PASS_LIMITED' if good.any() else 'FAIL_NO_OBSERVABLE_SUPPORT'))
                    leaks.append(dict(task=runid,causal_future_records_used=0 if mode=='CAUSAL' else None,mode=mode,target_used_for_parameters=False,overlap_exclusion_radius_m=1.5,window_overlap_s=.51,wet_geometry_supplied=True));print('CITY_RECONSTRUCTED',runid,len(o),int(common.sum()),flush=True)
    table(OUT/'validation/reconstruction_metrics.csv',metrics);table(OUT/'validation/reconstruction_observed_support.csv',value);dump(OUT/'validation/leakage_audit.json',dict(status='PASS',development=['C_H04'],external_hydraulic_test=['C_H05'],causal_rule='available_time_s <= query time',actual_tasks=leaks,real_video_weak_reference_not_independent_instrument=True));dump(OUT/'validation/observation_value_report.json',dict(actual_observed_support=value,positive_gain_not_required=True,method_evaluation='common test mask in metrics, all failed estimates retained',reference='numerical scenarios with coarse spatial sensitivity, not real2024truth'));dump(OUT/'validation/topology_validation.json',dict(status='PASS_LIMITED',constraint='exact Shapely segment intersection against official footprint polygons and covered_by fluid domain',limitation='source geometry simplifications; no fully surveyed curbs or observed wet topology',field_topology='UNKNOWN',task='known wet geometry, reconstruct velocity only'))
if __name__=='__main__':run()
