"""P09 only changed-product regression, two frozen seeds, explicit targets."""
from .common import *
from .audit import error
from scripts.pilot_v02.sparse import frozen_mask,predict
import xarray as xr,warnings
def contexts():
    z=np.load(OUT/'references/bodart_fair_01_particles_ncc.npz');t=(z['t_start']+z['t_end'])/2
    yield 'bodart_A',z['reference'],z['reference'],z['world_xy'],t,z['t_start'],z['t_end'],2,'C_SYNTHETIC_CONDITIONAL_FORWARD_I'
    yield 'bodart_B',z['prediction'],z['reference'],z['world_xy'],t,z['t_start'],z['t_end'],2,'C_SYNTHETIC_CONDITIONAL_FORWARD_I'
    for test in [1,4]:
        p=OUT/f'velocity_fields/washtreet_test{test}_upstream/deformation_piv/window_1s.zarr'
        if p.exists():
            ds=xr.open_zarr(p);v=ds.velocity.values.reshape(len(ds.time),-1,2);xy=np.c_[ds.world_x.values.ravel(),ds.world_y.values.ravel()]
            yield f'washtreet_test{test}_V1_visual_diagnostic',v,v,xy,ds.time.values,ds.t_start.values,ds.t_end.values,10,'D_VISUAL_HOLDOUT_NOT_PHYSICAL_TRUTH'
    p=OUT/'velocity_fields/liege_BU_P1_A1/fudaa_source_ncc/window_1s.npz'
    if p.exists():
        z=np.load(p);domain=(z['world_xy'][:,1]>=.6)&(z['world_xy'][:,1]<=.8)
        yield 'liege_V1_visual_diagnostic',z['velocity'][:,domain],z['velocity'][:,domain],z['world_xy'][domain],(z['t_start']+z['t_end'])/2,z['t_start'],z['t_end'],10,'D_VISUAL_HOLDOUT_NOT_PHYSICAL_TRUTH'
def run():
    rows=[];contexts_summary=[];methods=['nearest','idw','rbf','spacetime_idw','temporal_linear','historical_mean']
    for name,inputs,target,xy,t,starts,ends,boundary,evidence in contexts():
        ids=np.linspace(0,len(xy)-1,min(120,len(xy))).astype(int);dev=ends<=boundary+1e-8;test=np.flatnonzero(starts>=boundary-1e-8);test=test[np.linspace(0,len(test)-1,min(30,len(test))).astype(int)];source=inputs[test][:,ids];truth=target[test][:,ids];xy=xy[ids];times=t[test];devvalues=inputs[dev][:,ids]
        with warnings.catch_warnings():warnings.simplefilter('ignore');history=np.nanmean(devvalues,axis=0)
        cp=OUT/'reconstruction'/(name+'_context.npz');np.savez_compressed(cp,inputs=source,target=truth,xy=xy,times=times,test_start=starts[test],test_end=ends[test],development_values=devvalues,development_end=ends[dev],history=history,boundary=boundary)
        for seed in cfg()['seeds']:
            for rate in cfg()['retention']:
                for task in ['random_space','spatial_block','temporal_gap','moving_fov']:
                    observed=frozen_mask(xy,len(times),rate,task,seed)&np.isfinite(source).all(-1);hold=~observed&np.isfinite(truth).all(-1);values=np.where(observed[...,None],source,np.nan)
                    for method in methods:
                        p,tag=predict(xy,times,values,observed,method,history,24);p[observed]=source[observed];m=error(p,truth,hold);path=OUT/'reconstruction'/f'{name}_{seed}_{rate:g}_{task}_{method}.npz';np.savez_compressed(path,observed_values=values,observed_mask=observed,test_mask=hold,target=truth,prediction=p,error_vector=p-truth,actual_method=tag)
                        rows.append(dict(context=name,seed=seed,retention=rate,task=task,method=method,actual_method=tag,**m,eligible_targets=int(hold.sum()),predicted_fraction_of_targets=m['n']/max(int(hold.sum()),1),status='PASS_COMPUTED' if m['n'] else 'REJECTED_NO_PREDICTABLE_TARGET',reference_type=evidence,prediction_file=path.relative_to(OUT).as_posix(),topology='single analysis domain; no certified wet-road connectivity',temporal_task='offline bidirectional, no real-time claim' if method in ['temporal_linear','spacetime_idw'] else 'frozen spatial/development history'))
        contexts_summary.append(dict(context=name,evidence=evidence,points=len(xy),test_times=len(times),development_times=int(dev.sum()),max_development_end_s=float(ends[dev].max()),min_test_start_s=float(starts[test].min()),history_uses_test=False))
        print('SPARSE_FINAL',name,len(rows),flush=True)
    table(OUT/'reconstruction/sparse_final_metrics.csv',rows);dump(OUT/'benchmark/sparse_reference_protocol.json',dict(seeds=cfg()['seeds'],retention=cfg()['retention'],methods=methods,contexts=contexts_summary,same_simulation_not_independent_contexts=True,affected_products_only=True,real_targets='visual completion consistency only; unqualified products explicitly diagnostic',no_optimized_test_threshold=True))
    dump(OUT/'benchmark/leakage_audit.json',dict(status='PASS' if all(r['max_development_end_s']<=r['min_test_start_s']+1e-7 for r in contexts_summary) else 'FAIL',contexts=contexts_summary,observed_target_disjoint=True,overlapping_windows='nonoverlapping1s windows; crossing dev/test excluded; Bodart rawdisjoint intervals',same_original_video_variants='same physical group, not independent cross-source generalization',test_targets_not_used_for_fit=True))
    dump(OUT/'benchmark/topology_validation.json',dict(status='PASS_LIMITED',washtreet='UNKNOWN_WATER_AND_WALL_MASK; no road topology certification',liege='source wallsFudaaX[.6,.8] single subsection; excluded outside; no inter-street paths',synthetic='fixed reference domain; no artificial urban topology',cross_wall_reconstruction_claim=False))
if __name__=='__main__':run()
