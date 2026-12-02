"""Actual camera footprints, interval-available observations and held-out prediction.

Predictors take observation values/masks and the independent perturbed model.
Reference velocities are used only by the ideal-A generator and evaluator.
"""
from .common import *
from .render3d import K,BOXES,project,backproject,box_hit
from .motion import sample_flow
from .pose_klt import estimate_klt
import xarray as xr
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
import inspect

def cached_prediction(xy,times,values,mask,background,method,mode,domain,ideal):
    h=hashlib.sha256((inspect.getsource(predict)+inspect.getsource(idw)+inspect.getsource(clear)+method+mode).encode())
    for a in (values,mask,background,xy,times,domain):h.update(np.ascontiguousarray(a).tobytes())
    p=OUT/'reconstruction/cache_A'/(h.hexdigest()+'.npz')
    if ideal and p.exists():return np.load(p)['prediction'],True
    result=predict(xy,times,values,mask,background,method,mode,domain)
    if ideal:
        p.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(p,prediction=result)
    return result,False

def visible(xyz,R,t):
    uv,z=project(xyz,R,t);C=-R.T@t;rays=xyz-C;ok=(z>0)&np.isfinite(uv).all(-1)&(uv[:,0]>=25)&(uv[:,0]<615)&(uv[:,1]>=25)&(uv[:,1]<455)
    for lo,hi in BOXES:ok &=box_hit(C,rays,lo,hi)>=1-1e-8
    return ok,uv
def clear(a,b):
    # A straight interpolation segment cannot cross the actual solid building.
    a,b=np.broadcast_arrays(np.asarray(a,dtype=float),np.asarray(b,dtype=float));d=b-a;lo=np.array([5.,1.5]);hi=np.array([7.,2.5]);parallel=abs(d)<=1e-12
    l=np.divide(lo-a,d,out=np.full_like(d,-np.inf),where=~parallel);h=np.divide(hi-a,d,out=np.full_like(d,np.inf),where=~parallel)
    outside=parallel&((a<lo)|(a>hi));enter=np.minimum(l,h).max(-1);leave=np.maximum(l,h).min(-1);cross=(~outside.any(-1))&(leave>=np.maximum(enter,0))&(enter<=1)&(leave>=0)
    return ~cross
def idw(query,coordinates,values,space_coordinates,k=12):
    out=np.full((len(query),2),np.nan)
    if not len(coordinates):return out
    tree=cKDTree(coordinates);dist,idx=tree.query(query,k=min(k,len(coordinates)))
    if dist.ndim==1:dist=dist[:,None];idx=idx[:,None]
    allowed=clear(query[:,None,:2],space_coordinates[idx]);w=np.where(allowed,1/np.maximum(dist,1e-6)**2,0);den=w.sum(1);out=np.divide((values[idx]*w[...,None]).sum(1),den[:,None],out=out,where=den[:,None]>0);return out
def predict(xy,times,values,mask,background,method,mode,domain=None):
    # Target arrays are deliberately absent from this signature.
    out=np.full_like(background,np.nan);T,N=mask.shape;tt,nn=np.where(mask);obsvalues=values[tt,nn];coords=np.c_[xy[nn],times[tt]*.4]
    if domain is None:domain=np.ones(mask.shape,bool)
    if method=='background':return np.where(domain[...,None],background,np.nan)
    for i,t in enumerate(times):
        ids=np.flatnonzero(mask[i]);query=xy
        if method in ['nearest','idw','rbf']:
            if len(ids):
                if method=='nearest':out[i]=idw(query,xy[ids],values[i,ids],xy[ids],1)
                elif method=='idw':out[i]=idw(query,xy[ids],values[i,ids],xy[ids])
                elif len(ids)>=3:
                    for node in np.flatnonzero(domain[i]):
                        eligible=ids[clear(query[node],xy[ids])];eligible=eligible[np.argsort(np.linalg.norm(xy[eligible]-query[node],axis=-1))[:12]]
                        if len(eligible)<3:continue
                        try:out[i,node]=RBFInterpolator(xy[eligible],values[i,eligible],kernel='linear',smoothing=.001)(query[node:node+1])[0]
                        except (ValueError,np.linalg.LinAlgError):pass
        elif method=='temporal_linear':
            for n in range(N):
                ii=np.flatnonzero(mask[:,n] & ((times<=t+1e-10) if mode=='CAUSAL' else True))
                if not len(ii):continue
                if mode=='CAUSAL':out[i,n]=values[ii[-1],n]
                elif len(ii)>=2 and times[ii[0]]<=t<=times[ii[-1]]:
                    out[i,n]=[np.interp(t,times[ii],values[ii,n,k]) for k in range(2)]
        elif method in ['spacetime_idw','background_update']:
            allowed=(times[tt]<=t+1e-10) if mode=='CAUSAL' else np.ones(len(tt),bool)
            allowed &=domain[i,nn]
            sample=obsvalues[allowed] if method=='spacetime_idw' else obsvalues[allowed]-background[tt[allowed],nn[allowed]]
            delta=idw(np.c_[query,np.full(N,t*.4)],coords[allowed],sample,xy[nn[allowed]])
            if method=='background_update':out[i]=background[i]+np.nan_to_num(delta,nan=0.)
            else:out[i]=delta
        out[i,mask[i]]=values[i,mask[i]]
        out[i,~domain[i]]=np.nan
    return out

def run():
    init();hyd=np.load(OUT/'transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz');bg=np.load(OUT/'transient/S02_BACKGROUND_dx0.4_dt0.2_dry1mm_boundaryfix.npz');nodes=np.linspace(0,len(hyd['xy'])-1,220).astype(int);xy=hyd['xy'][nodes];time=hyd['times'][::2];ids=np.arange(0,len(hyd['times'])-2,2);target=np.array([(hyd['values'][i,nodes,2:4]+2*hyd['values'][i+1,nodes,2:4]+hyd['values'][i+2,nodes,2:4])/4 for i in ids]);background=np.array([(bg['values'][i,nodes,2:4]+2*bg['values'][i+1,nodes,2:4]+bg['values'][i+2,nodes,2:4])/4 for i in ids]);depth=(hyd['values'][ids[:,None],nodes[None,:],0]+hyd['values'][(ids+2)[:,None],nodes[None,:],0])/2;wet=depth>.001;target[~wet]=np.nan;starts=hyd['times'][ids];ends=hyd['times'][ids+2];availability=ends;camera_data={};observations=[];footprints=[];pathrows=[]
    for camera in ['FIXED','FORWARD','TURN']:
        folder=OUT/'transient/coupled_rk2'/camera
        if not (folder/'image_estimates_klt.npz').exists():estimate_klt(folder)
        ref=np.load(folder/'reference.npz');est=np.load(folder/'image_estimates_klt.npz');A=np.zeros_like(wet);B=np.zeros_like(wet);bv=np.full_like(target,np.nan)
        for j,(i,t) in enumerate(zip(ids,availability)):
            p0=np.c_[xy,hyd['values'][i,nodes,1]];p1=np.c_[xy,hyd['values'][i+2,nodes,1]];v0,_=visible(p0,ref['R'][j],ref['t'][j]);v1,_=visible(p1,ref['R'][j+1],ref['t'][j+1]);A[j]=v0&v1&wet[j]
            if np.isfinite(est['estimated_R'][j:j+2]).all():
                nominal=np.c_[xy,np.full(len(xy),.03)];ok,pix=visible(nominal,est['estimated_R'][j],est['estimated_t'][j]);ok1,_=visible(nominal,est['estimated_R'][j+1],est['estimated_t'][j+1]);flow=sample_flow(est,j,pix);endxy=backproject(pix+flow,est['estimated_R'][j+1],est['estimated_t'][j+1],.03);bv[j]=(endxy[:,:2]-xy)/(ends[j]-starts[j]);B[j]=ok&ok1&np.isfinite(bv[j]).all(-1)&wet[j];bv[j,~B[j]]=np.nan
            C=-ref['R'][j].T@ref['t'][j];pathrows.append(dict(camera_trajectory_id=camera,available_at_s=t,t_start_s=starts[j],t_end_s=ends[j],camera_x_m=C[0],camera_y_m=C[1],camera_z_m=C[2],ideal_visible_nodes=int(A[j].sum()),image_accepted_nodes=int(B[j].sum()),total_analysis_nodes=len(xy)))
        camera_data[camera]=(A,B,bv);footprints.append(A)
    # The known water-domain input is explicit. We reconstruct velocity only.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    edges={};links=[]
    for cell,tri in enumerate(hyd['triangles']):
        for a,b in [(0,1),(1,2),(2,0)]:
            key=tuple(sorted((int(tri[a]),int(tri[b]))))
            if key in edges:links.append((cell,edges[key]))
            else:edges[key]=cell
    links=np.array(links);main=np.zeros_like(wet);topology=[]
    for j,i in enumerate(ids):
        h=(hyd['values'][i,:,0]+hyd['values'][i+2,:,0])/2;active=h>.001;ok=active[links].all(1);e=links[ok];g=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(h),len(h))).tocsr();count,labels=connected_components(g,directed=False);sizes=np.bincount(labels[active],minlength=count);largest=int(sizes.argmax());domain=active&(labels==largest);main[j]=domain[nodes];topology.append(dict(time_s=availability[j],wet_components=int((sizes>0).sum()),main_component_cells=int(domain.sum()),excluded_other_wet_cells=int(active.sum()-domain.sum())))
    wet &=main;target[~wet]=np.nan
    for camera,(a,b,v) in camera_data.items():a &=wet;b &=wet;v[~b]=np.nan
    table(OUT/'reconstruction/topology_components.csv',topology);table(OUT/'reconstruction/trajectory_sampling_registry.csv',pathrows)
    rng=np.random.default_rng(config()['seed']);mechanisms=['R01_RANDOM','R02_SINGLE_PATH','R03_ASYNC_PATHS']+[f'R04_DEPTH_{s:g}' for s in [.08,.15,.25]];input_rows=[];metrics=[];gains=[];allpred=[];alltest=[];allobs=[];trialnames=[];methods=['background','nearest','idw','rbf','spacetime_idw','temporal_linear','background_update'];failed=[]
    # Two actual trajectories are interleaved in time, not co-located synchronous ROIs.
    selector=np.arange(len(availability))%2==0
    for kind in ['A_IDEAL_GEOMETRIC','B_IMAGE_ESTIMATED']:
        index=0 if kind.startswith('A') else 1;forward=camera_data['FORWARD'];turn=camera_data['TURN'];base=np.where(selector[:,None],forward[index],turn[index]);base_values=target.copy() if index==0 else np.where(selector[:,None,None],forward[2],turn[2]);random=rng.random(wet.shape)<.2
        for mechanism in mechanisms:
            if mechanism=='R01_RANDOM':mask=wet&random if index==0 else random&(forward[1]|turn[1]);values=target.copy() if index==0 else np.where(forward[1][...,None],forward[2],turn[2])
            elif mechanism=='R02_SINGLE_PATH':mask=forward[index].copy();values=target.copy() if index==0 else forward[2].copy()
            else:
                mask=base.copy();values=base_values.copy()
                if mechanism.startswith('R04'):mask &=depth<=float(mechanism.split('_')[-1])
            mask &=np.isfinite(values).all(-1);obs=np.where(mask[...,None],values,np.nan);test=wet&~mask;context=f'{kind}_{mechanism}';np.savez_compressed(OUT/'reconstruction'/(context+'_inputs.npz'),observed_values=obs,observed_mask=mask,known_water_domain_mask=wet,background_prediction=background,xy=xy,t_start=starts,t_end=ends,available_at=availability,depth_visibility_rule_m=float(mechanism.split('_')[-1]) if mechanism.startswith('R04') else np.nan)
            np.savez_compressed(OUT/'reconstruction'/(context+'_reference.npz'),target=target,test_mask=test,reference_depth_m=depth)
            for j,n in zip(*np.where(mask)):observations.append(dict(context=context,available_at_s=availability[j],t_start_s=starts[j],t_end_s=ends[j],world_x_m=xy[n,0],world_y_m=xy[n,1],u_m_s=obs[j,n,0],v_m_s=obs[j,n,1],input_type=kind,is_reconstructed=False))
            context_predictions={}
            for mode in ['CAUSAL','OFFLINE']:
                for method in methods:
                    pred,reused=cached_prediction(xy,availability,obs,mask,background,method,mode,wet,index==0);valid=test&np.isfinite(pred).all(-1);delta=pred[valid]-target[valid];error=np.linalg.norm(delta,axis=-1);n=int(valid.sum());metrics.append(dict(context=context,input_type=kind,mechanism=mechanism,mode=mode,method=method,n=n,test_targets=int(test.sum()),observation_coverage=float(mask.sum()/max(wet.sum(),1)),prediction_coverage=float(n/max(test.sum(),1)),epe_m_s=float(error.mean()) if n else None,u_rmse_m_s=float(np.sqrt(np.mean(delta[:,0]**2))) if n else None,v_rmse_m_s=float(np.sqrt(np.mean(delta[:,1]**2))) if n else None,status='PASS_LIMITED' if n else 'BLOCKED',computation_status='REUSED_EXACT_HASH' if reused else 'COMPUTED',target_type='NUMERICAL_INTERVAL_MEAN_DEPTH_AVERAGED_VELOCITY',topology='provided main wet component; all interpolation neighbor links reject solid-building crossing'))
                    allpred.append(pred.astype('f4'));alltest.append(test);allobs.append(mask);trialnames.append(context+'_'+mode+'_'+method);context_predictions[mode+'_'+method]=pred
            for mode in ['CAUSAL','OFFLINE']:
                a=context_predictions[mode+'_background'];b=context_predictions[mode+'_idw'];c=context_predictions[mode+'_background_update'];common=test&np.isfinite(a).all(-1)&np.isfinite(b).all(-1)&np.isfinite(c).all(-1);e=lambda p:float(np.linalg.norm(p[common]-target[common],axis=-1).mean()) if common.any() else None;ea,eb,ec=e(a),e(b),e(c);gains.append(dict(context=context,input_type=kind,mechanism=mechanism,mode=mode,common_n=int(common.sum()),background_epe_m_s=ea,spatial_idw_epe_m_s=eb,visual_model_update_epe_m_s=ec,gain_over_background_m_s=ea-ec if ea is not None else None,gain_over_spatial_idw_m_s=eb-ec if eb is not None else None,improved_over_background=bool(ec<ea) if ea is not None else False))
            print('RECON_CONTEXT',context,'observed',int(mask.sum()),'heldout',int(test.sum()),flush=True)
    table(OUT/'reconstruction/reconstruction_metrics.csv',metrics);table(OUT/'reconstruction/causal_offline_comparison.csv',gains);table(OUT/'reconstruction/mobile_observations.parquet',observations)
    xr.Dataset(dict(prediction=(('trial','time','node','component'),np.array(allpred)),reference_target=(('time','node','component'),target),background_prediction=(('time','node','component'),background),test_mask=(('trial','time','node'),np.array(alltest)),input_mask=(('trial','time','node'),np.array(allobs)),world_xy=(('node','component'),xy),t_start=('time',starts),t_end=('time',ends),available_at=('time',availability)),coords=dict(trial=trialnames),attrs=dict(source_class='RECONSTRUCTED',methods_frozen=False,baseline_protocol='six initial baselines; background_update is a retrospective standard residual baseline, no blind independent efficacy claim',causal_rule='observation available_at <= evaluation available_at; pose filter uses no future frames',reference_simulation='S02',background='ANUGA independently run with peakQ.08 instead of.10, n.03 instead of.02',not_real_hydraulic_truth=True,topology='provided main-water component; static-wall direct links rejected; water-domain recovery is not evaluated')).to_zarr(OUT/'reconstruction/reconstruction_predictions.zarr',mode='w',zarr_format=2)
    xr.Dataset(dict(ideal_footprint=(('trajectory','time','node'),np.array(footprints)),world_xy=(('node','component'),xy),t_start=('time',starts),t_end=('time',ends)),coords=dict(trajectory=['FIXED','FORWARD','TURN'])).to_zarr(OUT/'reconstruction/observation_footprints.zarr',mode='w',zarr_format=2)
    dump(OUT/'reconstruction/reconstruction_splits.json',dict(development='S01; no S02 target parameter fitting',evaluation='S02 same hydraulic simulation with actual camera trajectories; spatial/time holdouts, no cross-hydraulic generalization claim',availability='t_end not midpoint',R01='random historical control, not a mobile camera',R04='explicit synthetic depth-correlated visibility; not empirical vehicle access law',background_perturbation_frozen=True))
    real=[r for r in gains if r['input_type']=='B_IMAGE_ESTIMATED' and r['mode']=='CAUSAL' and r['common_n']>0];dump(OUT/'reports/observation_value_report.json',dict(status='PASS_LIMITED' if real else 'BLOCKED',actual_contexts=len(mechanisms)*2,actual_trials=len(metrics),actual_image_causal_contexts=len(real),image_causal_improvements_over_background=sum(r['improved_over_background'] for r in real),comparisons=gains,conclusion='Actual image-value gains or deterioration reported by context; ideal observations and noisy visual observations kept separate; no forced positive result',not_dense_real_field_truth=True))
if __name__=='__main__':run()
