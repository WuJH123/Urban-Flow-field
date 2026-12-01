from .pipeline import *
from .io import decode_frames
from scipy.ndimage import label

def read_sensor(path):
    df=pd.read_csv(path)
    if "t_s" not in df.columns and "time_s" in df.columns:df=df.rename(columns={"time_s":"t_s"})
    if "t_s" not in df.columns:raise ValueError("No sensor time column")
    return df

def leitao(cfg):
    comparisons=[];paired=[]
    for p in sorted((ROOT/'data/raw/leitao').glob('*.txt')):
        df=read_sensor(p)
        normalized=df.rename(columns={'t_s':'time_s','RefV_m/s':'radar_bulk_m_s','SSIVV_m/s':'published_ssiv_m_s','RefWD_mm':'water_depth_mm'}).copy()
        normalized['water_depth_m']=normalized.water_depth_mm/1000
        normalized['reference_scope']='bulk_sensor_not_dense_surface_truth'
        save_table(Path('references/leitao_normalized')/(p.stem+'.parquet'),normalized)
        mask=df['RefV_m/s'].notna()&df['SSIVV_m/s'].notna();a=df.loc[mask,'SSIVV_m/s'].to_numpy();b=df.loc[mask,'RefV_m/s'].to_numpy()
        if len(a):
            comparisons.append(dict(sequence=p.stem,n=len(a),mae_m_s=float(np.mean(np.abs(a-b))),rmse_m_s=float(np.sqrt(np.mean((a-b)**2))),bias_m_s=float(np.mean(a-b)),evidence_class='published_SSIV_vs_released_radar_same_TXT_not_new_pipeline_validation'))
            for t,v,r in zip(df.loc[mask,'t_s'],a,b):paired.append(dict(sequence=p.stem,t_ref_s=t,published_ssiv_m_s=v,radar_bulk_m_s=r))
    save_table(Path('validation/leitao_published_comparison.csv'),comparisons)
    save_table(Path('references/leitao_published_pairs.parquet'),paired)
    diagnostic=[]
    for name in cfg['leitao']['selected']:
        frames=[];records=[];start,end=cfg['leitao']['motion_interval_s']
        for r,image in decode_frames(ROOT/'data/raw/leitao'/(name+'.avi')):
            if r['time_s'] is None:continue
            if r['time_s']<start:continue
            if r['time_s']>end:break
            records.append(r);frames.append(cv2.resize(image,None,fx=.5,fy=.5))
        if len(frames)<2:continue
        cv2.imencode('.png',frames[0])[1].tofile(OUT/'masks'/(name+'_candidate_roi_source.png'))
        table=[]
        for i,(a,b) in enumerate(zip(frames[:-1],frames[1:])):
            x,y,u,v,q=motion(a,b,'farneback',32,16);dt=records[i+1]['time_s']-records[i]['time_s']
            for xx,yy,uu,vv in zip(x.ravel()*2,y.ravel()*2,u.ravel()*2,v.ravel()*2):table.append(dict(pair_index=i,t_start=records[i]['time_s'],t_end=records[i+1]['time_s'],pixel_x=xx,pixel_y=yy,dx_px=uu,dy_px=vv,dx_px_per_pts_s=uu/dt if dt>0 else np.nan,dy_px_per_pts_s=vv/dt if dt>0 else np.nan,metric_units_available=False,water_roi_verified=False))
        save_table(Path('native_vectors')/(name+'_pixel_motion.parquet'),table)
        save_table(Path('metadata/analysis_decode')/(name+'.parquet'),records)
        diagnostic.append(dict(sequence=name,pairs=len(frames)-1,geometry='NOT_IDENTIFIABLE',reference_synchronization='NOT_IDENTIFIABLE',observation_operator='NOT_IDENTIFIABLE',new_velocity_validation='BLOCKED',physical_units_published=False))
    dump(OUT/'validation/leitao_physical_report.json',dict(status='BLOCKED',reason='no independently established geometry, clock relation or radar spatial/temporal support in released data; published comparison is descriptive only',published_comparisons=comparisons,new_visual_diagnostics=diagnostic,radar_scale_fit_used=False,clock_offset_fitted=False))

def fixed_count_mask(size,fraction,rng):
    mask=np.zeros(size,dtype=bool)
    mask[rng.choice(size,size=max(1,min(size,round(size*fraction))),replace=False)]=True
    return mask

def reconstruct(cfg):
    reference=np.load(OUT/'references/bodart_unique.npz');xy0=reference['xy'];vel0=reference['velocity'];x0,x1,y0,y1=cfg['bodart']['world_roi']
    select=(xy0[:,0]>=x0)&(xy0[:,0]<=x1)&(xy0[:,1]>=y0)&(xy0[:,1]<=y1)
    chosen=np.flatnonzero(select)[::cfg['sparse']['reference_spatial_stride']];xy=xy0[chosen];ids=np.arange(0,len(vel0),cfg['sparse']['reference_time_stride']);times=(ids+.5)/30
    true=vel0[ids][:,chosen];nt,npnt,_=true.shape
    coords=np.concatenate([np.tile(xy,(nt,1)),np.repeat(times,npnt)[:,None]*cfg['sparse']['time_metric_m_per_s']],axis=1)
    truth=true.reshape(-1,2);valid=np.isfinite(truth).all(-1);rows=[];rng=np.random.default_rng(cfg['seed'])
    # This selected interior rectangle is one connected water component, no banks.
    labels=np.ones(len(coords),int)
    estimated=xr.open_zarr(OUT/'velocity_fields/01_particles/openpiv/pairs.zarr').load()
    ex=estimated.world_x.values;ey=estimated.world_y.values;observed_vision=[]
    for t in times:
        i=int(np.argmin(np.abs(estimated.time.values-t)))
        obs=estimated.velocity.values[i]
        interp=RegularGridInterpolator((np.arange(ex.shape[0]),np.arange(ex.shape[1])),obs,bounds_error=False,fill_value=np.nan)
        # Native regular source pixels -> common world grid, explicitly resampling estimates.
        px=estimated.pixel_x.values;py=estimated.pixel_y.values;k,w,h,_=camera('01_particles')
        pp=project(np.c_[xy,np.zeros(len(xy))],k,w,h)
        rr=(pp[:,1]-py[0,0])/(py[1,0]-py[0,0]);cc=(pp[:,0]-px[0,0])/(px[0,1]-px[0,0]);observed_vision.append(interp(np.c_[rr,cc]))
    vision=np.stack(observed_vision).reshape(-1,2)
    for retention in cfg['sparse']['retention']:
        for task in cfg['sparse']['tasks']:
            if task=='random_space':
                spatial=fixed_count_mask(npnt,retention,rng);obs=np.tile(spatial,nt)
            elif task=='spatial_block':obs=np.tile(xy[:,0] < np.quantile(xy[:,0],retention),nt)
            elif task=='temporal_gap':
                n=max(1,round(nt*(1-retention)));lo=(nt-n)//2;mask=np.ones(nt,bool);mask[lo:lo+n]=False;obs=np.repeat(mask,npnt)
            else:
                width=(x1-x0)*retention;obs=np.concatenate([(xy[:,0]>=x0+(x1-x0-width)*i/max(nt-1,1))&(xy[:,0]<=x0+(x1-x0-width)*i/max(nt-1,1)+width) for i in range(nt)])
            obs &= valid;hold=valid&~obs
            for experiment,values in [('reference_only',truth),('visual_end_to_end',vision)]:
                seen=obs&np.isfinite(values).all(-1)
                for method in cfg['sparse']['methods']:
                    if method=='spacetime_idw':pred=interpolate(coords,values,seen,coords,labels,labels,'idw',cfg['sparse']['neighbors'])
                    else:
                        pred=np.full_like(truth,np.nan)
                        for it in range(nt):
                            sl=slice(it*npnt,(it+1)*npnt)
                            pred[sl]=interpolate(coords[sl,:2],values[sl],seen[sl],coords[sl,:2],method=method,neighbors=cfg['sparse']['neighbors'])
                    score=_score(pred,truth,hold)
                    name=f'{experiment}_{task}_{retention}_{method}'
                    np.savez_compressed(OUT/'reconstruction'/(name+'.npz'),xy=xy,times=times,observed_mask=seen.reshape(nt,npnt),holdout_mask=hold.reshape(nt,npnt),input_values=np.where(seen[:,None],values,np.nan).reshape(nt,npnt,2),prediction=pred.reshape(nt,npnt,2),reference=truth.reshape(nt,npnt,2))
                    rows.append(dict(experiment=experiment,task=task,retention=retention,method=method,actual_observation_fraction=float(seen.mean()),**score))
    save_table(Path('reconstruction/sparse_metrics.csv'),rows)
    dump(OUT/'reconstruction/protocol.json',dict(random_seed=cfg['seed'],reference_group='bodart_sim1',independent_experiments=1,test_points='only valid unobserved positions',water_component='single interior ROI; no bank crossing',time_scale=cfg['sparse']['time_metric_m_per_s'],temporal_gap_note='spatial-only methods cannot fill fully unobserved times; coverage must be reported',vision_reference_resampling='native visual vectors bilinearly sampled for end-to-end benchmark; not additional observations',development_and_test='hyperparameters frozen; no training across scenes',valid_uncertainty=False))

def _score(pred,reference,hold):
    m=hold&np.isfinite(pred).all(-1);err=np.linalg.norm(pred[m]-reference[m],axis=-1)
    return dict(holdout_count=int(hold.sum()),evaluated_count=int(m.sum()),prediction_coverage=float(m.sum()/max(hold.sum(),1)),epe_m_s=float(err.mean()) if len(err) else None,rmse_m_s=float(np.sqrt(np.mean((pred[m]-reference[m])**2))) if len(err) else None)
