"""Tested numerical primitives, image coordinates are column/right, row/down."""
import numpy as np
import cv2
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from openpiv import pyprocess

def project(xyz,k,width,height):
    p=np.c_[np.atleast_2d(xyz),np.ones(len(np.atleast_2d(xyz)))] @ np.asarray(k).T
    return np.c_[width/2*(1+p[:,0]/p[:,3]),height/2*(1-p[:,1]/p[:,3])]

def unproject(pixels,k,width,height,z=0.):
    p=np.asarray(pixels);c=2*p[:,0]/width-1;l=1-2*p[:,1]/height
    # Solve the two homogeneous projection equations at the stated plane height.
    a=np.stack([k[0,:2]-c[:,None]*k[3,:2],k[1,:2]-l[:,None]*k[3,:2]],axis=1)
    b=np.stack([c*(k[3,2]*z+k[3,3])-k[0,2]*z-k[0,3],l*(k[3,2]*z+k[3,3])-k[1,2]*z-k[1,3]],axis=1)
    return np.linalg.solve(a,b[...,None])[...,0]

def motion(a,b,method='openpiv',window=60,overlap=30):
    if method=='openpiv':
        u,v,q=pyprocess.extended_search_area_piv(a.astype(np.int32),b.astype(np.int32),window_size=window,overlap=overlap,dt=1.,search_area_size=window,sig2noise_method='peak2peak',normalized_correlation=True)
        x,y=pyprocess.get_coordinates(a.shape,window,overlap,center_on_field=False)
        return x,y,u,v,q
    flow=cv2.calcOpticalFlowFarneback(a,b,None,.5,5,window,5,7,1.5,0)
    x,y=pyprocess.get_coordinates(a.shape,window,overlap,center_on_field=False)
    u=flow[y.astype(int),x.astype(int),0];v=flow[y.astype(int),x.astype(int),1]
    return x,y,u,v,np.full_like(u,np.nan)

def interpolate(coords,values,observed,targets,labels=None,target_labels=None,method='idw',neighbors=24):
    coords=np.asarray(coords);targets=np.asarray(targets);values=np.asarray(values)
    obs=np.asarray(observed)&np.isfinite(values).all(axis=1)
    labels=np.ones(len(coords),int) if labels is None else np.asarray(labels)
    target_labels=np.ones(len(targets),int) if target_labels is None else np.asarray(target_labels)
    result=np.full((len(targets),values.shape[1]),np.nan)
    for label in np.unique(target_labels):
        if label<=0:continue
        src=obs&(labels==label);dst=target_labels==label
        if src.sum()<2:continue
        n=min(neighbors,int(src.sum()))
        if method=='rbf' and src.sum()>=coords.shape[1]+2:
            try:result[dst]=RBFInterpolator(coords[src],values[src],neighbors=n,kernel='thin_plate_spline',smoothing=1e-7)(targets[dst]);continue
            except np.linalg.LinAlgError:pass
        d,ind=cKDTree(coords[src]).query(targets[dst],k=n)
        weights=1/np.maximum(d,1e-10)**2
        result[dst]=np.sum(values[src][ind]*weights[...,None],axis=1)/weights.sum(axis=1)[:,None]
    return result

def interval_mean(starts,ends,values,start,end):
    w=np.maximum(0,np.minimum(ends,end)-np.maximum(starts,start))
    finite=np.isfinite(values)
    expanded=w.reshape((-1,)+(1,)*(values.ndim-1))
    support=np.sum(expanded*finite,axis=0)
    numerator=np.sum(expanded*np.where(finite,values,0),axis=0)
    return np.divide(numerator,support,out=np.full_like(numerator,np.nan),where=support>0),support/(end-start)
