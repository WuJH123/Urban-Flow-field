from .common import *
from .field import ncc
import cv2,av
from scipy.interpolate import RegularGridInterpolator
def run():
    init();rows=[];sources={'Bodart':ROOT/'data/extracted/bodart/00_article_cases/00_article_cases/01_particles.mp4','Liege':ROOT/'pilot_v02/sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1/BU_P1_P2490406.MOV'}
    rng=np.random.default_rng(config()['seed']);gx=np.arange(48,592,24);gy=np.arange(48,432,24);xx,yy=np.meshgrid(gx,gy);xy=np.c_[xx.ravel(),yy.ravel()];border=np.ones((480,640),np.uint8)*255;border[35:-35,35:-35]=0;pattern=rng.integers(0,256,(480,640),dtype='u1');orb=cv2.ORB_create(1800)
    for name,path in sources.items():
        frames=[];times=[]
        with av.open(str(path)) as c:
            for f in c.decode(video=0):
                im=cv2.resize(f.to_ndarray(format='gray'),(640,480));im[border>0]=pattern[border>0];frames.append(im);times.append(float(f.pts*f.time_base))
                if len(frames)==20:break
        transformed=[];known=[];estimated=[];baseline=[];preds={m:[] for m in ['UNCOMPENSATED','KNOWN_INVERSE','AUTO_BORDER']};k0,d0=orb.detectAndCompute(frames[0],border)
        for i,a in enumerate(frames):
            h=np.vstack([cv2.getRotationMatrix2D((320,240),.05*i,1+.0008*i),[0,0,1]]);h[0,2]+=1.5*i;h[1,2]+=np.sin(i*.2);b=cv2.warpPerspective(a,h,(640,480));k,d=orb.detectAndCompute(b,None);H=np.full((3,3),np.nan)
            if d is not None:
                matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d,d0,k=2);good=[m for m,n in matches if m.distance<.75*n.distance]
                if len(good)>=8:H,_=cv2.findHomography(np.float32([k[m.queryIdx].pt for m in good]),np.float32([k0[m.trainIdx].pt for m in good]),cv2.RANSAC,2)
            known.append(h);estimated.append(H);transformed.append(b)
        for i in range(19):
            base,_=ncc(frames[i],frames[i+1],xy,32,12);baseline.append(base);raw,_=ncc(transformed[i],transformed[i+1],xy,32,12);q=cv2.perspectiveTransform(xy.astype('f8')[None],known[i])[0];preds['UNCOMPENSATED'].append(RegularGridInterpolator((gy,gx),raw.reshape(len(gy),len(gx),2),bounds_error=False,fill_value=np.nan)(q[:,[1,0]]))
            for mode,mats in [('KNOWN_INVERSE',[np.linalg.inv(h) for h in known]),('AUTO_BORDER',estimated)]:
                if np.isfinite(mats[i]).all() and np.isfinite(mats[i+1]).all():a=cv2.warpPerspective(transformed[i],mats[i],(640,480));b=cv2.warpPerspective(transformed[i+1],mats[i+1],(640,480));flow,_=ncc(a,b,xy,32,12)
                else:flow=np.full_like(base,np.nan)
                preds[mode].append(flow)
        target=np.array(baseline);common=np.isfinite(target).all(-1)
        for p in preds.values():common &=np.isfinite(np.array(p)).all(-1)
        folder=OUT/'motion/2D_controls'/name;folder.mkdir(parents=True,exist_ok=True);np.savez_compressed(folder/'control_arrays.npz',reference=target,reference_type='D_FIXED_VIEW_NCC_CONSISTENCY_NOT_PHYSICAL_TRUTH',common_mask=common,known_H=known,estimated_inverse_H=estimated,times=times,grid_xy=xy,**{k:np.array(v) for k,v in preds.items()})
        for mode,p in preds.items():delta=np.array(p)[common]-target[common];rows.append(dict(source=name,mode=mode,n=int(common.sum()),pixel_displacement_difference=float(np.linalg.norm(delta,axis=-1).mean()) if len(delta) else None,classification='2D_TRANSFORM_CONTROL',static_background='synthetic controlled fiducial border added explicitly',not_real_3D_camera=True))
    table(OUT/'motion/2D_transform_control_metrics.csv',rows)
if __name__=='__main__':run()
