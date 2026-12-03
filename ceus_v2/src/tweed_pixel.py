"""Actual raw-video pixel motion, deliberately without an invented metric scale."""
from .common import *
from scripts.city_production_v11.image_math import ncc
import av,cv2

def run():
    p=DATA/'River_Tweed/Tweed_nadir_scale.MP4';frames=[];times=[]
    with av.open(str(p)) as container:
        stream=container.streams.video[0]
        for f in container.decode(stream):
            if f.pts is None:raise ValueError('Missing video PTS')
            frames.append(f.to_ndarray(format='gray'));times.append(float(f.pts*f.time_base))
            if len(frames)>=151:break
    times=np.array(times);origin=times[0];times-=origin
    if np.any(np.diff(times)<=0):raise ValueError('Video time chain nonmonotonic')
    # Image-derived analysis rectangle, not a verified water mask or human reference.
    xy=np.array([(x,y) for y in range(150,850,50) for x in range(630,1080,50)]);out=[]
    for i in range(0,len(frames)-4,4):
        delta,cc=ncc(frames[i],frames[i+4],xy,32,24)
        for j,(d,q) in enumerate(zip(delta,cc)):out.append(dict(dataset_id='TWEED',survey='I',frame_start=i,frame_end=i+4,t_start_s=times[i],t_end_s=times[i+4],pixel_x=xy[j,0],pixel_y=xy[j,1],displacement_x_px=d[0],displacement_y_px=d[1],u_px_s=d[0]/(times[i+4]-times[i]),v_px_s=d[1]/(times[i+4]-times[i]),correlation=q,motion_valid=bool(np.isfinite(d).all()),water_mask_verified=False,certification='V0_PIXEL_MOTION',reason='mixed water/static analysis domain; camera stabilization and metric scale unresolved'))
    table(OUT/'data_processed/tweed_I_pixel_motion.parquet',out);np.savez_compressed(OUT/'experiments/vision/tweed_I_time_chain.npz',relative_times_s=times,source_pts_origin_s=origin)
    dump(OUT/'validation/tweed_pixel_motion_audit.json',dict(source_sha256=sha(p),frames=len(frames),decoded_intervals=len(times)-1,decoded_span_s=times[-1]-times[0],motion_t_start_s=min(x['t_start_s'] for x in out),motion_t_end_s=max(x['t_end_s'] for x in out),unused_decoded_tail_s=times[-1]-max(x['t_end_s'] for x in out),frame_dt_min_s=np.diff(times).min(),frame_dt_max_s=np.diff(times).max(),vectors=len(out),valid_vectors=sum(x['motion_valid'] for x in out),time_basis='actual decoded frame PTS * time_base',certification='V0',metric_scale='not inferred from current-meter reference',camera_motion_separation='not certified; no physical velocity claim',water_mask='not verified; rectangular analysis support'))
if __name__=='__main__':run()
