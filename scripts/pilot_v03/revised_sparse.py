"""Only real aggregate inputs changed; reuse synthetic trials unchanged."""
from .revised_common import *
from .audit import error
from scripts.pilot_v02.sparse import frozen_mask,predict
import xarray as xr,shutil,warnings
def run():
    init_revised();old=pd.read_csv(OUT/'reconstruction/sparse_final_metrics.csv');rows=[]
    for row in old[old.context.str.startswith('bodart')].to_dict('records'):
        src=OUT/row['prediction_file'];dest=REV/row['prediction_file'];dest.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(src,dest);row['prediction_file']=dest.relative_to(REV).as_posix();row['computation_status']='REUSED_UNCHANGED_SYNTHETIC_INPUTS';rows.append(row)
    for p in (OUT/'reconstruction').glob('bodart*_context.npz'):shutil.copy2(p,REV/'reconstruction'/p.name)
    for name in ['washtreet_test1_upstream','washtreet_test4_upstream','liege_BU_P1_A1']:
        method='fudaa_source_ncc' if name.startswith('liege') else 'deformation_piv';ds=xr.open_zarr(REV/'velocity_fields'/name/method/'window_1s.zarr');v=ds.velocity.values;xy=np.c_[ds.world_x.values,ds.world_y.values];ids=np.linspace(0,len(xy)-1,min(120,len(xy))).astype(int)
        if name.startswith('liege'):ids=ids[(xy[ids,1]>=.6)&(xy[ids,1]<=.8)]
        # One aggregation-window guard on both sides removes shared boundary source frames.
        dev=ds.t_end.values<10-1e-8;test=np.flatnonzero(ds.t_start.values>10+1e-8);test=test[np.linspace(0,len(test)-1,min(30,len(test))).astype(int)];inputs=v[test][:,ids];xy=xy[ids];t=ds.time.values[test];devvalues=v[dev][:,ids]
        with warnings.catch_warnings():warnings.simplefilter('ignore');history=np.nanmean(devvalues,axis=0)
        context=name+'_V1_observed_support_visual';np.savez_compressed(REV/'reconstruction'/(context+'_context.npz'),inputs=inputs,target=inputs,xy=xy,times=t,development_values=devvalues,development_end=ds.t_end.values[dev],test_start=ds.t_start.values[test],test_end=ds.t_end.values[test],history=history,boundary=10,source_time_support_fraction=ds.time_support_fraction.values[test][:,ids]);
        for seed in cfg()['seeds']:
            for rate in cfg()['retention']:
                for task in ['random_space','spatial_block','temporal_gap','moving_fov']:
                    obs=frozen_mask(xy,len(t),rate,task,seed)&np.isfinite(inputs).all(-1);hold=~obs&np.isfinite(inputs).all(-1);observed=np.where(obs[...,None],inputs,np.nan)
                    for method in ['nearest','idw','rbf','spacetime_idw','temporal_linear','historical_mean']:
                        p,tag=predict(xy,t,observed,obs,method,history,24);p[obs]=inputs[obs];metrics=error(p,inputs,hold);file=REV/'reconstruction'/f'{context}_{seed}_{rate:g}_{task}_{method}.npz';np.savez_compressed(file,observed_values=observed,observed_mask=obs,test_mask=hold,target=inputs,prediction=p,error_vector=p-inputs,actual_method=tag);rows.append(dict(context=context,seed=seed,retention=rate,task=task,method=method,actual_method=tag,**metrics,eligible_targets=int(hold.sum()),predicted_fraction_of_targets=metrics['n']/max(int(hold.sum()),1),status='COMPUTED' if metrics['n'] else 'NO_PREDICTABLE_TARGET',reference_type='D_VISUAL_OBSERVED_SUPPORT_NOT_PHYSICAL_TRUTH',prediction_file=file.relative_to(REV).as_posix(),computation_status='RECOMPUTED_CHANGED_TEMPORAL_SUPPORT',topology='unknown wet connectivity; Liege single source wall interval',temporal_task='offline bidirectional' if method in ['temporal_linear','spacetime_idw'] else 'spatial or dev-only history'))
        print('REVISED_SPARSE',context,len(rows),flush=True)
    table(REV/'reconstruction/sparse_final_metrics.csv',rows);dump(REV/'validation/sparse_incremental_recalculation.json',dict(reused_synthetic_trials=int(old.context.str.startswith('bodart').sum()),new_real_trials=sum(r['computation_status'].startswith('RECOMPUTED') for r in rows),source_protocol='two frozen seeds,4rates,4tasks,6methods; target is observed-support visual mean',historical_3360_not_rerun=True,no_changed_Bodart_native_inputs=True))
if __name__=='__main__':run()
