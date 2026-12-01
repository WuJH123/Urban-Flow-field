"""Actual unique source intervals, frame counts and variation of visual estimates."""
from .common import *
import xarray as xr
def run():
    rows=[];store=OUT/'quality/window_temporal_statistics.zarr'
    for p in sorted((OUT/'velocity_fields').glob('washtreet*/*/pairs.zarr')):
        ds=xr.open_zarr(p);v=ds.velocity.values;starts=ds.t_start.values;ends=ds.t_end.values;finite=np.isfinite(v).all(-1)
        for length in cfg()['windows_s']:
            ad=xr.open_zarr(p.parent/f'window_{length:g}s.zarr');stds=[];rawcounts=[];unique=[]
            for wi,(left,right) in enumerate(zip(ad.t_start.values,ad.t_end.values)):
                ids=np.flatnonzero((ends>left+1e-10)&(starts<right-1e-10));boundaries=np.unique(np.r_[left,right,np.clip(starts[ids],left,right),np.clip(ends[ids],left,right)]);duration=np.zeros(v.shape[1:-1]);first=np.zeros(v.shape[1:]);second=np.zeros_like(first)
                for a,b in zip(boundaries[:-1],boundaries[1:]):
                    active=ids[(starts[ids]<(a+b)/2)&(ends[ids]>(a+b)/2)];good=finite[active];count=good.sum(0);mean=np.divide(np.where(good[...,None],v[active],0).sum(0),count[...,None],out=np.zeros_like(first),where=count[...,None]>0);duration+=(count>0)*(b-a);first+=mean*(b-a);second+=mean*mean*(b-a)
                mean=np.divide(first,duration[...,None],out=np.full_like(first,np.nan),where=duration[...,None]>0);moment=np.divide(second,duration[...,None],out=np.full_like(first,np.nan),where=duration[...,None]>0);std=np.sqrt(np.maximum(0,moment-mean*mean));std[duration/(right-left)+1e-10<.8]=np.nan;stds.append(std);source_ids=np.unique(np.r_[np.rint(starts[ids]*25),np.rint(ends[ids]*25)]).astype(int);rawcounts.append(len(source_ids));unique.append(len(ids));space=np.isfinite(ad.velocity.values[wi]).all(-1)
                rows.append(dict(sequence=p.parents[1].name,window_s=length,window_index=wi,t_start_s=left,t_end_s=right,raw_source_frame_count=len(source_ids),min_source_frame=int(source_ids.min()),max_source_frame=int(source_ids.max()),unique_measurement_intervals=len(ids),distinct_elementary_interval_count=len(boundaries)-1,accepted_spatial_nodes=int(space.sum()),analysis_spatial_nodes=int(space.size),analysis_domain_coverage=float(space.mean()),water_verified_coverage=None,fluctuation_definition='duration-weighted standard deviation of accepted visual estimates, not true turbulence intensity',independent_observation_frequency_hz=None))
            sd=xr.Dataset(coords={k:ad.coords[k] for k in ['time','row','col','component']});sd['visual_velocity_std']=(('time','row','col','component'),np.asarray(stds,dtype='f4'));sd['source_frame_count']=('time',rawcounts);sd['unique_measurement_intervals']=('time',unique);sd['t_start']=ad.t_start;sd['t_end']=ad.t_end;sd.attrs=dict(source_product=p.relative_to(OUT).as_posix(),statistic='not turbulence intensity; optical noise and support variation included',independence='overlapping IA and multi-frame estimates are correlated');sd.to_zarr(store,group=f'{p.parents[1].name}/{length:g}s',mode='a',zarr_format=2)
    table(OUT/'validation/individual_window_time_support.csv',rows);print('WINDOW_SUPPORT_RECORDS',len(rows),flush=True)
if __name__=='__main__':run()
