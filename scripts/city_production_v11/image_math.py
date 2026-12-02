"""Pure image kernels adapted from the project's MIT local validation code."""
import numpy as np
import cv2

def camera_dlt(xyz,pixel):
    xyz=np.asarray(xyz);pixel=np.asarray(pixel);center=xyz.mean(0);scale=xyz.std(0);scale[scale<1e-10]=1.;x=(xyz-center)/scale;pcenter=pixel.mean(0);pscale=pixel.std(0);u=(pixel-pcenter)/pscale;xh=np.c_[x,np.ones(len(x))];rows=[]
    for q,(c,r) in zip(xh,u):rows.extend([np.r_[q,np.zeros(4),-c*q],np.r_[np.zeros(4),q,-r*q]])
    a=np.asarray(rows);rank=np.linalg.matrix_rank(a)
    if rank<11:raise ValueError('Control geometry rank deficient')
    _,singular,v=np.linalg.svd(a);p=v[-1].reshape(3,4);t=np.eye(4);t[:3,:3]=np.diag(1/scale);t[:3,3]=-center/scale;s=np.array([[pscale[0],0,pcenter[0]],[0,pscale[1],pcenter[1]],[0,0,1.]])
    return s@p@t,rank,float(singular[0]/max(singular[-2],1e-30))

def homography_points(points,H):
    a=np.c_[np.asarray(points),np.ones(len(points))]@H.T
    return np.divide(a[:,:2],a[:,2,None],out=np.full((len(a),2),np.nan),where=abs(a[:,2,None])>1e-12)

def ncc(a,b,xy,ia=24,radius=12):
    flow=np.full((len(xy),2),np.nan);corr=np.full(len(xy),np.nan);half=ia//2
    for k,(x,y) in enumerate(np.rint(xy).astype(int)):
        if min(x-half-radius,y-half-radius)<0 or x+half+radius>=a.shape[1] or y+half+radius>=a.shape[0]:continue
        template=a[y-half:y+half,x-half:x+half]
        if template.std()<2:continue
        search=b[y-half-radius:y+half+radius,x-half-radius:x+half+radius];cc=cv2.matchTemplate(search,template,cv2.TM_CCOEFF_NORMED);_,peak,_,(px,py)=cv2.minMaxLoc(cc);corr[k]=peak
        if peak<.4 or px in [0,cc.shape[1]-1] or py in [0,cc.shape[0]-1]:continue
        sub=[]
        for v in [cc[py,px-1:px+2],cc[py-1:py+2,px]]:
            den=float(v[0]-2*v[1]+v[2]);sub.append(float(.5*(v[0]-v[2])/den) if abs(den)>1e-8 else 0.)
        flow[k]=[px-radius+sub[0],py-radius+sub[1]]
    return flow,corr
