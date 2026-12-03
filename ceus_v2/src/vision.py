from .common import *
from .external import metrics
import cv2
from scripts.city_production_v11.image_math import ncc

def run():
    init();vgc=DATA/'vgc2020/extracted/VGC2020 (dataset)';rows=[];pairs=[];inventory=[]
    for i in range(1,9):
        d=pd.read_csv(vgc/f'Video_{i}'/f'VGC{i}.csv');q=pd.to_numeric(d.q,errors='coerce');ref=float(d.q_ref.iloc[0]);rows.append(dict(video=i,independence_group=f'VGC{i}_USGS_SAME_VIDEO',n_operators=len(d),Q_reference_m3_s=ref,Q_median_m3_s=q.median(),relative_bias_median_pct=100*(q.median()-ref)/ref,relative_error_p05_pct=100*(q.quantile(.05)-ref)/ref,relative_error_p95_pct=100*(q.quantile(.95)-ref)/ref,reference_quantity='discharge; not dense surface velocity'))
    table(OUT/'tables/vgc_operator_discharge.csv',rows)
    summary=pd.read_csv(DATA/'usgs/IVyTools_VGC2020_discharge_summary.csv');summary['recomputed_delta_Q_pct']=100*(summary.Q_IVy_m3s-summary.Q_ref_m3s)/summary.Q_ref_m3s;summary['reported_minus_recomputed_pct']=summary.Delta_Q_pct-summary.recomputed_delta_Q_pct;table(OUT/'tables/usgs_discharge_recalculation.csv',summary)
    # Detect and retain source discrepancies (GDH5 sign), never silently repair.
    unc=pd.read_csv(DATA/'usgs/extracted_ivy_data_v1.4.0.0.csv');table(OUT/'tables/usgs_discharge_uncertainty.csv',unc)
    for i,scale in [(2,.045),(4,.025),(7,.048)]:
        video=next((vgc/f'Video_{i}').glob('*.MP4'),None)
        if video is None:video=next((vgc/f'Video_{i}').glob('*.mp4'))
        rp=DATA/'usgs'/f'GDH{i}_stiv_results.csv'
        if not rp.exists():inventory.append(dict(video=i,status='REFERENCE_DOWNLOAD_BLOCKED'));continue
        ref=pd.read_csv(rp);p=ref.iloc[:,:2].to_numpy(float);cap=cv2.VideoCapture(str(video));fps=cap.get(cv2.CAP_PROP_FPS);frames=[];times=[]
        for k in range(150):
            ok,im=cap.read()
            if not ok:break
            times.append(cap.get(cv2.CAP_PROP_POS_MSEC)/1000);frames.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
        cap.release();lag=4;flowlist={'NCC':[],'Farneback':[]};quality=[];interval_starts=[];interval_ends=[];validp=(p[:,0]>50)&(p[:,0]<frames[0].shape[1]-50)&(p[:,1]>50)&(p[:,1]<frames[0].shape[0]-50)
        for k in range(0,len(frames)-lag,10):
            dt=times[k+lag]-times[k]
            if dt<=0:raise ValueError('Nonpositive decoded interval')
            interval_starts.append(times[k]);interval_ends.append(times[k+lag])
            a,b=frames[k],frames[k+lag];flow,cc=ncc(a,b,p[validp],32,24);full=np.full((len(p),2),np.nan);full[validp]=flow;full[np.r_[np.flatnonzero(validp)[cc<.5]]]=np.nan
            flowlist['NCC'].append(full*scale/dt);quality.append(cc)
            smalla=cv2.resize(a,None,fx=.5,fy=.5);smallb=cv2.resize(b,None,fx=.5,fy=.5);f=cv2.calcOpticalFlowFarneback(smalla,smallb,None,.5,3,21,3,5,1.2,0);jj=np.rint(p*.5).astype(int);good=(jj[:,0]>=0)&(jj[:,0]<f.shape[1])&(jj[:,1]>=0)&(jj[:,1]<f.shape[0]);v=np.full((len(p),2),np.nan);v[good]=f[jj[good,1],jj[good,0]]*2*scale/dt;flowlist['Farneback'].append(v)
        refspeed=ref['Magnitude (m/s)'].to_numpy(float);video_sha=sha(video);durations=np.array(interval_ends)-interval_starts;span=interval_ends[-1]-interval_starts[0]
        for alg,values in flowlist.items():
            a=np.array(values);speed=np.linalg.norm(a,axis=-1);count=np.isfinite(speed).sum(0);valid_duration=(np.isfinite(speed)*durations[:,None]).sum(0);mean=np.divide(np.nansum(speed*durations[:,None],axis=0),valid_duration,out=np.full(len(p),np.nan),where=valid_duration>0)
            for j in range(len(p)):pairs.append(dict(dataset_id='VGC_USGS',video=i,algorithm=alg,point_id=j,pixel_x=p[j,0],pixel_y=p[j,1],speed_m_s=mean[j],reference_m_s=refspeed[j],valid_pairs=count[j],valid_duration_s=valid_duration[j],time_support_fraction=valid_duration[j]/span,t_start_s=interval_starts[0],t_end_s=interval_ends[-1],reference_type='B_EXTERNAL_STIV_VISUAL',reference_time_support='whole source video; current estimate sparsely sampled segment intervals',pairing_level='source pixel coordinate, magnitude only; temporal support mismatch',source_video_sha256=video_sha))
            np.savez_compressed(OUT/f'experiments/vision/VGC{i}_{alg}_arrays.npz',estimated=a,reference_speed=refspeed,pixel_xy=p,times=times,t_start_s=interval_starts,t_end_s=interval_ends,scale_m_px=scale,lag=lag)
        inventory.append(dict(video=i,status='COMPUTED_LIMITED_SUPPORT',fps=fps,decoded_frames=len(frames),decoded_span_s=times[-1]-times[0],t_start_s=interval_starts[0],t_end_s=interval_ends[-1],sampled_duration_s=durations.sum(),sampling_support_fraction=durations.sum()/span,source_scale_m_px=scale,reference_file=rp.name,limitation='STIV external visual reference, not instrument; sparse intervals vs full-video mean; no claimed instantaneous ground truth'))
        print('VISION_VGC',i,len(frames),flush=True)
    pairs=table(OUT/'data_processed/vgc_visual_pairs.parquet',pairs);m=[]
    for key,g in pairs.groupby(['video','algorithm']):m.append(dict(video=key[0],algorithm=key[1],**metrics(g.speed_m_s,g.reference_m_s),coverage=g.speed_m_s.notna().mean(),interpretation='limited-support visual agreement diagnostic'))
    table(OUT/'tables/vgc_visual_metrics.csv',m);table(OUT/'data_registry/vgc_vision_support.csv',inventory)
    # Tweed raw video is preserved and decoded; metric scale is not guessed from drone height.
    p=DATA/'River_Tweed/Tweed_nadir_scale.MP4';cap=cv2.VideoCapture(str(p));ok,im=cap.read();n=cap.get(cv2.CAP_PROP_FRAME_COUNT);fps=cap.get(cv2.CAP_PROP_FPS);cap.release()
    if not ok:raise ValueError('Tweed video unreadable')
    cv2.imencode('.png',cv2.resize(im,(960,540)))[1].tofile(OUT/'experiments/vision/tweed_I_first_frame.png')
    dump(OUT/'validation/tweed_video_eligibility.json',dict(file=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p),frames=n,nominal_fps=fps,resolution=[im.shape[1],im.shape[0]],status='V0_PIXEL_MOTION_ELIGIBLE',metric_velocity='BLOCKED until pixel endpoints of 1.130m scale tripod or source orthorectification established',source_scale_object_m=1.130,scale_not_inferred_from_instrument_velocity=True))
if __name__=='__main__':run()
