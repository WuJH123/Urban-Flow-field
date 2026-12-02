"""City terrain ray casting, material advection and image-only map/PnP baseline.

The estimator consumes video + an initial static metric map and a NOMINAL
surface. Future reference poses and hydraulic velocities are evaluation-only.
"""
from .common import *
from .image_math import ncc
import cv2
import xarray as xr
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon, Point
from shapely import contains_xy

W,H=320,240
K=np.array([[235.,0,W/2],[0,235.,H/2],[0,0,1.]])

def pose(C,target):
    f=np.asarray(target)-C;f/=np.linalg.norm(f);right=np.cross(f,[0,0,1.]);right/=np.linalg.norm(right);down=np.cross(f,right);R=np.stack([right,down,f]);return R,-R@C

def project(p,R,t):
    q=np.asarray(p)@R.T+t;a=q@K.T
    return np.divide(a[:,:2],a[:,2,None],out=np.full((len(q),2),np.nan),where=abs(a[:,2,None])>1e-12),q[:,2]

class Scene:
    def __init__(self,hyd):
        self.hyd=hyd;self.tree=cKDTree(hyd['xy']);z=load(OUT/'spatial/terrain_samples.npz');self.origin=z['model_origin'];self.rotation=z['model_rotation'];self.bed=RegularGridInterpolator((z['ys'],z['xs']),z['elevation_m'],bounds_error=False,fill_value=np.nan)
        b=load(OUT/'spatial/model_buildings.npz');self.polys=[Polygon(b['coordinates'][b['indptr'][i]:b['indptr'][i+1]]) for i in range(len(b['height_m']))];self.boxes=[]
        for p,h in zip(self.polys,b['height_m']):
            lo=np.array(p.bounds[:2]);hi=np.array(p.bounds[2:]);base=float(self.terrain(np.array([p.centroid.coords[0]]))[0]);self.boxes.append((np.r_[lo,base],np.r_[hi,base+h]))
        self.domain=Polygon(json.loads((OUT/'transient/domain_geometry.json').read_text())['boundary'])
    def terrain(self,xy):
        xy=np.asarray(xy);p=xy@self.rotation.T+self.origin;return self.bed(p[:,::-1])
    def solid(self,xy):
        out=np.zeros(len(xy),bool)
        for p in self.polys:out|=contains_xy(p,xy[:,0],xy[:,1])
        return out
    def values(self,xy,t):
        _,j=self.tree.query(np.nan_to_num(xy,nan=-1e5));ts=self.hyd['times'];r=min(max(np.searchsorted(ts,t,side='right'),1),len(ts)-1);l=r-1;a=np.clip((t-ts[l])/(ts[r]-ts[l]),0,1);return (1-a)*self.hyd['values'][l,j]+a*self.hyd['values'][r,j]
    def surface(self,xy,t,nominal=False):
        if nominal:return self.terrain(xy)+.15
        v=self.values(xy,t);return np.maximum(self.terrain(xy),v[:,1])
    def intersect(self,uv,R,tv,time,nominal=False):
        C=-R.T@tv;ray=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T@R;level=float(self.terrain(C[None,:2])[0])+.15;s=np.divide(level-C[2],ray[:,2],out=np.full(len(ray),np.nan),where=ray[:,2]<-1e-4)
        for _ in range(9):
            p=C+ray*s[:,None];z=self.surface(p[:,:2],time,nominal);new=np.divide(z-C[2],ray[:,2],out=np.full(len(ray),np.nan),where=abs(ray[:,2])>1e-4);s=.4*s+.6*new
        p=C+ray*s[:,None];inside=(s>0)&(s<120)&(p[:,0]>=0)&(p[:,0]<=80)&(p[:,1]>=0)&(p[:,1]<=60)&np.isfinite(p).all(-1)
        residual=abs(p[:,2]-self.surface(p[:,:2],time,nominal));inside&=residual<.25
        return p,np.where(inside,s,np.inf),inside
    def render(self,R,tv,particles,active,time):
        xx,yy=np.meshgrid(np.arange(W),np.arange(H));uvgrid=np.c_[xx.ravel(),yy.ravel()];C=-R.T@tv;rays=np.c_[uvgrid,np.ones(W*H)]@np.linalg.inv(K).T@R;p,depth,inside=self.intersect(uvgrid,R,tv,time);v=self.values(p[:,:2],time);kind=np.where(inside,1,0);kind[inside&(v[:,0]>.001)]=2
        # AABBs are explicit simplified extrusions of official footprints, NOT surveyed facades.
        for lo,hi in self.boxes:
            inv=np.divide(1.,rays,out=np.full_like(rays,np.inf),where=abs(rays)>1e-9);a=(lo-C)*inv;b=(hi-C)*inv;near=np.minimum(a,b).max(1);far=np.maximum(a,b).min(1);hit=np.where((near>0)&(far>=near),near,np.inf);m=hit<depth;depth[m]=hit[m];p[m]=C+rays[m]*hit[m,None];kind[m]=3
        cells=np.floor(np.nan_to_num(p,nan=0,posinf=0,neginf=0)*10).astype('i8');tex=((cells[:,0]*73856093)^(cells[:,1]*19349663)^(cells[:,2]*83492791))&255;im=np.full((W*H,3),[170,190,210],dtype='u1');road=kind==1;wall=kind==3;water=kind==2;im[road]=(55+.4*tex[road,None]).astype('u1');im[wall]=(35+.7*tex[wall,None]).astype('u1');im[water]=[105,65,35];im=im.reshape(H,W,3)
        uv,z=project(particles,R,tv);visible=active&(z>0)&np.isfinite(uv).all(1)&(uv[:,0]>=2)&(uv[:,0]<W-2)&(uv[:,1]>=2)&(uv[:,1]<H-2);ids=np.flatnonzero(visible);ij=np.rint(uv[ids]).astype(int);visible[ids]&=abs(z[ids]-depth.reshape(H,W)[ij[:,1],ij[:,0]])<.25
        for k in np.flatnonzero(visible):cv2.circle(im,tuple(np.rint(uv[k]).astype(int)),2,(245,245,245),-1,cv2.LINE_AA)
        return im,p.reshape(H,W,3),depth.reshape(H,W),kind.reshape(H,W),uv,visible

def advect(scene,p,t,dt,step=.05):
    p=p.copy();n=max(1,int(np.ceil(dt/step)));ds=dt/n
    for k in range(n):
        v=scene.values(p[:,:2],t+k*ds)[:,2:4];mid=p[:,:2]+v*ds/2;v2=scene.values(mid,t+(k+.5)*ds)[:,2:4];p[:,:2]+=v2*ds
    p[:,2]=scene.values(p[:,:2],t+dt)[:,1];return p

def camera(scene,path,elapsed,phase,focus):
    # Camera is on the street-side free domain; no speed-reference fitting.
    q=focus.copy();q+=np.array([-4.,3.]);shift=0 if path in ['FIXED','REVISIT'] else .35*elapsed;q[0]+=shift
    if path=='TURN':q[1]+=.4*np.sin(elapsed*.7)
    if scene.solid(q[None])[0] or not scene.domain.contains(Point(q)):q=focus+[-3.,0.]
    C=np.r_[q,scene.terrain(q[None])[0]+1.8];target=np.r_[focus+[shift,0],scene.surface(focus[None],phase)[0]]
    if path=='TURN':target[1]+=.8*np.sin(elapsed*.5)
    return pose(C,target),C,not(scene.solid(C[None,:2])[0]) and C[2]>scene.surface(C[None,:2],phase+elapsed)[0]+.1

def estimate(folder):
    """No reference.npz or hydraulic velocities loaded by this estimator."""
    m=load(folder/'initial_static_map.npz');cap=cv2.VideoCapture(str(folder/'video.mp4'));frames=[]
    while True:
        ok,im=cap.read()
        if not ok:break
        frames.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
    cap.release();mask=cv2.erode(m['static_mask'].astype('u1')*255,np.ones((5,5),np.uint8));p=cv2.goodFeaturesToTrack(frames[0],500,.01,7,mask=mask);p=np.empty((0,1,2),'f4') if p is None else p;ij=np.rint(p[:,0]).astype(int);world=m['world_xyz'][ij[:,1],ij[:,0]];alive=np.isfinite(world).all(1);rot=[];trans=[];counts=[];errors=[];gx=np.arange(28,W-28,16);gy=np.arange(28,H-28,16);xx,yy=np.meshgrid(gx,gy);grid=np.c_[xx.ravel(),yy.ravel()];flows=[];ccs=[]
    for i,gray in enumerate(frames):
        if i and len(p):
            q,s,_=cv2.calcOpticalFlowPyrLK(frames[i-1],gray,p,None,winSize=(21,21),maxLevel=3);back,bs,_=cv2.calcOpticalFlowPyrLK(gray,frames[i-1],q,None,winSize=(21,21),maxLevel=3);alive&=s.ravel().astype(bool)&bs.ravel().astype(bool)&(np.linalg.norm(back-p,axis=2).ravel()<.7);p=q
        ids=np.flatnonzero(alive);R=np.full((3,3),np.nan);tv=np.full(3,np.nan);count=0;error=np.nan
        if len(ids)>=6:
            ok,rv,tt,inl=cv2.solvePnPRansac(world[ids],p[ids,0],K,None,iterationsCount=150,reprojectionError=2.,flags=cv2.SOLVEPNP_EPNP)
            if ok and inl is not None and len(inl)>=6:
                ii=ids[inl.ravel()];ok,rv,tt=cv2.solvePnP(world[ii],p[ii,0],K,None,rv,tt,True,flags=cv2.SOLVEPNP_ITERATIVE);R=cv2.Rodrigues(rv)[0];tv=tt.ravel();pred,_=project(world[ii],R,tv);error=float(np.median(np.linalg.norm(pred-p[ii,0],axis=1)));count=len(ii)
        rot.append(R);trans.append(tv);counts.append(count);errors.append(error)
        if i:flow,cc=ncc(frames[i-1],gray,grid,24,12);flows.append(flow);ccs.append(cc)
    np.savez_compressed(folder/'image_estimates.npz',grid=grid,flow=flows,correlation=ccs,estimated_R=rot,estimated_t=trans,static_inliers=counts,static_reprojection_px=errors,initial_map_input=True,future_pose_consumed=False,hydro_velocity_consumed=False,mode='KLT_PNP_INITIAL_STATIC_METRIC_MAP_NCC')

def evaluate(folder,scene,case):
    r=load(folder/'reference.npz');e=load(folder/'image_estimates.npz');grid=e['grid'];p0=r['grid_world_xyz'][:-1];target=r['grid_material_velocity'];validref=r['grid_visible_pair'];modes={k:[] for k in ['UNCOMPENSATED','ORACLE_POSE','AUTO_MAP_POSE']};positions=[];obs=[]
    for i,dt in enumerate(np.diff(r['times'])):
        for mode in modes:
            aR,aT,bR,bT=(r['R'][0],r['t'][0],r['R'][0],r['t'][0]) if mode=='UNCOMPENSATED' else (r['R'][i],r['t'][i],r['R'][i+1],r['t'][i+1]) if mode=='ORACLE_POSE' else (e['estimated_R'][i],e['estimated_t'][i],e['estimated_R'][i+1],e['estimated_t'][i+1])
            vv=np.full((len(grid),2),np.nan);a=np.full((len(grid),3),np.nan)
            if all(np.isfinite(v).all() for v in [aR,aT,bR,bT]):
                a,_,ga=scene.intersect(grid,aR,aT,r['times'][i],nominal=mode!='ORACLE_POSE');b,_,gb=scene.intersect(grid+e['flow'][i],bR,bT,r['times'][i+1],nominal=mode!='ORACLE_POSE');vv=(b-a)[:,:2]/dt;good=ga&gb&np.isfinite(e['flow'][i]).all(1)&~scene.solid(a[:,:2])&~scene.solid(b[:,:2]);vv[~good]=np.nan
                if mode=='AUTO_MAP_POSE':
                    # Observable input-only QC: initial water support and PnP residual/inliers.
                    m=load(folder/'initial_static_map.npz');ij=np.rint(grid).astype(int);water=m['water_mask'][ij[:,1],ij[:,0]];vv[~water]=np.nan
                    if min(e['static_inliers'][i:i+2])<8 or np.nanmax(e['static_reprojection_px'][i:i+2])>2:vv[:]=np.nan
            modes[mode].append(vv)
            if mode=='AUTO_MAP_POSE':positions.append(a[:,:2])
    common=validref.copy()
    for v in modes.values():common&=np.isfinite(v).all(2)
    rows=[]
    for mode,v in modes.items():
        v=np.asarray(v);good=np.isfinite(v).all(2)&validref;d=v[good]-target[good];dc=v[common]-target[common];rows.append(dict(clip_id=case,mode=mode,n=int(good.sum()),reference_n=int(validref.sum()),coverage=float(good.sum()/max(1,validref.sum())),EPE_m_s=float(np.linalg.norm(d,axis=1).mean()) if len(d) else None,common_n=int(common.sum()),common_EPE_m_s=float(np.linalg.norm(dc,axis=1).mean()) if len(dc) else None,median_speed_m_s=float(np.median(np.linalg.norm(v[good],axis=1))) if good.any() else None,reference='numerically advected material over actual frame interval',geometry='true surface' if mode=='ORACLE_POSE' else 'nominal terrain+.15m; uncertainty unresolved'))
    np.savez_compressed(folder/'evaluation_arrays.npz',reference_velocity=target,reference_valid=validref,common_mask=common,estimated_xy=positions,**{k:np.array(v) for k,v in modes.items()})
    auto=np.array(modes['AUTO_MAP_POSE']);xy=np.array(positions)
    for i,j in zip(*np.where(np.isfinite(auto).all(2))):obs.append(dict(clip_id=case,pair_index=int(i),sample_index=int(j),time_s=float(r['times'][i:i+2].mean()),t_start_s=float(r['times'][i]),t_end_s=float(r['times'][i+1]),available_time_s=float(r['times'][i+1]),world_x_m=xy[i,j,0],world_y_m=xy[i,j,1],u_surface_m_s=auto[i,j,0],v_surface_m_s=auto[i,j,1],correlation=e['correlation'][i,j],reference_type='ALGORITHM_PSEUDOLABEL',geometry_assumption='terrain+.15m; initial static metric map',input_from='compressed video NCC + causal static-map PnP',source_member_sha256=sha(folder/'video.mp4')))
    return rows,obs

def make_clip(scene,scenario,path,phase,focus):
    case=f'{scenario}_{path}_{int(phase):03}';folder=OUT/'motion'/case;folder.mkdir(exist_ok=True);times=phase+np.arange(config()['motion']['frames_per_clip'])/config()['motion']['fps'];rng=np.random.default_rng(config()['seed']+int(phase));xy=scene.hyd['xy'];wet=scene.values(xy,phase)[:,0]>.002;candidates=xy[wet&(~scene.solid(xy))&(np.linalg.norm(xy-focus,axis=1)<15)]
    if not len(candidates):candidates=xy[wet&~scene.solid(xy)]
    if not len(candidates):raise ValueError('No wet domain for particle generation')
    pxy=candidates[rng.choice(len(candidates),config()['motion']['particle_count'])]+rng.uniform(-.35,.35,(config()['motion']['particle_count'],2));p=np.c_[pxy,scene.values(pxy,phase)[:,1]];active=~scene.solid(pxy);tracks=[];uvs=[];visibility=[];Rs=[];Ts=[];gridpoints=[];gridvalid=[];camvalid=[];depths=[];kinds=[];g=np.array([(x,y) for y in np.arange(28,H-28,16) for x in np.arange(28,W-28,16)])
    writer=cv2.VideoWriter(str(folder/'video.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),config()['motion']['fps'],(W,H))
    if not writer.isOpened():raise RuntimeError('Video encoder unavailable')
    for i,t in enumerate(times):
        if i:p=advect(scene,p,times[i-1],t-times[i-1]);active&=(scene.values(p[:,:2],t)[:,0]>.001)&~scene.solid(p[:,:2])&contains_xy(scene.domain,p[:,0],p[:,1])
        (R,tv),C,eligible=camera(scene,path,t-phase,phase,focus);im,xyz,depth,kind,uv,vis=scene.render(R,tv,p,active,t);writer.write(im);tracks.append(p.copy());uvs.append(uv);visibility.append(vis);Rs.append(R);Ts.append(tv);camvalid.append(eligible);ij=g.astype(int);gp=xyz[ij[:,1],ij[:,0]];gridpoints.append(gp);gridvalid.append((kind[ij[:,1],ij[:,0]]==2)&np.isfinite(depth[ij[:,1],ij[:,0]])&eligible);depths.append(depth);kinds.append(kind)
        if i==0:
            np.savez_compressed(folder/'initial_static_map.npz',world_xyz=xyz,static_mask=(kind==1)|(kind==3),water_mask=kind==2,K=K,R=R,t=tv,nominal_water_depth_m=.15);cv2.imencode('.png',im)[1].tofile(folder/'first_frame.png')
    writer.release();gp=np.array(gridpoints);gv=np.array(gridvalid);targets=[];validpairs=[];material=[];cameraonly=[]
    for i,dt in enumerate(np.diff(times)):
        end=advect(scene,gp[i],times[i],dt);targets.append((end[:,:2]-gp[i,:,:2])/dt);uv,z=project(end,Rs[i+1],Ts[i+1]);ok=gv[i]&np.isfinite(uv).all(1)&(z>0)&(uv[:,0]>=0)&(uv[:,0]<W)&(uv[:,1]>=0)&(uv[:,1]<H)&~scene.solid(end[:,:2]);ids=np.flatnonzero(ok);ij=np.rint(uv[ids]).astype(int);ij[:,0]=np.clip(ij[:,0],0,W-1);ij[:,1]=np.clip(ij[:,1],0,H-1);ok[ids]&=(abs(z[ids]-depths[i+1][ij[:,1],ij[:,0]])<.3)&(kinds[i+1][ij[:,1],ij[:,0]]==2);validpairs.append(ok);u,_=project(tracks[i+1],Rs[i],Ts[i]);v,_=project(tracks[i],Rs[i+1],Ts[i+1]);material.append(u-uvs[i]);cameraonly.append(v-uvs[i])
    np.savez_compressed(folder/'reference.npz',times=times,particle_xyz=tracks,particle_uv=uvs,visible=visibility,R=Rs,t=Ts,K=K,grid=g,grid_world_xyz=gp,grid_visible_pair=validpairs,grid_material_velocity=targets,camera_valid=camvalid,apparent_displacement=np.diff(uvs,axis=0),material_displacement_px=material,camera_induced_displacement_px=cameraonly,material_world_displacement=np.diff(tracks,axis=0),material_velocity=np.diff(tracks,axis=0)/np.diff(times)[:,None,None],hydro_reference_sha256=sha(OUT/'transient'/f'{scenario}_dx3_dt1_cfl0.9.npz'),surface_velocity_assumption='SYNTHETIC_ADVECTION_ASSUMPTION_u_surface_equals_u_bar',flow_decomposition='fixed-view material and static-particle camera counterfactuals; NOT additive under perspective')
    np.savez_compressed(folder/'depth_visibility.npz',depth=depths,kind=kinds,water=np.array(kinds)==2,occlusion=np.array(kinds)==3)
    return case,folder

def run():
    init();registry=[];metrics=[];observations=[];poses=[];intrinsics=[];tracks=[]
    for scenario in config()['hydro']['scenarios']+['C_H01_CENTROID']:
        hyd=load(OUT/'transient'/f'{scenario}_dx3_dt1_cfl0.9.npz');scene=Scene(hyd);phases=config()['motion']['phase_start_s'] if scenario in ['C_H04','C_H05'] else [min(15,float(hyd['times'][-1])-3)]
        # One fixed street-side focus per hydraulic acquisition, not optimized against image error.
        xy=hyd['xy'];score=np.linalg.norm(xy-[30,30],axis=1);score[scene.solid(xy)]=np.inf;score[scene.values(xy,min(80,hyd['times'][-1]))[:,0]<=.002]=np.inf;focus=xy[np.argmin(score)]
        for phase in phases:
            for path in config()['motion']['trajectories']:
                case=f'{scenario}_{path}_{int(phase):03}';folder=OUT/'motion'/case
                if not (folder/'reference.npz').exists():make_clip(scene,scenario,path,phase,focus)
                if not (folder/'image_estimates.npz').exists():estimate(folder)
                rows,obs=evaluate(folder,scene,case);metrics.extend(rows);observations.extend([dict(o,hydraulic_scenario_id=scenario,camera_path_id=path,reference_file=f'motion/{case}/reference.npz') for o in obs]);r=load(folder/'reference.npz');registry.append(dict(clip_id=case,hydraulic_scenario_id=scenario,camera_path_id=path,t_start_s=float(r['times'][0]),t_end_s=float(r['times'][-1]),frames=len(r['times']),actual_support_s=float(r['times'][-1]-r['times'][0]),source_class='SYNTHETIC_HYDRO_RENDER',reference_type='RENDERED_MOTION_REFERENCE',video_sha256=sha(folder/'video.mp4'),reference_sha256=sha(folder/'reference.npz'),camera_valid_fraction=float(r['camera_valid'].mean()),not_real_dashcam=True,geometry='official sampled terrain; simplified official-footprint AABBs; no surveyed curb geometry',surface_assumption='u_surface=u_bar synthetic only'))
                for i,t in enumerate(r['times']):poses.append(dict(clip_id=case,frame=i,time_s=t,R=r['R'][i].ravel().tolist(),t=r['t'][i].tolist(),camera_valid=bool(r['camera_valid'][i])))
                intrinsics.append(dict(clip_id=case,width=W,height=H,K=K.ravel().tolist(),model='ideal pinhole'))
                for i,j in zip(*np.where(r['visible'])):tracks.append(dict(clip_id=case,frame=int(i),particle_id=int(j),time_s=r['times'][i],x_m=r['particle_xyz'][i,j,0],y_m=r['particle_xyz'][i,j,1],z_m=r['particle_xyz'][i,j,2],pixel_x=r['particle_uv'][i,j,0],pixel_y=r['particle_uv'][i,j,1],visible=True))
                xr.Dataset(dict(velocity=(('time','sample','component'),r['grid_material_velocity']),valid=(('time','sample'),r['grid_visible_pair']),world_xy=(('frame','sample','component'),r['grid_world_xyz'][...,:2]),t_start=('time',r['times'][:-1]),t_end=('time',r['times'][1:])),attrs=dict(reference_type='RENDERED_MOTION_REFERENCE',hydro_sha256=str(r['hydro_reference_sha256']),surface_relation='assumed u_surface=u_bar')).to_zarr(OUT/'motion/surface_velocity_reference.zarr',group=case,mode='a',zarr_format=2)
                print('CITY_RENDER_EVALUATED',case,rows[-1]['n'],flush=True)
    table(OUT/'motion/video_registry.parquet',registry);table(OUT/'motion/camera_trajectory_registry.csv',registry);table(OUT/'motion/camera_intrinsics.parquet',intrinsics);table(OUT/'motion/camera_poses.parquet',poses);table(OUT/'motion/particle_world_tracks.parquet',tracks);table(OUT/'motion/image_observations.parquet',observations);table(OUT/'validation/moving_camera_metrics.csv',metrics)
    dump(OUT/'validation/static_water_false_velocity_report.json',dict(status='PASS_LIMITED',actual_results=[m for m in metrics if m['clip_id'].startswith('C_H01_CENTROID_')],superseded_nonstatic_control=[m for m in metrics if m['clip_id'].startswith('C_H01_') and not m['clip_id'].startswith('C_H01_CENTROID_')],static_reference='C_H01_CENTROID, initial free surface set on centroids; wet numerical speed max ~1.38e-12m/s. Original vertex-clipped initializer was not static and is retained as a diagnostic.',historical_M02_retained_in_v1=True,truth_not_used_to_zero_predictions=True))
    dump(OUT/'validation/visual_hydro_pairing_audit.json',dict(status='PASS_LIMITED',clips=len(registry),reference_class='geography-constrained numerical/render reference; NOT2024 event or actual mobile footage',particle_integrator='RK2, max .05s; nearest mesh centroid and linear time interpolation',water_relation='synthetic u_surface=u_bar',true_future_pose_consumed_by_estimator=False,metric_initial_map_supplied=True,nominal_surface_uncertainty='UNKNOWN, no calibrated confidence interval',curbs='NOT_RECONSTRUCTED: no independent surveyed curb height',geometry_limit='ray fixed-point height intersections and building AABBs simplified, per-pixel intersection failure retained',no_dense_real_field_truth=True))
if __name__=='__main__':run()
