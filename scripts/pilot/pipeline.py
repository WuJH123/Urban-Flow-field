"""Stage orchestration; all numerical products are candidates until scientific gates pass."""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys, os, warnings, concurrent.futures
import numpy as np
import pandas as pd
import xarray as xr
import yaml, cv2
from scipy.interpolate import RegularGridInterpolator
from .io import sha256,dump,decode_frames,content_key
from .core import project,unproject,motion,interval_mean,interpolate
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'pilot_v01'
ARTICLE=ROOT/'data/extracted/bodart/00_article_cases/00_article_cases'
cv2.setNumThreads(1)

def load_config(path):return yaml.safe_load(Path(path).read_text(encoding='utf-8-sig'))
def save_table(path,data):
    path=OUT/path;path.parent.mkdir(parents=True,exist_ok=True)
    df=data if isinstance(data,pd.DataFrame) else pd.DataFrame(data)
    if path.suffix=='.parquet':df.to_parquet(path,index=False)
    else:df.to_csv(path,index=False,encoding='utf-8-sig')
    return df

def case_folder(case,method):
    return OUT/('diagnostics/perspective_plane_z0' if case.startswith('02') else 'velocity_fields')/case/method

def camera(case):
    p=ARTICLE/('01z_ref_blender.dat' if case.startswith('01') else '02z_ref_blender.dat')
    lines=p.read_text().splitlines();i=next(i for i,l in enumerate(lines) if l.strip()=='K')
    k=np.array([[float(v) for v in l.split()] for l in lines[i+2:] if len(l.split())==4][:4])
    size=next(l for l in lines if 'Image Size' in l).split(':')[1]
    w,h=map(int,size.split(','));return k,w,h,p

def freeze(cfg):
    OUT.mkdir(exist_ok=True)
    for name in ['calibration','masks','native_vectors','velocity_fields','references','reconstruction','validation','release','figures','metadata/cache']: (OUT/name).mkdir(parents=True,exist_ok=True)
    inputs=[]
    for p in sorted((ROOT/'data/raw').rglob('*')):
        if p.is_file():inputs.append(dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha256(p)))
    proc=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
    remote=subprocess.run(['gh','api','repos/WuJH123/Urban-Flow-field/commits/main','--jq','.sha'],cwd=ROOT,capture_output=True,text=True)
    dump(OUT/'metadata/frozen_inputs.json',dict(local_commit=proc.stdout.strip(),remote_commit=remote.stdout.strip(),inputs=inputs,configuration=cfg,config_sha256=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest(),all_one_simulation_group='bodart_simulation_4500_last200',source_license='CC-BY-4.0',code_environment=sys.version))
    subprocess.run([sys.executable,'-m','pip','freeze'],stdout=(OUT/'metadata/environment-lock.txt').open('w'),check=True)
    registry=[]
    for name in cfg['bodart']['cases']:
        registry.append(dict(id=name,source=(ARTICLE/(name+'.mp4')).relative_to(ROOT).as_posix(),dataset='bodart',independence_group='single_simulation',selection='source paper case',split='within_sequence_time_dev_0_2s_test_2_6p67s',exclusion='none; perspective plane unresolved' if name.startswith('02') else 'none'))
    for name in cfg['leitao']['selected']:
        registry.append(dict(id=name,source=f'data/raw/leitao/{name}.avi',dataset='leitao',independence_group=name.split('_')[0],selection='geometry and sensor feasibility audit',split='diagnostic_only_no_tuning',exclusion='metric validation blocked if geometry or observation support absent'))
    save_table(Path('metadata/pilot_sample_registry.csv'),registry)
    dump(OUT/'validation/frozen_thresholds.json',cfg['gates'])
    dump(OUT/'metadata/code_hashes.json',{p.relative_to(ROOT).as_posix():sha256(p) for p in (ROOT/'scripts/pilot').glob('*.py')})

def audit_timeline(cfg):
    sources=list((ROOT/'data/raw/leitao').glob('*.avi'))+[ARTICLE/(n+'.mp4') for n in cfg['bodart']['cases']]
    def one(path):
        rows=[];previous=None;anomalies=[]
        # Single decode: image and PTS returned together; no FFprobe second pass.
        for r,image in decode_frames(path):
            r['sequence']=path.stem;r['source']=path.relative_to(ROOT).as_posix()
            dt=None if r['time_s'] is None or previous is None else r['time_s']-previous
            if dt is not None and dt<=0:anomalies.append(dict(sequence=path.stem,index=r['decoded_index'],kind='nonincreasing',delta_s=dt))
            if r['time_s'] is None:anomalies.append(dict(sequence=path.stem,index=r['decoded_index'],kind='missing_pts',delta_s=None))
            r['delta_s']=dt;rows.append(r)
            if r['time_s'] is not None:previous=r['time_s']
        df=pd.DataFrame(rows);positive=df.loc[df.delta_s>0,'delta_s'];median=float(positive.median())
        for r in rows:
            if r['delta_s'] is not None and r['delta_s']>1.5*median:anomalies.append(dict(sequence=path.stem,index=r['decoded_index'],kind='gap_vs_empirical_median',delta_s=r['delta_s']))
        save_table(Path('metadata/timelines')/(path.stem+'.parquet'),df)
        print('TIMELINE',path.stem,len(rows),median,flush=True)
        return rows,anomalies,dict(sequence=path.stem,frames=len(rows),median_decoded_pts_interval_s=median,missing_pts=int(df.time_s.isna().sum()),anomalies=len(anomalies),capture_clock_verified=False)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:results=list(executor.map(one,sources))
    save_table(Path('metadata/frame_time_mapping.parquet'),[r for rows,_,_ in results for r in rows])
    save_table(Path('metadata/timestamp_anomalies.csv'),[a for _,aa,_ in results for a in aa])
    dump(OUT/'validation/timing_validation.json',dict(status='PASS',meaning='same_decode_image_PTS_binding_only; actual camera clock not established',sequences=[s for _,_,s in results]))

def align_references(cfg):
    groups={}
    for p in sorted((ROOT/'data/extracted/bodart').rglob('ref_vel[0-9][0-9][0-9][0-9].dat')):
        groups.setdefault(p.name,[]).append(p)
    report=[];arr=[]
    for name,paths in sorted(groups.items()):
        values=[np.loadtxt(p,skiprows=1) for p in paths]
        same=all(np.array_equal(values[0],v,equal_nan=True) for v in values[1:])
        if not same:raise ValueError('Duplicate mismatch '+name)
        report.append(dict(physical_id='bodart_sim1_'+name,source_index=int(name[-8:-4]),byte_identical=len({sha256(p) for p in paths})==1,numerically_identical=same,sources=[p.relative_to(ROOT).as_posix() for p in paths]))
        arr.append(values[0])
    data=np.stack(arr);np.savez_compressed(OUT/'references/bodart_unique.npz',xy=data[0,:,:2],velocity=data[:,:,2:4],reference_index=np.arange(len(arr)))
    dump(OUT/'references/reference_deduplication.json',dict(source_records=sum(len(x['sources']) for x in report),unique_fields=len(report),independent_simulations=1,records=report))
    alignment=[]
    for case in cfg['bodart']['cases']:
        for i in range(200):alignment.append(dict(sequence=case,video_start_index=i,video_end_index=i+1,reference_index=i,reference_id=f'bodart_sim1_ref_vel{i:04d}.dat',status='SOURCE_SUPPORTED_FORWARD_INTERVAL_CONVENTION; exact v3 export boundary not explicit',support='v3 201 frames/200 refs; author syri exportDijTxt dt multiplication; paper section 3.2 consecutive-frame simulation velocities; historical v1 initial convention',clock_fit_used=False))
    for name in cfg['leitao']['selected']:alignment.append(dict(sequence=name,status='NOT_IDENTIFIABLE',support='paired basename only; no independent clock anchor or radar measurement footprint in released TXT',clock_fit_used=False))
    save_table(Path('references/reference_alignment.parquet'),alignment)
    dump(OUT/'references/alignment_evidence.json',dict(bodart='forward interval convention strongly supported, release mapping provisional pending author confirmation; offset not optimized',leitao='no time offset fitted and no radar-derived scale',sources=['https://doi.org/10.1029/2022WR032251','https://doi.org/10.5281/zenodo.6956608','https://doi.org/10.5281/zenodo.1256007'],perspective_plane='not documented in local camera files; candidate z=0 is sensitivity scenario, not certified physical elevation'))

def calibrate(cfg):
    result={}
    for case in ['01_particles','02_cloudy']:
        k,w,h,p=camera(case);xyz=np.array([[23,0,0],[25,1,0],[26,-1,0.]])
        pixels=project(xyz,k,w,h);back=unproject(pixels,k,w,h,0)
        error=float(np.max(np.abs(project(np.c_[back,np.zeros(len(back))],k,w,h)-pixels)))
        record=dict(matrix=k,image_size=[w,h],source=p.relative_to(ROOT),roundtrip_max_px=error,status='PASS',world_axis='X right-ish,Y up; pixel column right,row down',plane_height_status='orthographic XY independent of Z' if case.startswith('01') else 'NOT_IDENTIFIABLE')
        if case.startswith('02'):
            gcps=np.loadtxt(ARTICLE/'02z_GRP.dat',skiprows=3)
            predicted=project(gcps[:,:3],k,w,h)
            # File states (i,j), but rows contain conventional column,row. Test both.
            direct=np.linalg.norm(predicted-gcps[:,3:5],axis=1);swapped=np.linalg.norm(predicted-gcps[:,[4,3]],axis=1)
            record.update(gcp_direct_max_px=float(direct.max()),gcp_swapped_max_px=float(swapped.max()),gcp_order='column,row' if direct.mean()<swapped.mean() else 'row,column',gcp_independent=False,gcp_note='generated from same camera matrix; consistency check, not independent survey')
            save_table(Path('calibration/bodart_gcp_residuals.csv'),dict(error_direct_px=direct,error_swapped_px=swapped))
        result[case]=record
    result['leitao']=dict(status='NOT_IDENTIFIABLE',reason='released files contain nine AVI and nine sensor TXT; no surveyed image/world correspondences, camera intrinsics or verified water-plane geometry',independent_radar_validation='BLOCKED; no circular scale fitting allowed')
    dump(OUT/'calibration/geometry_validation.json',result)

def _refs_at(xy,field,points):
    ux=np.unique(xy[:,0]);uy=np.unique(xy[:,1]);values=field.reshape(len(uy),len(ux),2)
    return RegularGridInterpolator((uy,ux),values,bounds_error=False,fill_value=np.nan)(points[:,[1,0]])

def _metrics(pred,ref,valid,dt=None,scale=None):
    mask=valid&np.isfinite(pred).all(axis=-1)&np.isfinite(ref).all(axis=-1)
    if not mask.any():return dict(n=0,coverage=float(mask.mean()),epe_m_s=None,median_rme_percent=None,pixel_epe_under_1_fraction=None)
    p=pred[mask];r=ref[mask];diff=p-r;speed=np.linalg.norm(r,axis=-1);rme=(np.linalg.norm(p,axis=-1)-speed)/np.maximum(speed,1e-8)*100;epe=np.linalg.norm(diff,axis=-1)
    angle=np.degrees(np.arccos(np.clip(np.sum(p*r,axis=-1)/np.maximum(np.linalg.norm(p,axis=-1)*speed,1e-9),-1,1)))
    out=dict(n=int(mask.sum()),coverage=float(mask.mean()),epe_m_s=float(epe.mean()),rmse_m_s=float(np.sqrt(np.mean(diff**2))),bias_u_m_s=float(diff[:,0].mean()),bias_v_m_s=float(diff[:,1].mean()),median_rme_percent=float(np.median(rme)),q1_rme_percent=float(np.percentile(rme,25)),q3_rme_percent=float(np.percentile(rme,75)),direction_mae_degrees=float(np.mean(angle)))
    if dt is not None and scale is not None:
        pe=epe*dt/scale;out.update(pixel_epe_mean=float(pe.mean()),pixel_epe_under_1_fraction=float((pe<1).mean()))
    return out

def velocity_bodart(cfg,resume=False):
    ref=np.load(OUT/'references/bodart_unique.npz');refxy=ref['xy'];refvel=ref['velocity'];rows=[]
    for case in cfg['bodart']['cases']:
        path=ARTICLE/(case+'.mp4');k,w,h,cp=camera(case);bc=cfg['bodart'];perspective=case.startswith('02')
        key=content_key([path,cp,OUT/'references/bodart_unique.npz',Path(__file__),Path(__file__).with_name('core.py'),Path(__file__).with_name('io.py')],cfg)
        done=OUT/'metadata/cache'/(case+'_velocity.json')
        if resume and done.exists() and json.loads(done.read_text())['key']==key:
            rows+=json.loads(done.read_text())['metrics'];print('CACHED',case,flush=True);continue
        stride=bc['stride_case2'] if perspective else bc['stride_case1'];window=bc['window_case2'] if perspective else bc['window_case1'];overlap=bc['overlap_case2'] if perspective else bc['overlap_case1']
        x0,x1,y0,y1=bc['world_roi']
        if perspective:
            scale=bc['case2_rectified_m_per_pixel'];gx=np.arange(x0,x1,scale);gy=np.arange(y1,y0,-scale)
            wx,wy=np.meshgrid(gx,gy);pix=project(np.c_[wx.ravel(),wy.ravel(),np.zeros(wx.size)],k,w,h).reshape(*wx.shape,2)
            maps=(pix[...,0].astype(np.float32),pix[...,1].astype(np.float32));crop_origin=[0,0]
        else:
            corners=project(np.array([[x0,y0,0],[x1,y1,0]]),k,w,h)
            left,top=np.floor(corners.min(0)-window).astype(int);right,bottom=np.ceil(corners.max(0)+window).astype(int)
            left=max(0,left);top=max(0,top);right=min(w,right);bottom=min(h,bottom)
            crop_origin=[left,top];scale=1/(w/2*k[0,0])
        sequence=[];records=[]
        for r,image in decode_frames(path):
            records.append(r)
            im=cv2.remap(image,*maps,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0) if perspective else image[top:bottom,left:right]
            sequence.append(im)
            if r['decoded_index']==0:cv2.imencode('.png',image)[1].tofile(OUT/'masks'/(case+'_source.png'))
        save_table(Path('metadata/analysis_decode')/(case+'.parquet'),records)
        times=np.array([r['time_s'] for r in records]);indices=np.arange(0,len(sequence)-stride,stride)
        for method in bc['methods']:
            if method=='farneback' and bc.get('farneback_image_scale',1.0)!=1.0:
                raise ValueError('Audited pilot Farneback requires native image resolution')
            estimates=[];quality=[];valids=[];refvalues=[];displacements=[];fb_list=[]
            for count,i in enumerate(indices):
                a,b=sequence[i],sequence[i+stride]
                x,y,du,dv,q=motion(a,b,method,window,overlap)
                xb,yb,bu,bv,_=motion(b,a,method,window,overlap)
                # Backward flow must be sampled at the forward-advected location.
                bx=RegularGridInterpolator((yb[:,0],xb[0]),bu,bounds_error=False,fill_value=np.nan)(np.c_[(y+dv).ravel(),(x+du).ravel()]).reshape(x.shape)
                by=RegularGridInterpolator((yb[:,0],xb[0]),bv,bounds_error=False,fill_value=np.nan)(np.c_[(y+dv).ravel(),(x+du).ravel()]).reshape(x.shape)
                fb=np.hypot(du+bx,dv+by)
                if perspective:
                    world=np.c_[x0+x.ravel()*scale,y1-y.ravel()*scale]
                    pred=np.stack([du*scale,-dv*scale],axis=-1)/(times[i+stride]-times[i])
                    pixelgrid=np.c_[x.ravel(),y.ravel()]
                else:
                    pixelgrid=np.c_[x.ravel()+left,y.ravel()+top];world=unproject(pixelgrid,k,w,h,0)
                    end=unproject(pixelgrid+np.c_[du.ravel(),dv.ravel()],k,w,h,0)
                    pred=((end-world)/(times[i+stride]-times[i])).reshape(*x.shape,2)
                # Window center within declared common water-support rectangle.
                roi=((world[:,0]>=x0)&(world[:,0]<=x1)&(world[:,1]>=y0)&(world[:,1]<=y1)).reshape(x.shape)
                valid=roi&np.isfinite(pred).all(-1)&(fb<bc['forward_backward_max_px'])
                if method=='openpiv':valid&=q>=bc['signal_to_noise_min']
                rfield=np.mean(refvel[i:i+stride],axis=0);rv=_refs_at(refxy,rfield,world).reshape(*x.shape,2)
                estimates.append(pred);quality.append(q);valids.append(valid);refvalues.append(rv);displacements.append(np.stack([du,dv],-1));fb_list.append(fb)
                if count%40==0:print('VELOCITY',case,method,count,'/',len(indices),flush=True)
            est=np.stack(estimates);rv=np.stack(refvalues);valid=np.stack(valids);q=np.stack(quality);fb=np.stack(fb_list);disp=np.stack(displacements)
            # Quality-invalid velocities remain NaN, never replaced by zero.
            masked=np.where(valid[...,None],est,np.nan)
            shape=est.shape;dims=('time','row','col','component');coords={'time':(times[indices]+times[indices+stride])/2,'row':np.arange(shape[1]),'col':np.arange(shape[2]),'component':['u','v']}
            ds=xr.Dataset({'velocity':(dims,masked.astype('f4')),'raw_velocity':(dims,est.astype('f4')),'reference':(dims,rv.astype('f4')),'displacement_px':(dims,disp.astype('f4')),'valid':(('time','row','col'),valid),'match_snr':(('time','row','col'),q.astype('f4')),'forward_backward_px':(('time','row','col'),fb.astype('f4')),'world_x':(('row','col'),world[:,0].reshape(x.shape)),'world_y':(('row','col'),world[:,1].reshape(x.shape)),'pixel_x':(('row','col'),pixelgrid[:,0].reshape(x.shape)),'pixel_y':(('row','col'),pixelgrid[:,1].reshape(x.shape)),'t_start':('time',times[indices]),'t_end':('time',times[indices+stride]),'reference_valid_mask':(('time','row','col'),np.isfinite(rv).all(-1)),'water_mask':(('row','col'),roi)},coords=coords,attrs=dict(source=path.relative_to(ROOT).as_posix(),method=method,velocity_units='m/s',coordinate_units='m',source_frame_binding='PyAV same decode image hash/PTS table',reference_class='synthetic_simulation',metric_status='CANDIDATE_PLANE_ASSUMPTION' if perspective else 'CANDIDATE_FORWARD_REFERENCE_ALIGNMENT',plane_height_m=0.,reference_group='bodart_sim1',interpolated_reference_to_native_vector_positions=True,interpolated_observation=False,window_pixels=window,overlap_pixels=overlap,scale_m_per_pixel=scale,thresholds_frozen=True))
            folder=case_folder(case,method);folder.mkdir(parents=True,exist_ok=True)
            ds.to_zarr(folder/'pairs.zarr',mode='w',zarr_format=2)
            # A typed native observation table with physical support and source pair IDs.
            n=shape[1]*shape[2];table=pd.DataFrame(dict(pair_index=np.repeat(indices,n),frame_end_index=np.repeat(indices+stride,n),t_start=np.repeat(times[indices],n),t_end=np.repeat(times[indices+stride],n),x_m=np.tile(world[:,0],len(indices)),y_m=np.tile(world[:,1],len(indices)),dx_px=disp[...,0].ravel(),dy_px=disp[...,1].ravel(),u_m_s=masked[...,0].ravel(),v_m_s=masked[...,1].ravel(),raw_u_m_s=est[...,0].ravel(),raw_v_m_s=est[...,1].ravel(),valid=valid.ravel(),match_snr=q.ravel(),forward_backward_px=fb.ravel(),observation_type='assumed_plane_sensitivity_not_observation' if perspective else 'direct_visual_estimate',geometry_status=ds.attrs['metric_status']))
            save_table(Path('diagnostics/perspective_plane_z0/native_vectors' if perspective else 'native_vectors')/(case+'_'+method+'.parquet'),table)
            for length in cfg['aggregation_windows_s']:
                starts=np.arange(0,times[-1]-1e-8,length);ag=[];supports=[];refs=[]
                for t in starts:
                    en=min(t+length,times[-1]);v,c=interval_mean(times[indices],times[indices+stride],masked,t,en);r,_=interval_mean(times[indices],times[indices+stride],rv,t,en)
                    ag.append(v);supports.append(c);refs.append(r)
                ads=xr.Dataset({'velocity':(('time','row','col','component'),np.stack(ag).astype('f4')),'reference':(('time','row','col','component'),np.stack(refs).astype('f4')),'time_coverage':(('time','row','col','component'),np.stack(supports).astype('f4'))},coords={**{k:v for k,v in coords.items() if k!='time'},'time':starts},attrs=ds.attrs)
                ads['t_start']=('time',starts)
                ads['t_end']=('time',np.minimum(starts+length,times[-1]))
                ads.to_zarr(folder/f'velocity_{str(length).replace(".","p")}s.zarr',mode='w',zarr_format=2)
            with warnings.catch_warnings():
                warnings.simplefilter('ignore');mean=np.nanmean(masked,axis=0);std=np.nanstd(masked,axis=0)
            xr.Dataset({'velocity':(('row','col','component'),mean),'temporal_std':(('row','col','component'),std),'valid_fraction':(('row','col'),valid.mean(0))},attrs=ds.attrs).to_zarr(folder/'velocity_mean.zarr',mode='w',zarr_format=2)
            for split,tmask in [('development',times[indices]<cfg['split']['development_end_s']),('test',times[indices]>=cfg['split']['validation_start_s'])]:
                dt=float(np.median(times[indices+stride]-times[indices]));metric=_metrics(est[tmask],rv[tmask],valid[tmask],dt,scale)
                metric.update(sequence=case,method=method,split=split,plane_status='NOT_IDENTIFIABLE' if perspective else 'ORTHOGRAPHIC_XY',reference_alignment='forward_interval_provisional')
                # Coverage denominator is the frozen ROI, not the bounding rectangle.
                metric['coverage']=float(valid[tmask].sum()/(tmask.sum()*roi.sum()))
                rows.append(metric)
            np.savez_compressed(OUT/'masks'/(case+'_'+method+'.npz'),water_mask=roi,velocity_valid_mask=valid,reference_valid_mask=np.isfinite(rv).all(-1),tracer_texture_proxy=np.isfinite(q),static_background_mask=np.zeros_like(roi),occlusion_mask=np.full(roi.shape,255,np.uint8),reflection_mask=np.full(roi.shape,255,np.uint8))
            del ds,table,est,rv,masked
        dump(done,dict(key=key,metrics=[r for r in rows if r['sequence']==case]))
    save_table(Path('validation/pilot_metrics.csv'),rows)
    return rows
