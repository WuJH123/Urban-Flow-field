"""Frozen controlled second street network and limited native-grid checks."""
from .core import *
from shapely.geometry import Polygon,LineString
from ceus_v22.src.city_experiments import field_at,observations
from ceus_v22.src.value_core import geometry_cache,integrated_sample,predict
import os

def models():
    import yaml
    protocol=yaml.safe_load((OUT/'metadata/final_research_protocol.yaml').read_text(encoding='utf8'))
    p=protocol['independent'];root=OUT/'experiments/controlled_city';(root/'transient').mkdir(parents=True,exist_ok=True);(root/'spatial').mkdir(exist_ok=True)
    geo=dict(boundary=[[0,0],[80,0],[80,25],[80,35],[80,60],[0,60],[0,35],[0,25]],holes=p['holes'])
    dump(root/'transient/domain_geometry.json',geo)
    dump(root/'spatial/model_domain.json',dict(local_to_epsg2154_rotation=[[1,0],[0,1]],local_to_epsg2154_origin_m=[0,0],scope='controlled planar street geometry, not georeferenced city'))
    xs=np.linspace(-5,85,91);ys=np.linspace(-5,65,71);xx,yy=np.meshgrid(xs,ys);np.savez_compressed(root/'spatial/terrain_samples.npz',xs=xs,ys=ys,elevation_m=100-.003*xx+.0005*yy,model_origin=[0,0],model_rotation=np.eye(2))
    source=(OLD/'src/city_worker.py').read_text(encoding='utf8')
    source=source.replace("            raise ValueError(h)","            if h=='J01':return .03+.26*max(0,1-abs(t-65)/45)\n            if h=='J02':return .03+.18*max(0,1-abs(t-45)/25)+.28*max(0,1-abs(t-125)/30)\n            raise ValueError(h)")
    worker=OUT/'src/final_hydro_worker.py';worker.write_text(source,encoding='utf8');jobs=[]
    for h in ['J01','J02']:
        jobs.append(dict(id=f'{h}_ref',history=h,dx=3,n=.03,amplitude=1.,lag=0.))
        for kind in ['amplitude','roughness']:
            for m in [0,1,2]:jobs.append(dict(id=f'{h}_{kind}_m{m}',history=h,dx=3,n=[.05,.04,.06][m] if kind=='roughness' else .03,amplitude=[.8,.7,.9][m] if kind=='amplitude' else 1.,lag=0.))
    dump(OUT/'configs/independent_jobs.json',jobs)
    env={**os.environ,'HYDROFLOW_CITY_OUTPUT':str(root),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    for job in jobs:
        if (root/f'transient/{job["id"]}_dx3_dt1_cfl0.9.npz').exists():continue
        cfg=OUT/'configs/running_job.json';dump(cfg,job)
        with (OUT/f'logs/{job["id"]}.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(worker),str(cfg)],stdout=f,stderr=subprocess.STDOUT,env=env)
        if r.returncode:raise RuntimeError('New native PDE solve failed '+job['id'])
        print('NEW_NATIVE_MODEL',job['id'],flush=True)
    return root,Polygon(geo['boundary'],geo['holes'])

def run():
    init();root,dom=models();model=json.loads((OLD/'configs/frozen_value_model.json').read_text(encoding='utf8'));dev=pd.read_parquet(ROOT/'ceus_v21/experiments/attribution/development_residuals.parquet');dev=dev[dev.tier=='O5'];rows=[];diagnostics=[]
    for h in ['J01','J02']:
        for kind in ['amplitude','roughness']:
            b=load(root/f'transient/{h}_{kind}_m0_dx3_dt1_cfl0.9.npz');ref=load(root/f'transient/{h}_ref_dx3_dt1_cfl0.9.npz');ids=np.arange(0,len(b['xy']),int(np.ceil(len(b['xy'])/60)));xy=b['xy'][ids];ts=np.arange(0,181,2.);bg=field_at(b,xy,ts,dom);target=field_at(ref,xy,ts,dom);ens=np.stack([field_at(load(root/f'transient/{h}_{kind}_m{m}_dx3_dt1_cfl0.9.npz'),xy,ts,dom)[:,:,2:4] for m in [0,1,2]]);tw=np.full(len(ts),2.);tw[[0,-1]]=1;w=tw[:,None]*b['area'][ids][None]*(bg[:,:,0]>.002);geo=geometry_cache(xy,dom,8.)
            planned={st:observations(xy,ts,bg,dom,st,24,'effective','empirical',dev,2304)[0] for st in ['fixed','moving']};n=min(60,*[len(q) for q in planned.values()])
            for st,q in planned.items():
                q=q.iloc[np.linspace(0,len(q)-1,n).astype(int)].copy()
                for quality in ['ideal','empirical']:
                    y=integrated_sample(target[:,:,2:4],ts,q.t_start_s.to_numpy(),q.t_end_s.to_numpy(),q.node_id.to_numpy(int))+(0 if quality=='ideal' else q[['err_u','err_v']].to_numpy());observable=q[['node_id','t_start_s','t_end_s','clip_id','correlation']].copy();observable[['u_surface_m_s','v_surface_m_s']]=y;preds={}
                    for method in ['V1','V2']:
                        pred,score=predict(bg[:,:,2:4],ens,xy,ts,observable,w,geo,model,method);preds[method]=pred;file=f'independent/{h}_{kind}_{st}_{quality}'
                        rows.append(dict(history=h,kind=kind,strategy=st,quality=quality,method=method,n_observations=n,spatial_coverage=q.node_id.nunique()/len(xy),**decomposition(bg[:,:,2:4],target[:,:,2:4],pred,w),array_file='experiments/'+file+'.npz',evidence='C controlled independent street geometry; not independent real city',inference='OFFLINE'))
                    save(file,background=bg[:,:,2:4],reference=target[:,:,2:4],weights=w,xy=xy,times=ts,obs_y=y,obs_nodes=q.node_id.to_numpy(),obs_start=q.t_start_s.to_numpy(),obs_end=q.t_end_s.to_numpy(),**preds)
            diagnostics.append(dict(history=h,kind=kind,model_file=str((root/f'transient/{h}_{kind}_m0_dx3_dt1_cfl0.9.npz').relative_to(OUT)),sha256=sha(root/f'transient/{h}_{kind}_m0_dx3_dt1_cfl0.9.npz'),max_mass_error_m3=np.max(abs(b['mass_balance'][:,3])),min_depth_m=np.min(b['mass_balance'][:,4]),cells=len(b['xy'])))
            print('INDEPENDENT_FUSION',h,kind,flush=True)
    tab('independent_geospatial_validation',rows);tab('new_native_model_diagnostics',diagnostics);image_chain(root,dom)
    grid_checks()

def image_chain(root,dom):
    """Actual raster NCC, translating orthographic camera; known pose control only."""
    import cv2
    from .image_math import ncc
    from scipy.spatial import cKDTree
    z=load(root/'transient/J01_ref_dx3_dt1_cfl0.9.npz');tree=cKDTree(z['xy']);rng=np.random.default_rng(2304);s=.1;dt=.25;origin=np.array([20.,18.]);camera_delta=np.array([.1,0.]);xy=rng.uniform([18,16],[56,46],(14000,2));inside=np.array([dom.contains(__import__('shapely').geometry.Point(p)) for p in xy]);xy=xy[inside];ids=tree.query(xy)[1];vel=z['values'][65,ids,2:4];wet=z['values'][65,ids,0]>.002;xy=xy[wet];vel=vel[wet];frames=[]
    for k in [0,1]:
        im=np.full((240,320),35,np.uint8);uv=(xy+vel*k*dt-origin-camera_delta*k)/s
        for p in uv:
            if 2<p[0]<318 and 2<p[1]<238:cv2.circle(im,tuple(np.rint(p).astype(int)),1,220,-1)
        cv2.imwrite(str(OUT/f'figures/independent_image_{k}.png'),im);frames.append(im)
    grid=np.array([(x,y) for y in range(28,212,16) for x in range(28,292,16)]);flow,cc=ncc(frames[0],frames[1],grid,24,12);world=origin+grid*s;ids=tree.query(world)[1];reference=z['values'][65,ids,2:4];valid=np.array([dom.contains(__import__('shapely').geometry.Point(p)) for p in world])&(z['values'][65,ids,0]>.002)&np.isfinite(flow).all(1)&(cc>=.6);unc=flow*s/dt;comp=(flow*s+camera_delta)/dt;file=save('independent/image_chain',grid=grid,reference=reference,uncompensated=unc,known_camera_compensated=comp,valid=valid,correlation=cc,scale_m_per_px=s,dt_s=dt,camera_delta_m=camera_delta)
    tab('independent_image_chain',[dict(method=k,n=int(valid.sum()),EPE=np.linalg.norm(p-reference,axis=1)[valid].mean() if valid.any() else np.nan,array_file=file,scope='actual NCC raster pipeline; translating orthographic known-camera control; not estimated PnP or field imagery') for k,p in [('uncompensated',unc),('known_camera_compensated',comp)]])

def grid_checks():
    """Complement historical roughness grids with amplitude background native models."""
    from ceus_v22.src.city_experiments import context
    model=json.loads((OLD/'configs/frozen_value_model.json').read_text(encoding='utf8'));rows=[]
    # Native references are already available at all three resolutions. Run only missing amplitude backgrounds.
    root=OUT/'experiments/grid_city';(root/'spatial').mkdir(parents=True,exist_ok=True);(root/'transient').mkdir(exist_ok=True)
    for folder,names in [('spatial',['terrain_samples.npz','model_domain.json']),('transient',['domain_geometry.json'])]:
        for name in names:shutil.copy2(OLD/'experiments/city'/folder/name,root/folder/name)
    for h in ['H08','H09']:
        xy,ts,bg,ens,w,dom=context(h,'amplitude');geo=geometry_cache(xy,dom,8.)
        for dx in [3,1.5,1]:
            if dx==3:bp=OLD/f'experiments/city/transient/{h}_amplitude_m0_dx3_dt1_cfl0.9.npz'
            else:
                job=dict(id=f'{h}_amplitude_m0',history=h,dx=dx,n=.03,amplitude=.8,lag=0.)
                bp=root/f'transient/{job["id"]}_dx{dx:g}_dt1_cfl0.9.npz'
                if not bp.exists():
                    cfg=OUT/'configs/running_grid_job.json';dump(cfg,job)
                    with (OUT/f'logs/grid_{h}_{dx}.log').open('w') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OLD/'src/city_worker.py'),str(cfg)],env={**os.environ,'HYDROFLOW_CITY_OUTPUT':str(root),'OMP_NUM_THREADS':'1'},stdout=f,stderr=subprocess.STDOUT)
                    if r.returncode:raise RuntimeError('native grid background solve failed')
            finebg=field_at(load(bp),xy,ts,dom)[:,:,2:4];target=field_at(load(OLD/f'experiments/city/transient/{h}_ref_dx{dx:g}_dt1_cfl0.9.npz'),xy,ts,dom)[:,:,2:4]
            # Identical observations across mesh: coarse schedule AND coarse known-reference interval values, external fixed observation experiment.
            for st in ['fixed','moving']:
                qz=load(OLD/f'experiments/value/{h}_amplitude_dx3_{st}_r24_effective_ideal.npz');q=pd.DataFrame(dict(node_id=qz['obs_nodes'],t_start_s=qz['obs_start'],t_end_s=qz['obs_end'],clip_id=qz['obs_clip'],correlation=qz['obs_correlation'],u_surface_m_s=qz['obs_y'][:,0],v_surface_m_s=qz['obs_y'][:,1]));preds={}
                for method in ['V1','V2']:
                    pred,_=predict(finebg,ens,xy,ts,q,w,geo,model,method);preds[method]=pred;file=f'grid/{h}_amplitude_dx{dx:g}_{st}';rows.append(dict(history=h,kind='amplitude',dx=dx,strategy=st,method=method,**decomposition(finebg,target,pred,w),array_file='experiments/'+file+'.npz',support='same geographic target, weights, time and coarse-source observations; independent native reference/background grids; coarse ensemble covariance held fixed'))
                save(file,reference=target,background=finebg,weights=w,xy=xy,times=ts,obs_y=qz['obs_y'],obs_nodes=qz['obs_nodes'],**preds)
            print('GRID_NATIVE',h,dx,flush=True)
    tab('grid_robustness_final',rows)
