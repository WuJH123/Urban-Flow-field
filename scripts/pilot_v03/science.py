"""Physical support and certification primitives."""
import numpy as np
def union_duration(starts,ends,left,right):
    intervals=sorted((max(float(a),left),min(float(b),right)) for a,b in zip(starts,ends) if b>left and a<right)
    duration=0.;last=left
    for a,b in intervals:
        duration+=max(0,b-max(a,last));last=max(last,b)
    return duration
def window_mean(starts,ends,values,window_starts,length,threshold=.8):
    """Integrate piecewise means on unique elementary intervals, never sum overlaps."""
    starts=np.asarray(starts);ends=np.asarray(ends);v=np.asarray(values);last=float(max(ends));out={k:[] for k in ['velocity','support_fraction','valid_duration_s','valid_count','t_start','t_end','unique_intervals']}
    # Nonoverlapping adjacent pairs use the exact equivalent fast path.
    adjacent=bool(np.all(starts[1:]>=ends[:-1]-1e-10))
    for left in window_starts:
        right=min(left+length,last)
        if right<=left:continue
        ids=np.flatnonzero((ends>left+1e-10)&(starts<right-1e-10));vv=v[ids];finite=np.isfinite(vv).all(-1);num=np.zeros(v.shape[1:],float);duration=np.zeros(v.shape[1:-1],float)
        if adjacent:
            weights=np.minimum(ends[ids],right)-np.maximum(starts[ids],left)
            w=weights.reshape((-1,)+(1,)*(finite.ndim-1));duration=(w*finite).sum(0);num=(w[...,None]*np.where(finite[...,None],vv,0)).sum(0)
        else:
            boundaries=np.unique(np.r_[left,right,np.clip(starts[ids],left,right),np.clip(ends[ids],left,right)])
            for a,b in zip(boundaries[:-1],boundaries[1:]):
                active=(starts[ids]<(a+b)/2)&(ends[ids]>(a+b)/2);f=finite&active.reshape((-1,)+(1,)*(finite.ndim-1));count=f.sum(0);mean=np.divide(np.where(f[...,None],vv,0).sum(0),count[...,None],out=np.zeros_like(num),where=count[...,None]>0);num+=mean*(b-a);duration+=(count>0)*(b-a)
        support=duration/(right-left);mean=np.divide(num,duration[...,None],out=np.full_like(num,np.nan),where=duration[...,None]>0);mean[support+1e-10<threshold]=np.nan
        for k,val in dict(velocity=mean,support_fraction=support,valid_duration_s=duration,valid_count=finite.sum(0),t_start=left,t_end=right,unique_intervals=len(ids)).items():out[k].append(val)
    return {k:np.asarray(v) for k,v in out.items()}
def eligible(geometry,water,motion): return np.asarray(geometry)&(np.asarray(water)==1)&np.asarray(motion)
def sensor_operator(v,mask,quantity='surface_speed',direction=None):
    if quantity not in ['surface_speed','surface_component']:raise ValueError('Not a comparable surface velocity quantity')
    v=np.asarray(v);m=np.broadcast_to(np.asarray(mask,bool),v.shape[:-1])&np.isfinite(v).all(-1)
    if not m.any():return np.nan
    if quantity=='surface_component':
        if direction is None:raise ValueError('Independent measurement direction required')
        return float(np.mean(v[m]@np.asarray(direction)))
    return float(np.linalg.norm(v[m],axis=-1).mean())
def polygon_mask(xy,polygon):
    import cv2
    p=np.asarray(polygon,dtype='f4')
    return np.array([cv2.pointPolygonTest(p,tuple(map(float,q)),False)>=0 for q in np.asarray(xy).reshape(-1,2)]).reshape(np.asarray(xy).shape[:-1])
def assert_controls(ids,hold):
    if len(set(ids))!=len(ids):raise ValueError('Duplicate physical control identities')
    if np.asarray(hold).sum()<1:raise ValueError('Independent holdout required')
def decision(core_short,instrument,second_facility,whitelist):
    if not core_short or not instrument:return 'GO_CONDITIONAL'
    if second_facility and whitelist:return 'GO_FULL'
    return 'GO_LIMITED' if whitelist else 'NO_GO'
