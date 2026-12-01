from .pipeline import *
from .pipeline import _metrics

def validate(cfg):
    rows=[]
    for case in cfg['bodart']['cases']:
        for method in cfg['bodart']['methods']:
            folder=case_folder(case,method)
            ds=xr.open_zarr(folder/'pairs.zarr').load()
            for tag,path in [('pairs',folder/'pairs.zarr')]+[(str(length)+'s',folder/f'velocity_{str(length).replace(".","p")}s.zarr') for length in cfg['aggregation_windows_s']]:
                field=ds if tag=='pairs' else xr.open_zarr(path).load()
                tm=field.time.values>=cfg['split']['validation_start_s']
                if tag=='pairs':valid=field.valid.values[tm];dt=float(np.median(field.t_end.values-field.t_start.values))
                else:valid=(field.time_coverage.values[tm].min(-1)>=.5)&np.isfinite(field.velocity.values[tm]).all(-1);dt=None
                m=_metrics(field.velocity.values[tm],field.reference.values[tm],valid,dt,ds.attrs['scale_m_per_pixel'] if dt is not None else None)
                m.update(sequence=case,method=method,time_product=tag,split='test',physical_status=ds.attrs['metric_status'],overlap_reference_time_support='candidate_reference_forward_interval')
                m['coverage']=float(valid.sum()/max(tm.sum()*ds.water_mask.values.sum(),1));rows.append(m)
            rawmask=np.broadcast_to(ds.water_mask.values,ds.valid.shape)&np.isfinite(ds.raw_velocity.values).all(-1)
            raw=_metrics(ds.raw_velocity.values,ds.reference.values,rawmask,float(np.median(ds.t_end.values-ds.t_start.values)),ds.attrs['scale_m_per_pixel'])
            raw.update(sequence=case,method=method,time_product='unfiltered_pairs_all_time',split='diagnostic',physical_status=ds.attrs['metric_status']);rows.append(raw)
    save_table(Path('validation/time_product_metrics.csv'),rows)
    # Evaluate on the original author reference grid, explicitly resampling native
    # estimates, so the resampled products are never described as native observations.
    reference=np.load(OUT/'references/bodart_unique.npz');points=reference['xy'];results=[]
    ds=xr.open_zarr(OUT/'velocity_fields/01_particles/openpiv/pairs.zarr').load();k,w,h,_=camera('01_particles')
    x0,x1,y0,y1=cfg['bodart']['world_roi'];choose=(points[:,0]>=x0)&(points[:,0]<=x1)&(points[:,1]>=y0)&(points[:,1]<=y1)
    points=points[choose];pp=project(np.c_[points,np.zeros(len(points))],k,w,h)
    px=ds.pixel_x.values;py=ds.pixel_y.values
    for i in range(len(ds.time)):
        vals=RegularGridInterpolator((py[:,0],px[0]),ds.velocity.values[i],bounds_error=False,fill_value=np.nan)(pp[:,[1,0]])
        results.append(vals)
    preds=np.stack(results);ref=reference['velocity'][:,choose]
    valid=np.isfinite(preds).all(-1);metrics=_metrics(preds[60:],ref[60:],valid[60:],1/30,ds.attrs['scale_m_per_pixel'])
    dump(OUT/'validation/original_reference_grid_metrics.json',dict(method='native OpenPIV estimates bilinearly resampled onto original author grid; resampling explicitly derived',sequence='01_particles',split='test',metrics=metrics))
    np.savez_compressed(OUT/'validation/original_grid_comparison.npz',xy=points,prediction=preds,reference=ref,valid=valid)
    # Fixed reference lag diagnostics are never used to select or fit the clock.
    lag=[]
    for shift in [-1,0,1]:
        ids=np.arange(1,59);estimated=ds.velocity.values[ids];rv=[]
        for i in ids:
            rv.append(_ref_at(reference['xy'],reference['velocity'][i+shift],ds.world_x.values,ds.world_y.values))
        score=_metrics(estimated,np.stack(rv),ds.valid.values[ids])
        lag.append(dict(reference_index_offset=shift,split='development_only',clock_fitted=False,**score))
    save_table(Path('validation/reference_lag_diagnostic.csv'),lag)
    dump(OUT/'validation/uncertainty_policy.json',dict(statistical_confidence_intervals=False,published_proxies=['match_snr','forward_backward_px','native_reference_residual','valid_fraction','time_coverage','projection_roundtrip','source_GCP_consistency'],missing=['independent geometry covariance','camera capture-clock calibration','cross-covariance of matching and geometry'],statement='No error proxies are represented as calibrated probability or confidence intervals.'))

def _ref_at(xy,field,x,y):
    from .pipeline import _refs_at
    return _refs_at(xy,field,np.c_[x.ravel(),y.ravel()]).reshape(*x.shape,2)

def sensitivities(cfg):
    case='01_particles';k,w,h,_=camera(case);x0,x1,y0,y1=cfg['bodart']['world_roi'];p=ARTICLE/(case+'.mp4');frames=[];times=[]
    for rec,img in decode_frames(p):
        if rec['decoded_index']>55:break
        frames.append(img);times.append(rec['time_s'])
    pts=project(np.array([[x0,y0,0],[x1,y1,0]]),k,w,h)
    left,top=np.floor(pts.min(0)).astype(int);right,bottom=np.ceil(pts.max(0)).astype(int)
    ref=np.load(OUT/'references/bodart_unique.npz');rows=[];settings=cfg['bodart']['sensitivity']
    # Development-only sensitivity, no refit to heldout test observations.
    for window in settings['windows']:
        for overlap in settings['overlaps']:
            for gap in settings['frame_gaps']:
                bias=[];epe=[]
                for i in settings['development_pair_indices']:
                    a=frames[i][top:bottom,left:right];b=frames[i+gap][top:bottom,left:right]
                    x,y,u,v,q=motion(a,b,'openpiv',window,round(window*overlap))
                    xy=unproject(np.c_[x.ravel()+left,y.ravel()+top],k,w,h,0)
                    end=unproject(np.c_[x.ravel()+left+u.ravel(),y.ravel()+top+v.ravel()],k,w,h,0)
                    pred=((end-xy)/(times[i+gap]-times[i])).reshape(*x.shape,2)
                    rv=_ref_at(ref['xy'],ref['velocity'][i:i+gap].mean(0),xy[:,0].reshape(x.shape),xy[:,1].reshape(x.shape))
                    m=_metrics(pred,rv,np.isfinite(pred).all(-1)&(q>=cfg['bodart']['signal_to_noise_min']))
                    if m['n']:bias.append(m['median_rme_percent']);epe.append(m['epe_m_s'])
                rows.append(dict(window_px=window,overlap=overlap,gap_frames=gap,median_of_pair_rme_percent=float(np.median(bias)) if bias else None,mean_epe_m_s=float(np.mean(epe)) if epe else None,split='development_only',production_parameters_changed=False))
    save_table(Path('validation/parameter_sensitivity.csv'),rows)
    # Projection sensitivity only: these plane values are declared scenarios.
    k2,w2,h2,_=camera('02_cloudy');points=np.array([[23,0,0],[24,0,0],[25,0,0.]])
    pix=project(points,k2,w2,h2);out=[]
    for z in cfg['bodart']['case2_plane_z_candidates_m']:
        xy=unproject(pix,k2,w2,h2,z)
        out.append(dict(assumed_plane_z_m=z,max_world_shift_from_z0_m=float(np.linalg.norm(xy-points[:,:2],axis=1).max()),status='sensitivity_scenario_not_established_water_elevation'))
    dump(OUT/'calibration/perspective_plane_sensitivity.json',out)
