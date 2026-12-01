"""Source-inspired two-pass deformation PIV (not PIVlab binary reproduction)."""
import cv2,numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import median_filter
from openpiv import pyprocess
cv2.setNumThreads(1)
def first(a,b,window):
    u,v,q=pyprocess.extended_search_area_piv(a.astype('f4'),b.astype('f4'),window_size=window,overlap=window//2,search_area_size=window,dt=1,sig2noise_method='peak2peak',normalized_correlation=True)
    x,y=pyprocess.get_coordinates(a.shape,window,window//2,center_on_field=False)
    return x,y,np.stack([u,v],-1),q
def two_pass(a,b,window=32):
    """Coarse displacement predicts a symmetric image deformation, then residual FFT.

    Predictor interpolation is computational only. Final rejected vectors are not filled.
    """
    x,y,f,q=first(a,b,window)
    # Robust finite predictor only; output still has separately retained rejection flags.
    predictor=np.where(np.isfinite(f),f,0)
    yy,xx=np.indices(a.shape,dtype='f4');query=np.stack([np.clip(yy,y[0,0],y[-1,0]),np.clip(xx,x[0,0],x[0,-1])],-1)
    d=RegularGridInterpolator((y[:,0],x[0]),predictor,bounds_error=False,fill_value=None)(query).astype('f4')
    aa=cv2.remap(a.astype('f4'),xx-d[...,0]/2,yy-d[...,1]/2,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    bb=cv2.remap(b.astype('f4'),xx+d[...,0]/2,yy+d[...,1]/2,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    xf,yf,res,snr=first(aa,bb,window//2)
    pre=RegularGridInterpolator((y[:,0],x[0]),predictor,bounds_error=False,fill_value=None)(np.stack([yf,xf],-1))
    return dict(x=xf,y=yf,flow=res+pre,snr=snr,deformation_applied=True,coarse=f)
def backward_error(x,y,forward,backward):
    q=np.stack([y+forward[...,1],x+forward[...,0]],-1)
    outside=(q[...,0]<y[0,0])|(q[...,0]>y[-1,0])|(q[...,1]<x[0,0])|(q[...,1]>x[0,-1])
    back=RegularGridInterpolator((y[:,0],x[0]),backward,bounds_error=False,fill_value=np.nan)(q)
    return np.linalg.norm(forward+back,axis=-1),outside
def pair(a,b,window=32):
    r=two_pass(a,b,window);back=two_pass(b,a,window);f=r['flow'];fb,outside=backward_error(r['x'],r['y'],f,back['flow']);finite=np.isfinite(f).all(-1)
    median=np.stack([median_filter(f[...,i],size=3,mode='nearest') for i in range(2)],-1)
    residual=np.linalg.norm(f-median,axis=-1);den=median_filter(residual,3,mode='nearest')+.15;nmt=residual/den
    sigma=np.zeros(finite.shape,bool)
    for i in range(2):
        v=f[...,i];sigma|=abs(v-np.nanmean(v))>4*max(float(np.nanstd(v)),1e-8)
    flags=dict(correlation_failed=~finite,snr_failed=r['snr']<1.05,displacement_search_failed=np.linalg.norm(f,axis=-1)>window/2,backward_query_outside=outside,backward_residual_failed=(fb>1.5)|(~np.isfinite(fb)&~outside),normalized_median_failed=nmt>3,sigma_failed=sigma)
    valid=finite&~np.logical_or.reduce(list(flags.values()))
    r.update(valid=valid,forward_backward_px=fb,normalized_median=nmt,flags=flags)
    return r
