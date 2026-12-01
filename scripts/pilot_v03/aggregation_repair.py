"""Floating-boundary numerical repair only; no new quality thresholds or PIV estimates."""
from .common import *
from .science import window_mean
import xarray as xr,shutil
def run():
    marker=OUT/'metadata/aggregation_numeric_revision.json';signature=sha(Path(__file__).with_name('science.py'));previous=json.loads(marker.read_text()) if marker.exists() else {}
    if previous.get('science_sha256')==signature:return
    records=[]
    for p in sorted((OUT/'velocity_fields').glob('washtreet*/*/pairs.zarr')):
        ds=xr.open_zarr(p);v=ds.velocity.values;starts=ds.t_start.values;ends=ds.t_end.values
        for length in cfg()['windows_s']:
            path=p.parent/f'window_{length:g}s.zarr';prior=xr.open_zarr(path).load();before=prior.velocity.values.copy();prior.close();a=window_mean(starts,ends,v,np.arange(0,ends[-1]-1e-8,length),length,.8);result=prior.copy()
            result['velocity']=(('time','row','col','component'),a['velocity'].astype('f4'))
            for k in ['support_fraction','valid_duration_s','valid_count']:result[k]=(('time','row','col'),a[k].astype('f4'))
            result.attrs.update(numeric_support_comparison_tolerance=1e-10,science_sha256=signature,threshold=.8)
            result.to_zarr(path,mode='w',zarr_format=2);change=np.isfinite(before).all(-1)!=np.isfinite(a['velocity']).all(-1);records.append(dict(product=path.relative_to(OUT).as_posix(),near_boundary_vector_status_changes=int(change.sum()),velocity_algorithm_unchanged=True,threshold=.8,numeric_epsilon=1e-10));
            if change.any():np.savez_compressed(OUT/'audit'/f'float_boundary_{p.parents[1].name}_{length:g}s.npz',changed_mask=change,old_velocity_at_changed=before[change],new_velocity_at_changed=a['velocity'][change],new_support_at_changed=a['support_fraction'][change])
    p=OUT/'velocity_fields/liege_BU_P1_A1/fudaa_source_ncc/pairs.npz'
    if p.exists():
        z=np.load(p);time_rows=[]
        for length in cfg()['windows_s']:
            target=p.parent/f'window_{length:g}s.npz';old=dict(np.load(target));a=window_mean(z['t_start'],z['t_end'],z['velocity'],np.arange(0,z['t_end'][-1]-1e-8,length),length,.8);change=np.isfinite(old['velocity']).all(-1)!=np.isfinite(a['velocity']).all(-1);np.savez_compressed(target,**a,world_xy=old['world_xy'],reference_mean=old['reference_mean']);records.append(dict(product=target.relative_to(OUT).as_posix(),near_boundary_vector_status_changes=int(change.sum()),threshold=.8,numeric_epsilon=1e-10))
            time_rows.append(dict(window_s=length,fields=len(a['velocity']),coverage=float(np.isfinite(a['velocity']).all(-1).mean()),actual_support_s=float(z['t_end'][-1]),certification='V1_GEOMETRY_HOLDOUT_FAILED',numeric_epsilon=1e-10))
        table(OUT/'validation/liege_time_windows.csv',time_rows)
    dump(marker,dict(science_sha256=signature,records=records,threshold_unchanged=True,explanation='20/25 is exactly80%; float sums at10s produced.79999999999998. Numericalepsilon1e-10 restores mathematical>=80%, not a scientific threshold relaxation. Native PIV arrays unchanged.'))
if __name__=='__main__':run()
