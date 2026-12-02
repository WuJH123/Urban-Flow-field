"""Pinhole ray/AABB 3D renderer with metric geometry, depth and occlusion.

No 2D video warp is used to generate these moving-camera scenes.
"""
from .common import *
import cv2
from scipy.spatial import cKDTree
K=np.array([[420.,0,320],[0,420.,240],[0,0,1.]])
W,H=640,480
BOXES=[([-2,-.4,0],[16,0,3.5]),([-2,4,0],[16,4.4,3.5]),([14,0,0],[14.3,4,4]),([5,1.5,0],[7,2.5,2.5])]

def pose(C,target):
    C=np.asarray(C,float);f=np.asarray(target,float)-C;f/=np.linalg.norm(f);right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right);down=np.cross(f,right);R=np.stack([right,down,f]);return R,-R@C
def project(xyz,R,t):
    cam=np.asarray(xyz)@R.T+t;p=cam@K.T;uv=np.divide(p[:,:2],p[:,2:3],out=np.full((len(p),2),np.nan),where=p[:,2:3]!=0);return uv,cam[:,2]
def backproject(uv,R,t,z):
    C=-R.T@t;ray=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T@R;scale=np.divide(np.asarray(z)-C[2],ray[:,2]);return C+ray*scale[:,None]
def box_hit(C,rays,lo,hi):
    inv=np.divide(1.,rays,out=np.full_like(rays,np.inf),where=abs(rays)>1e-12);a=(np.array(lo)-C)*inv;b=(np.array(hi)-C)*inv;near=np.minimum(a,b).max(-1);far=np.maximum(a,b).min(-1);return np.where((far>=np.maximum(near,0))&(near>0),near,np.inf)
def render(R,t,particles,active,water_z=.03,extra_occluder=False,hydro=None):
    C=-R.T@t;xx,yy=np.meshgrid(np.arange(W),np.arange(H));rays=np.stack([(xx-320)/420,(yy-240)/420,np.ones_like(xx)],-1).reshape(-1,3)@R
    scale=np.divide(water_z-C[2],rays[:,2],out=np.full(H*W,np.inf),where=abs(rays[:,2])>1e-8);ground=C+rays*scale[:,None];inside=(scale>0)&(ground[:,0]>-2)&(ground[:,0]<16)&(ground[:,1]>0)&(ground[:,1]<4);depth=np.where(inside,scale,np.inf);xyz=ground.copy();kind=np.where(inside,1,0)
    wet=inside&(ground[:,0]>=0)&(ground[:,0]<=12)&(ground[:,1]>=.5)&(ground[:,1]<=3.5)
    if hydro is not None:
        tree,h,eta=hydro
        for _ in range(3):
            _,idx=tree.query(np.nan_to_num(ground[:,:2],nan=-100,posinf=-100,neginf=-100));z=eta[idx];scale=np.divide(z-C[2],rays[:,2],out=np.full(H*W,np.inf),where=abs(rays[:,2])>1e-8);ground=C+rays*scale[:,None]
        inside=(scale>0)&(ground[:,0]>=0)&(ground[:,0]<=12)&(ground[:,1]>=0)&(ground[:,1]<=4);wet=inside&(h[idx]>.001);depth=np.where(inside,scale,np.inf);xyz=ground.copy();kind=np.where(inside,1,0)
    kind[wet]=2
    boxes=BOXES+([([2.8,.8,0],[3.5,1.3,1.4])] if extra_occluder else [])
    for box_id,(lo,hi) in enumerate(boxes):
        hit=box_hit(C,rays,lo,hi);m=hit<depth;depth[m]=hit[m];xyz[m]=C+rays[m]*hit[m,None];kind[m]=3+box_id
    clean_xyz=np.nan_to_num(xyz,nan=0,posinf=0,neginf=0);cells=np.floor(clean_xyz*12).astype(np.int64);hashval=((cells[:,0]*73856093)^(cells[:,1]*19349663)^(cells[:,2]*83492791))&255;texture=hashval.astype(float);image=np.empty((H*W,3),np.uint8);image[:]=[170,190,210]
    road=kind==1;image[road]=np.c_[70+texture[road]*.2,90+texture[road]*.2,105+texture[road]*.2]
    water=kind==2;image[water]=[105,65,35]
    wall=kind>=3;image[wall]=np.repeat((45+texture[wall]*.7)[:,None],3,axis=1)
    image=image.reshape(H,W,3);uv,pz=project(particles,R,t);vis=active&(pz>0)&np.isfinite(uv).all(-1)&(uv[:,0]>=2)&(uv[:,0]<W-2)&(uv[:,1]>=2)&(uv[:,1]<H-2);ids=np.flatnonzero(vis);coord=np.rint(uv[ids]).astype(int);raydist=depth.reshape(H,W)[coord[:,1],coord[:,0]]
    # rays are normalized to camera z=1, so intersection parameter equals camera-z.
    vis[ids] &=abs(pz[ids]-raydist)<.12
    for k in np.flatnonzero(vis):
        u,v=np.rint(uv[k]).astype(int);cv2.circle(image,(u,v),2,(245,245,245),-1,cv2.LINE_AA)
    return image,depth.reshape(H,W).astype('f4'),kind.reshape(H,W),uv,pz,vis

def path(scene,t,transient=False):
    C=np.array([-1.,2.,1.6]);target=np.array([5.,2.,.03])
    if scene=='M07_TRANSLATION_HOLDOUT':C=np.array([-.8+.16*t,2.2,1.8]);target=np.array([C[0]+5.5,2.,.03])
    if scene=='M08_TURN_HOLDOUT':C=np.array([-.8+.16*t,2+.35*np.sin(.42*t+.4),1.8]);target=np.array([C[0]+5.5,2+.6*np.sin(.42*t+.4),.03])
    if scene in ['M02','M04','FORWARD']:C[0]+=.12*t;target[0]+=.12*t
    if scene in ['M05','TURN']:
        C+=np.array([.12*t,.45*np.sin(.55*t),.08*np.sin(.7*t)]);target=np.array([C[0]+6,2+.8*np.sin(.45*t),.03])
    if scene=='M06':
        C+=np.array([.4*t,.7*np.sin(t*.6),0]);target=np.array([C[0]+5,2+.6*np.sin(t),.03])
    return pose(C,target)

def make_sequence(scene,folder,hydro_path=None):
    folder.mkdir(parents=True,exist_ok=True);rng=np.random.default_rng(config()['seed']);hyd=np.load(hydro_path) if hydro_path else None;times=np.arange(61)/10 if hyd is None else hyd['times'][::2];N=config()['motion']['particle_count'];particles=np.c_[rng.uniform(.2,11.8,N),rng.uniform(.6,3.4,N),np.full(N,.03)];active=~((particles[:,0]>5)&(particles[:,0]<7)&(particles[:,1]>1.5)&(particles[:,1]<2.5));tree=cKDTree(hyd['xy']) if hyd is not None else None
    tracks=[];uvs=[];poses=[];trans=[];visible=[];depths=[];status=[];writer=cv2.VideoWriter(str(folder/'video.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),1/np.median(np.diff(times)),(W,H));map0=None;last=None
    def velocity(pos,t):
        if hyd is None:return np.broadcast_to([0,0] if scene in ['M01','M02'] else config()['motion']['surface_velocity_m_s'],(len(pos),2)).copy()
        _,idx=tree.query(pos[:,:2]);right=min(max(int(np.searchsorted(hyd['times'],t,side='right')),1),len(hyd['times'])-1);left=right-1;fraction=np.clip((t-hyd['times'][left])/(hyd['times'][right]-hyd['times'][left]),0,1);return (1-fraction)*hyd['values'][left,idx,2:4]+fraction*hyd['values'][right,idx,2:4]
    for i,t in enumerate(times):
        k=int(np.argmin(abs(hyd['times']-t))) if hyd is not None else i
        if i:
            dt=t-times[i-1];v=velocity(particles,times[i-1]);mid=particles.copy();mid[:,:2]+=v*dt/2;particles[:,:2]+=velocity(mid,(times[i-1]+t)/2)*dt
            active&=(particles[:,0]>=0)&(particles[:,0]<=12)&(particles[:,1]>=.5)&(particles[:,1]<=3.5)&~((particles[:,0]>5)&(particles[:,0]<7)&(particles[:,1]>1.5)&(particles[:,1]<2.5))
        hinfo=None
        if hyd is not None:
            _,idx=tree.query(particles[:,:2]);particles[:,2]=hyd['values'][k,idx,1];active&=hyd['values'][k,idx,0]>.001;hinfo=(tree,hyd['values'][k,:,0],hyd['values'][k,:,1])
        R,tvec=path(scene,t);image,d,kind,uv,z,vis=render(R,tvec,particles,active,extra_occluder=scene=='M06',hydro=hinfo);writer.write(image);tracks.append(particles.copy());uvs.append(uv);visible.append(vis);poses.append(R);trans.append(tvec);status.append(active.copy());depths.append(z)
        if i==0:
            map0=dict(depth=d,static_mask=(kind>=3)|(kind==1),R=R,t=tvec,K=K);cv2.imencode('.png',image)[1].tofile(folder/'first_frame.png')
        if i in [len(times)//2,len(times)-1]:cv2.imencode('.png',image)[1].tofile(folder/f'diagnostic_{i}.png')
        if i%20==0:print('RENDER',scene,i,'/',len(times),flush=True)
    writer.release();np.savez_compressed(folder/'initial_static_map.npz',**map0);tracks=np.array(tracks);uvs=np.array(uvs);poses=np.array(poses);trans=np.array(trans);visible=np.array(visible);camera_only=[];material_only=[]
    for i in range(len(times)-1):
        fixed_next,_=project(tracks[i+1],poses[i],trans[i]);static_next,_=project(tracks[i],poses[i+1],trans[i+1]);material_only.append(fixed_next-uvs[i]);camera_only.append(static_next-uvs[i])
    np.savez_compressed(folder/'reference.npz',times=times,particle_xyz=tracks,particle_uv=uvs,visible=visible,active=status,depth_z=depths,R=poses,t=trans,K=K,apparent_displacement=np.diff(uvs,axis=0),material_displacement_px=np.array(material_only),camera_induced_displacement_px=np.array(camera_only),material_world_displacement=np.diff(tracks,axis=0),material_velocity=np.diff(tracks,axis=0)/np.diff(times)[:,None,None],pair_valid=visible[:-1]&visible[1:],source_class='SYNTHETIC_KINEMATIC' if hyd is None else 'SYNTHETIC_HYDRO_RENDER',hydro_reference_sha256=sha(hydro_path) if hydro_path else '',surface_velocity_assumption='u_surface=u_bar for synthetic advection only' if hyd is not None else 'prescribed kinematic velocity',flow_decomposition='material fixed-view and camera static-particle counterfactuals; their naive sum is not exact under perspective')
    if hyd is not None:
        # Same integrator, half-step sensitivity on each actual displacement.
        differences=[]
        for i in range(len(times)-1):
            pos=tracks[i].copy();dt=(times[i+1]-times[i])/2;k=int(np.argmin(abs(hyd['times']-times[i])))
            for j in range(2):start=times[i]+j*dt;vv=velocity(pos,start);mid=pos.copy();mid[:,:2]+=vv*dt/2;pos[:,:2]+=velocity(mid,start+dt/2)*dt
            good=visible[i]&visible[i+1];differences.extend(np.linalg.norm(pos[good,:2]-tracks[i+1,good,:2],axis=-1).tolist())
        dump(folder/'particle_integration_sensitivity.json',dict(step_halving_position_mean_m=float(np.mean(differences)),p95_m=float(np.quantile(differences,.95)),interpretation='interpolation/time integration sensitivity, not model or surface-velocity uncertainty'))
    return folder
