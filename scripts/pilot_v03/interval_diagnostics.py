"""Fixed finite multi-frame consistency probes; no reference-based parameter tuning."""
from .common import *
from .piv import pair
def run():
    rows=[];folder=OUT/'quality/interval_consistency';folder.mkdir(parents=True,exist_ok=True)
    # Frozen historical regression time12s; two strides only, six existing ROIs.
    for test in [1,4]:
        mm=np.load(OUT/f'cache/washtreet_test{test}_roi_frames.npy',mmap_mode='r')
        for j,roi in enumerate(cfg()['washtreet']['rois']):
            output=folder/f'test{test}_{roi}.npz'
            if not output.exists():
                velocities=[];valids=[];snrs=[]
                for stride in [1,2,4]:
                    r=pair(mm[300,j],mm[300+stride,j],48);v=r['flow']*.001/(stride/25);velocities.append(np.where(r['valid'][...,None],v,np.nan));valids.append(r['valid']);snrs.append(r['snr'])
                np.savez_compressed(output,velocity=velocities,valid=valids,snr=snrs,strides=[1,2,4],t_start=12.,t_end=np.array([12.04,12.08,12.16]),pixel_x=r['x'],pixel_y=r['y'])
            z=np.load(output);base=z['velocity'][0];core=(z['pixel_x']>=48)&(z['pixel_x']<816)&(z['pixel_y']>=48)&(z['pixel_y']<560)
            for k,stride in enumerate([1,2,4]):
                v=z['velocity'][k];ok=np.isfinite(v).all(-1)&np.isfinite(base).all(-1)&core;rows.append(dict(test=test,roi=roi,stride=stride,dt_s=stride/25,common_nodes=int(ok.sum()),common_coverage=float(ok.sum()/core.sum()),median_velocity_difference_m_s=float(np.median(np.linalg.norm(v[ok]-base[ok],axis=-1))) if ok.any() else None,interpretation='different-support consistency, not independent velocity truth',frozen_parameters_unchanged=True))
            print('INTERVAL_PROBE',test,roi,flush=True)
    table(OUT/'quality/multi_frame_interval_consistency.csv',rows)
if __name__=='__main__':run()
