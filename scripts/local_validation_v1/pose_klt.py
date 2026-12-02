"""Finite second baseline: static-map KLT/PnP with a frozen causal pose filter.

Original ORB failures remain published. New M07/M08 trajectories are frozen
before this implementation is tested; M01..M06 are explicitly exposed regression.
"""
from .common import *
from .render3d import K,make_sequence
from .motion import estimate,evaluate
import cv2
def estimate_klt(folder):
    initial=np.load(folder/'initial_static_map.npz');original=np.load(folder/'image_estimates.npz');cap=cv2.VideoCapture(str(folder/'video.mp4'));ok,img=cap.read();gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY);mask=cv2.erode(initial['static_mask'].astype('u1')*255,np.ones((7,7),np.uint8));depth=initial['depth'];finite=np.isfinite(depth)&(depth>0)&(depth<100);mask[~finite]=0;p=cv2.goodFeaturesToTrack(gray,600,.01,10,mask=mask);p=cv2.cornerSubPix(gray,p,(3,3),(-1,-1),(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,.01));uv=p[:,0];ij=np.rint(uv).astype(int);d=depth[ij[:,1],ij[:,0]];C=-initial['R'].T@initial['t'];world=C+(np.c_[uv,np.ones(len(uv))]@np.linalg.inv(K).T@initial['R'])*d[:,None];alive=np.ones(len(p),bool);last=gray;R0=initial['R'];t0=initial['t'];r0=cv2.Rodrigues(R0)[0].ravel();state=np.r_[r0,-R0.T@t0];rate=np.zeros(6);dt=1/cap.get(cv2.CAP_PROP_FPS);rot=[];trans=[];rawR=[];rawT=[];counts=[];errors=[];index=0
    while ok:
        gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        if index:
            q,status,_=cv2.calcOpticalFlowPyrLK(last,gray,p,None,winSize=(21,21),maxLevel=3);back,bs,_=cv2.calcOpticalFlowPyrLK(gray,last,q,None,winSize=(21,21),maxLevel=3);alive&=status.ravel().astype(bool)&bs.ravel().astype(bool)&(np.linalg.norm(back-p,axis=-1).ravel()<.7);p=q
        ids=np.flatnonzero(alive);R=np.full((3,3),np.nan);tv=np.full(3,np.nan);count=0;err=np.nan
        if len(ids)>=6:
            success,rv,tt,inl=cv2.solvePnPRansac(world[ids],p[ids,0],K,None,iterationsCount=200,reprojectionError=2.,flags=cv2.SOLVEPNP_EPNP)
            if success and inl is not None and len(inl)>=6:
                ii=ids[inl.ravel()];success,rv,tt=cv2.solvePnP(world[ii],p[ii,0],K,None,rv,tt,True,flags=cv2.SOLVEPNP_ITERATIVE);R=cv2.Rodrigues(rv)[0];tv=tt.ravel();pred,_=cv2.projectPoints(world[ii],rv,tt,K,None);err=float(np.median(np.linalg.norm(pred[:,0]-p[ii,0],axis=-1)));count=len(ii)
        rawR.append(R);rawT.append(tv);counts.append(count);errors.append(err)
        if count>=6:
            observed=np.r_[cv2.Rodrigues(R)[0].ravel(),-R.T@tv];prediction=state+dt*rate;innovation=observed-prediction;state=prediction+.4*innovation;rate+=.08/dt*innovation;RR=cv2.Rodrigues(state[:3])[0];rot.append(RR);trans.append(-RR@state[3:])
        else:rot.append(np.full((3,3),np.nan));trans.append(np.full(3,np.nan))
        last=gray;index+=1;ok,img=cap.read()
    cap.release();items={k:original[k] for k in original.files if k not in ['estimated_R','estimated_t','static_inliers','static_reprojection_px','pose_mode']};np.savez_compressed(folder/'image_estimates_klt.npz',**items,estimated_R=rot,estimated_t=trans,raw_estimated_R=rawR,raw_estimated_t=rawT,static_inliers=counts,static_reprojection_px=errors,pose_mode='CAUSAL_KLT_PNP_METRIC_MAP_ALPHA_BETA_0.4_0.08',future_images_consumed=False)
def run():
    amendment=OUT/'config/pose_baseline_amendment.yaml'
    if not amendment.exists():raise RuntimeError('Freeze additional holdout trajectories first')
    rows=[]
    for case in config()['motion']['scenes']+['M07_TRANSLATION_HOLDOUT','M08_TURN_HOLDOUT']:
        folder=OUT/'motion'/case
        if not (folder/'reference.npz').exists():make_sequence(case,folder)
        if not (folder/'image_estimates.npz').exists():estimate(folder)
        if not (folder/'image_estimates_klt.npz').exists():estimate_klt(folder)
        rows.extend(evaluate(folder,case,'image_estimates_klt.npz','_klt'));print('KLT_EVALUATED',case,flush=True)
    table(OUT/'motion/motion_baseline_metrics_klt.csv',rows)
if __name__=='__main__':run()
