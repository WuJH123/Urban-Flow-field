from .common import *
import xarray as xr
def aggregate(ds,path,group,lengths):
    v=ds.velocity.values;starts=ds.t_start.values;ends=ds.t_end.values
    if np.any(ends<=starts) or np.any(starts[1:]<ends[:-1]-1e-10):
        raise ValueError('Expected ordered nonoverlapping intervals; overlapping multi-frame supports require union integration')
    for length in lengths:
        means=[];durations=[];ws=[];we=[];counts=[]
        for left in np.arange(starts[0],ends[-1]-1e-10,length):
            right=min(left+length,ends[-1]);weight=np.maximum(0,np.minimum(ends,right)-np.maximum(starts,left))[:,None];good=np.isfinite(v).all(-1);duration=(weight*good).sum(0);mean=np.divide((weight[...,None]*np.where(good[...,None],v,0)).sum(0),duration[:,None],out=np.full(v.shape[1:],np.nan),where=duration[:,None]>0);means.append(mean);durations.append(duration);counts.append(((weight>0)&good).sum(0));ws.append(left);we.append(right)
        d=xr.Dataset(dict(velocity=(('time','node','component'),np.array(means,dtype='f4')),valid_duration_s=(('time','node'),np.array(durations,dtype='f4')),time_support_fraction=(('time','node'),np.array(durations,dtype='f4')/(np.array(we)-ws)[:,None]),valid_count=(('time','node'),np.array(counts)),t_start=('time',ws),t_end=('time',we),world_xy=ds.world_xy),attrs={**ds.attrs,'mean_scope':'accepted observed intervals only; not full-window unbiased mean','nominal_window_s':length,'no_universal_support_veto':True});d.to_zarr(path,group=f'{group}/window_{length:g}s',mode='a',zarr_format=2)
