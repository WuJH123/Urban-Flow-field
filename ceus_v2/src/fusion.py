"""Sparse Gaussian residual fusion with interval H, map graph and shared clip bias.

Reference wet masks are used ONLY by the evaluation function. All priors and
operators for the map-assisted proxy use static map or background information.
"""
from .common import *
from scipy import sparse
from scipy.sparse.linalg import cg,LinearOperator
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from shapely.geometry import Polygon,LineString
import shapely

def interval_weights(times,a,b):
    if a<times[0]-1e-8 or b>times[-1]+1e-8 or b<=a:raise ValueError('Unsupported interval')
    cuts=np.r_[a,times[(times>a)&(times<b)],b];w=np.zeros(len(times))
    for x,y in zip(cuts[:-1],cuts[1:]):
        mid=(x+y)/2;r=min(max(np.searchsorted(times,mid),1),len(times)-1);f=(mid-times[r-1])/(times[r]-times[r-1]);w[r-1]+=(y-x)*(1-f)/(b-a);w[r]+=(y-x)*f/(b-a)
    return np.flatnonzero(w),w[w>0]

def map_geometry():
    b=load(V11/'spatial/model_buildings.npz');polys=[Polygon(b['coordinates'][b['indptr'][i]:b['indptr'][i+1]]).buffer(0) for i in range(len(b['height_m']))];geo=json.loads((V11/'transient/domain_geometry.json').read_text());return shapely.union_all(polys),Polygon(geo['boundary'],geo['holes']).buffer(0)

def allowed(a,b,geometry):
    buildings,domain=geometry;line=LineString([a,b]);return domain.covers(line) and not buildings.intersects(line)

def state(h,bg,nodes=120):
    xy=h['xy'];inds=np.arange(len(xy))[::max(1,int(np.ceil(len(xy)/nodes)))];ts=np.arange(0,181,2.);idx=np.searchsorted(h['times'],ts);return xy[inds],ts,h['values'][idx][:,inds],bg['values'][idx][:,inds],inds

def observation_operator(obs,xy,ts,geometry,topology=True,interval=True):
    tr=cKDTree(xy);rr=[];cc=[];vv=[];retained=[];nt=len(ts);nx=len(xy)
    for row in obs.itertuples():
        point=np.array([row.world_x_m,row.world_y_m]);dist,ids=tr.query(point,k=min(4,nx));ids=np.atleast_1d(ids);dist=np.atleast_1d(dist);ok=np.array([allowed(point,xy[j],geometry) for j in ids]) if topology else np.ones(len(ids),bool)
        if not ok.any():continue
        ids=ids[ok];dist=dist[ok];sw=1/np.maximum(dist,.25)**2;sw/=sw.sum()
        if interval:ti,tw=interval_weights(ts,row.t_start_s,row.t_end_s)
        else:ti=np.array([np.argmin(abs(ts-row.time_s))]);tw=np.ones(1)
        k=len(retained);retained.append(row.Index)
        for i,weight in zip(ti,tw):
            for j,sweight in zip(ids,sw):rr.append(k);cc.append(i*nx+j);vv.append(weight*sweight)
    return sparse.csr_matrix((vv,(rr,cc)),shape=(len(retained),nt*nx)),obs.loc[retained].reset_index(drop=True)

def graph_precision(xy,ts,geometry,ls=8,lt=10,topology=True):
    nx=len(xy);nt=len(ts);tr=cKDTree(xy);d,ids=tr.query(xy,k=min(7,nx));edges=set();rows=[];cols=[];values=[]
    for i in range(nx):
        for j in ids[i,1:]:
            j=int(j);a,b=min(i,j),max(i,j)
            if (a,b) in edges or (topology and not allowed(xy[a],xy[b],geometry)):continue
            edges.add((a,b));w=np.exp(-np.linalg.norm(xy[a]-xy[b])/ls);k=len(rows)//2;rows.extend([k,k]);cols.extend([a,b]);values.extend([np.sqrt(w),-np.sqrt(w)])
    e=sparse.csr_matrix((values,(rows,cols)),shape=(len(edges),nx));lap=e.T@e
    dt=np.median(np.diff(ts));et=sparse.diags([-np.ones(nt-1),np.ones(nt-1)],[0,1],shape=(nt-1,nt))*lt/dt
    return sparse.kron(sparse.eye(nt),lap)+sparse.kron(et.T@et,sparse.eye(nx)),edges

def learn():
    p=V11/'motion/surface_velocity_observations.parquet'
    if not p.exists():
        candidates=list((V11/'motion').glob('*.parquet'));p=next(q for q in candidates if 'observation' in q.name)
    o=pd.read_parquet(p);o=o[o.hydraulic_scenario_id=='C_H04'];rows=[]
    for clip,g in o.groupby('clip_id'):
        r=load(V11/'motion'/clip/'reference.npz');ref=r['grid_material_velocity'][g.pair_index.to_numpy(int),g.sample_index.to_numpy(int)];err=g[['u_surface_m_s','v_surface_m_s']].to_numpy()-ref
        for q,e in zip(g.correlation,err):rows.append([q,*e])
    a=np.asarray(rows);bias=np.median(a[:,1:],axis=0);bins=[]
    for lo,hi in [(0,.6),(.6,.8),(.8,1.01)]:
        e=a[(a[:,0]>=lo)&(a[:,0]<hi),1:]-bias;var=np.mean(e**2,axis=0) if len(e) else np.mean((a[:,1:]-bias)**2,axis=0);bins.append(dict(lo=lo,hi=hi,n=len(e),variance=np.maximum(var,.01**2)))
    h=load(V11/'transient/C_H04_dx3_dt1_cfl0.9.npz');b=load(V11/'transient/C_H04_BG_dx3_dt1_cfl0.9.npz');m=h['values'][:,:,0]>.001;var=float(np.mean((h['values'][:,:,2:4]-b['values'][:,:,2:4])[m]**2))
    model=dict(training_scenario='C_H04',bias=bias,bins=bins,background_variance=max(var,.01**2),shared_variance=np.maximum(np.var(a[:,1:],axis=0)*.1,.01**2),calibrated_probability=False,hyperparameters=dict(ls=8,lt=10,lambda_g=.1),hyperparameter_status='frozen protocol candidates, fixed central values; no test optimization')
    dump(OUT/'configs/frozen_fusion_model.json',model);return clean(model)

def solve(H,o,bg,xy,ts,geometry,model,method):
    nx=len(xy);nt=len(ts);n=nx*nt;v=o[['u_surface_m_s','v_surface_m_s']].to_numpy();b=bg[:,:,2:4].reshape(n,2);res=v-H@b;bias=np.asarray(model['bias']);var=np.ones((len(o),2))
    for bin in model['bins']:
        m=(o.correlation>=bin['lo'])&(o.correlation<bin['hi']);var[m]=bin['variance']
    if method=='no_reliability':var[:]=np.mean(var,axis=0);bias=np.zeros(2)
    res=res-bias;top=method!='no_topology';P,edges=graph_precision(xy,ts,geometry,topology=top);P=(sparse.eye(n)+.1*P)/model['background_variance']
    if method=='residual':P=sparse.eye(n)/model['background_variance']
    clips,group=np.unique(o.clip_id,return_inverse=True);Z=sparse.csr_matrix((np.ones(len(o)),(np.arange(len(o)),group)),shape=(len(o),len(clips)));A=sparse.hstack([H,Z],format='csr');pred=[];diagnostic=[]
    for c in range(2):
        Rinv=1/np.maximum(var[:,c],1e-6);prior=sparse.block_diag([P,sparse.eye(len(clips))/model['shared_variance'][c]],format='csr');Q=prior+A.T@sparse.diags(Rinv)@A;rhs=A.T@(Rinv*res[:,c]);diag=Q.diagonal();pre=LinearOperator(Q.shape,matvec=lambda x:x/diag);x,info=cg(Q,rhs,M=pre,rtol=1e-7,maxiter=1000);pred.append(b[:,c]+x[:n]);diagnostic.append(dict(component=c,cg_info=int(info),normal_relative_residual=float(np.linalg.norm(Q@x-rhs)/max(np.linalg.norm(rhs),1e-12))))
    return np.stack(pred,-1).reshape(nt,nx,2),diagnostic

def interpolation(o,xy,ts,method):
    p=o[['world_x_m','world_y_m']].to_numpy();t=o.time_s.to_numpy();v=o[['u_surface_m_s','v_surface_m_s']].to_numpy();out=[]
    for ti in ts:
        dist=np.linalg.norm(xy[:,None]-p[None],axis=-1);st=np.sqrt(dist**2+(.3*(ti-t)[None])**2);rank=np.argsort(st,axis=1)[:,:12];d=np.take_along_axis(st,rank,axis=1);w=1/np.maximum(d,.25)**2
        if method=='nearest':z=v[rank[:,0]]
        elif method=='rbf':
            ids=np.argsort(abs(t-ti))[:min(120,len(t))];_,unique=np.unique(p[ids],axis=0,return_index=True);ids=ids[unique];z=RBFInterpolator(p[ids],v[ids],neighbors=min(12,len(ids)),smoothing=.1,kernel='linear',degree=0)(xy)
        elif method=='gp':
            ids=np.argsort(abs(t-ti))[:min(100,len(t))];train=np.c_[p[ids]/8,t[ids,None]/10];test=np.c_[xy/8,np.full(len(xy),ti/10)];K=np.exp(-np.linalg.norm(train[:,None]-train[None],axis=-1))+.05*np.eye(len(ids));cross=np.exp(-np.linalg.norm(test[:,None]-train[None],axis=-1));z=cross@np.linalg.solve(K,v[ids])
        else:
            if method=='idw':ids=np.argsort(abs(t-ti))[:min(80,len(t))];s=np.argsort(dist[:,ids],axis=1)[:,:12];rank=ids[s];d=np.take_along_axis(dist,rank,1);w=1/np.maximum(d,.25)**2
            z=np.einsum('nk,nkc->nc',w,v[rank])/w.sum(1,keepdims=True)
        out.append(z)
    return np.asarray(out)

def run():
    model=learn();geometry=map_geometry();allobs=pd.read_parquet(OUT/'data_processed/new_mobile_observations.parquet');rows=[];diags=[]
    for case in ['CEUS_H06','CEUS_H07']:
        p=OUT/'experiments/hydrodynamics/city/transient';h=load(p/f'{case}_dx3_dt1_cfl0.9.npz');b=load(p/f'{case}_BG_dx3_dt1_cfl0.9.npz');xy,ts,target,bg,ids=state(h,b);o=allobs[allobs.hydraulic_scenario_id==case].copy();o=o[np.isfinite(o[['world_x_m','world_y_m','u_surface_m_s','v_surface_m_s']]).all(1)];o=o.iloc[::max(1,int(np.ceil(len(o)/1200)))]
        for mechanism in ['ALL','FIXED','REVISIT','ASYNC','LOW_QUALITY']:
            oo=o.copy()
            if mechanism in ['FIXED','REVISIT']:oo=oo[oo.camera_path_id==mechanism]
            if mechanism=='ASYNC':oo=oo[[{15:'FORWARD',45:'TURN',80:'FIXED',135:'REVISIT'}.get(int(t),'')==p for t,p in zip(np.floor(oo.t_start_s),oo.camera_path_id)]]
            if mechanism=='LOW_QUALITY':oo=oo[oo.correlation<.7]
            if len(oo)<4:rows.append(dict(case=case,mechanism=mechanism,method='ALL',status='NO_OBSERVATIONS',n_observations=len(oo)));continue
            # Observation cap depends only on counts, never reference errors.
            oo=oo.iloc[::max(1,int(np.ceil(len(oo)/500)))];H,q=observation_operator(oo,xy,ts,geometry);np.savez_compressed(OUT/f'experiments/fusion/{case}_{mechanism}_target.npz',xy=xy,times=ts,target=target[:,:,2:4],reference_wet=target[:,:,0]>.001,background=bg[:,:,2:4],source_cell_ids=ids)
            table(OUT/f'experiments/fusion/{case}_{mechanism}_input.parquet',q);sparse.save_npz(OUT/f'experiments/fusion/{case}_{mechanism}_H.npz',H)
            methods=['background','nearest','idw','stidw','rbf','gp','residual','topology_fusion','no_reliability','no_time_support','no_topology'] if mechanism=='ALL' else ['background','topology_fusion']
            preds={}
            for method in methods:
                if method=='background':pred=bg[:,:,2:4]
                elif method in ['nearest','idw','stidw','rbf','gp']:pred=interpolation(q,xy,ts,method)
                else:
                    HH,qq=observation_operator(oo,xy,ts,geometry,topology=method!='no_topology',interval=method!='no_time_support');pred,d=solve(HH,qq,bg,xy,ts,geometry,model,method);diags.extend(dict(case=case,mechanism=mechanism,method=method,**x) for x in d)
                preds[method]=pred;wet=target[:,:,0]>.001;err=np.linalg.norm(pred-target[:,:,2:4],axis=-1);e=err[wet];speed=np.linalg.norm(target[:,:,2:4],axis=-1);bgerr=np.linalg.norm(bg[:,:,2:4]-target[:,:,2:4],axis=-1)
                rows.append(dict(case=case,mechanism=mechanism,method=method,status='COMPUTED',mode='MAP_ASSISTED_SYNTHETIC_PROXY',n_observations=len(q),n_evaluation=int(wet.sum()),EPE_m_s=np.mean(e),p95_m_s=np.quantile(e,.95),component_RMSE_m_s=np.sqrt(np.mean((pred[wet]-target[:,:,2:4][wet])**2)),background_EPE_m_s=np.mean(bgerr[wet]),gain_fraction=1-np.mean(e)/np.mean(bgerr[wet]),reference_mask_consumed_by_fusion=False,causal=False,quantity='synthetic control u_surface=u_bar; not real conversion'))
                print('FUSION',case,mechanism,method,rows[-1]['EPE_m_s'],flush=True)
            np.savez_compressed(OUT/f'experiments/fusion/{case}_{mechanism}_predictions.npz',**preds)
    table(OUT/'tables/fusion_metrics.csv',rows);table(OUT/'validation/fusion_solver_residuals.csv',diags)
    dump(OUT/'validation/fusion_scope.json',dict(algorithm='Gaussian residual MAP with heteroscedastic diagonal R and shared clip latent offsets, static-map graph space/time precision',spatial_operator='four inverse-distance coarse nodes, barriers enforced; footprint approximation, not exact IA integral',time_operator='exact integration of piecewise-linear state over recorded frame interval',reference_wet_in_fusion=False,physical_divergence_penalty='NOT_IMPLEMENTED: residual graph is not mass-conservation',real_world_gain='not established by synthetic tests',online_prediction='not claimed; offline asynchronous smoothing',independent_test=['CEUS_H06','CEUS_H07'],regression_only='C_H05'))
if __name__=='__main__':run()
