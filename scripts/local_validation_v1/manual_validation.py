"""Actual reviewer submissions, deduplication, support-matched PTV/PIV checks."""
from .common import *
from scipy.spatial import cKDTree
from scripts.pilot_v02.liege import project_camera
import cv2
def run():
    init();folder=OUT/'fixed/annotation_workbench';file=folder/'human_reviews.jsonl';tasks={t['task_id']:t for t in json.loads((folder/'tasks.json').read_text(encoding='utf8'))};submissions=[];bad=[]
    if file.exists():
        for n,line in enumerate(file.read_text(encoding='utf8').splitlines()):
            try:submissions.append(json.loads(line))
            except json.JSONDecodeError:bad.append(n+1)
    names=list(dict.fromkeys(r['reviewer'] for r in submissions if r.get('reviewer')));identities={name:f'reviewer_{i+1:02}' for i,name in enumerate(names)}
    # Mapping stays local; public records have pseudonymous reviewer identifiers.
    dump(folder/'reviewer_identity_map.local.json',identities);public=[]
    for r in submissions:public.append({k:v for k,v in r.items() if k!='reviewer'}|{'reviewer_id':identities[r['reviewer']]})
    dump(OUT/'fixed/human_review_snapshot.json',dict(submissions=public,incomplete_lines=bad,raw_local_file_sha256=sha(file) if file.exists() else None))
    latest={r['task_id']:r for r in public};camera=np.array(json.loads((folder/'camera.json').read_text(encoding='utf8'))['camera']);plane=np.c_[camera[:,0],camera[:,1],camera[:,2]*.1+camera[:,3]];inverse=np.linalg.inv(plane);piv=np.load(ROOT/'pilot_v03/velocity_fields/liege_BU_P1_A1/fudaa_source_ncc/pairs.npz');tree=cKDTree(piv['world_xy']);pairs=[];tracks=[];audit=[]
    def world(p):
        q=cv2.perspectiveTransform(np.asarray(p,dtype='f8')[None],inverse)[0];return q[:,::-1] # paper X=FudaaY, paperY=FudaaX
    for task_id,r in latest.items():
        task=tasks.get(task_id);coords=r.get('coordinates',[]);clicked=[i for i,p in enumerate(coords) if p is not None];accepted=r['status']=='HUMAN_REVIEWED' and r.get('material_type')=='MATERIAL_TRACER' and task is not None and len(clicked)>=2;audit.append(dict(task_id=task_id,status=r['status'],material_type=r.get('material_type'),reviewer_id=r['reviewer_id'],clicked_frames=len(clicked),accepted_material_track=accepted,independent_repeat_review=False))
        if not accepted:continue
        xy=np.array([coords[i] for i in clicked],float);times=np.array([task['frames'][i]['time_s'] for i in clicked]);wp=world(xy);valid_bounds=all(0<=p[0]<task['frames'][i]['shape'][1] and 0<=p[1]<task['frames'][i]['shape'][0] for p,i in zip(xy,clicked))
        if not valid_bounds:audit[-1]['accepted_material_track']=False;continue
        start_index=len(pairs)
        for j in range(len(clicked)-1):
            a,b=times[j:j+2];dt=b-a;target=(wp[j+1]-wp[j])/dt;sample=np.stack([wp[j],(wp[j]+wp[j+1])/2,wp[j+1]]);distance,index=tree.query(sample,k=1,p=np.inf);support=bool((distance<=.01+1e-10).all());ids=np.flatnonzero((piv['t_start']+8>=a-1e-8)&(piv['t_end']+8<=b+1e-8));duration=0.;est=[];rawest=[];weights=[]
            for k in ids:
                w=float(piv['t_end'][k]-piv['t_start'][k]);vv=piv['velocity'][k,index];rr=piv['raw_velocity'][k,index];est.append((vv[0]+4*vv[1]+vv[2])/6 if np.isfinite(vv).all() and support else [np.nan,np.nan]);rawest.append((rr[0]+4*rr[1]+rr[2])/6 if np.isfinite(rr).all() and support else [np.nan,np.nan]);weights.append(w)
            matched=len(est)>0 and np.isfinite(est).all() and abs(sum(weights)-dt)<1e-6;rawmatched=len(rawest)>0 and np.isfinite(rawest).all() and abs(sum(weights)-dt)<1e-6;pred=np.average(est,axis=0,weights=weights) if matched else np.array([np.nan,np.nan]);rawpred=np.average(rawest,axis=0,weights=weights) if rawmatched else np.array([np.nan,np.nan]);predend=wp[j]+pred*dt;pixelend=project_camera(np.array([[predend[1],predend[0],.1]]),camera)[0] if matched else np.array([np.nan,np.nan]);angle=np.degrees(np.arccos(np.clip(pred@target/(np.linalg.norm(pred)*np.linalg.norm(target)),-1,1))) if matched and min(np.linalg.norm(pred),np.linalg.norm(target))>1e-8 else np.nan
            pairs.append(dict(task_id=task_id,reviewer_id=r['reviewer_id'],t_start_s=a,t_end_s=b,pixel_x0=xy[j,0],pixel_y0=xy[j,1],pixel_x1=xy[j+1,0],pixel_y1=xy[j+1,1],world_x0_m=wp[j,0],world_y0_m=wp[j,1],world_x1_m=wp[j+1,0],world_y1_m=wp[j+1,1],reference_u_m_s=target[0],reference_v_m_s=target[1],piv_u_m_s=pred[0],piv_v_m_s=pred[1],raw_piv_u_m_s=rawpred[0],raw_piv_v_m_s=rawpred[1],matched=matched,raw_matched=rawmatched,spatial_support_present=support,maximum_chebyshev_grid_distance_m=float(distance.max()),piv_support_s=sum(weights),epe_m_s=float(np.linalg.norm(pred-target)) if matched else None,raw_epe_m_s=float(np.linalg.norm(rawpred-target)) if rawmatched else None,pixel_epe=float(np.linalg.norm(pixelend-xy[j+1])) if matched else None,u_absolute_error_m_s=abs(pred[0]-target[0]) if matched else None,v_absolute_error_m_s=abs(pred[1]-target[1]) if matched else None,direction_error_deg=angle,annotation_error_px=None,annotation_uncertainty_status='UNKNOWN_NO_INDEPENDENT_REPEAT',reference_type='HUMAN_REVIEWED_TRACK',evidence_level='B',support='Simpson samples along actual annotated path; fixed IA20 box .01m halfwidth; no velocity-nearest search'))
        own=pairs[start_index:];matched_rows=[x for x in own if x['matched']];tracks.append(dict(task_id=task_id,reviewer_id=r['reviewer_id'],frames=len(clicked),t_start_s=times[0],t_end_s=times[-1],duration_s=times[-1]-times[0],endpoint_displacement_px=float(np.linalg.norm(xy[-1]-xy[0])),matched_intervals=len(matched_rows),intervals=len(own),mean_interval_epe_m_s=float(np.mean([x['epe_m_s'] for x in matched_rows])) if matched_rows else None,source_acquisition='Liege_BU_P1',temporal_clip=task['clip'],reference_type='HUMAN_REVIEWED_TRACK',independent_repeat_review=False))
    table(OUT/'fixed/human_review_audit.csv',audit);table(OUT/'fixed/reviewed_tracks.parquet',tracks);table(OUT/'fixed/trajectory_piv_comparison.parquet',pairs)
    used=np.unique(np.concatenate([np.flatnonzero((piv['t_start']+8>=r['t_start_s']-1e-8)&(piv['t_end']+8<=r['t_end_s']+1e-8)) for r in pairs])) if pairs else np.array([],int)
    np.savez_compressed(OUT/'fixed/frozen_piv_support_subset.npz',world_xy=piv['world_xy'],velocity=piv['velocity'][used],raw_velocity=piv['raw_velocity'][used],t_start=piv['t_start'][used],t_end=piv['t_end'][used],source_sha256=sha(ROOT/'pilot_v03/velocity_fields/liege_BU_P1_A1/fudaa_source_ncc/pairs.npz'))
    valid=[r for r in pairs if r['matched']];raw=[r for r in pairs if r['raw_matched']];report=dict(status='PASS_LIMITED' if valid else 'BLOCKED',actual_submission_events=len(submissions),unique_latest_reviewed_tasks=len(latest),accepted_unique_material_tracks=len(tracks),reviewers=len(set(r['reviewer_id'] for r in public)),temporal_clips=len(set(r['temporal_clip'] for r in tracks)),independent_acquisitions=1 if tracks else 0,independent_repeat_reviews=0,duplicate_save_events=len(submissions)-len(latest),reference_intervals=len(pairs),quality_accepted_matching_intervals=len(valid),raw_matching_intervals=len(raw),matched_fraction=len(valid)/max(len(pairs),1),physical_epe_m_s=float(np.mean([r['epe_m_s'] for r in valid])) if valid else None,pixel_epe=float(np.mean([r['pixel_epe'] for r in valid])) if valid else None,raw_physical_epe_m_s=float(np.mean([r['raw_epe_m_s'] for r in raw])) if raw else None,reference_type='HUMAN_REVIEWED_TRACK_B',annotation_uncertainty='UNKNOWN; same-reviewer repeated saves are not independent repeat annotation',geometry='shared original camera calibration and waterZ.1m; not independent physical instrument truth',sampling='automatic feature candidates manually reviewed; source-optical-condition coverage limited',source_human_file_snapshot_sha256=sha(OUT/'fixed/human_review_snapshot.json'))
    # A second comparison samples the SAME frozen IA20/source search at the
    # actual annotated initial locations. End-point labels never enter NCC.
    import av
    from scripts.pilot_v03.liege import correlate
    needed_times={round(r['t_start_s'],6) for r in pairs}|{round(r['t_end_s'],6) for r in pairs};frames={};video=ROOT/'pilot_v02/sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1/BU_P1_P2490406.MOV'
    if needed_times:
        with av.open(str(video)) as c:
            for f in c.decode(video=0):
                t=float(f.pts*f.time_base)
                if round(t,6) in needed_times:frames[round(t,6)]=f.to_ndarray(format='gray')
                if t>max(needed_times)+.1:break
    local=[];patcha=[];patchb=[];offset=np.arange(64)-32;dx,dy=np.meshgrid(offset*.001,-offset*.001)
    for r in pairs:
        a,b=round(r['t_start_s'],6),round(r['t_end_s'],6)
        if a not in frames or b not in frames:continue
        X=r['world_y0_m']+dx;Y=r['world_x0_m']+dy;raw=project_camera(np.c_[X.ravel(),Y.ravel(),np.full(X.size,.1)],camera).reshape(64,64,2).astype('f4');pa=cv2.remap(frames[a],raw[:,:,0],raw[:,:,1],cv2.INTER_LINEAR);pb=cv2.remap(frames[b],raw[:,:,0],raw[:,:,1],cv2.INTER_LINEAR);disp,corr=correlate(pa,pb,np.array([[32,32]]));dt=b-a;estimate=np.array([-disp[0,1],disp[0,0]])*.001/dt;quality=np.isfinite(estimate).all() and .6<=corr[0]<=.98 and np.linalg.norm(estimate)<=.45 and (estimate>=-.1).all() and (estimate<=.45).all();truth=np.array([r['reference_u_m_s'],r['reference_v_m_s']]);end=np.array([r['world_x0_m'],r['world_y0_m']])+estimate*dt;uv=project_camera(np.array([[end[1],end[0],.1]]),camera)[0] if np.isfinite(estimate).all() else [np.nan,np.nan];local.append(dict(task_id=r['task_id'],reviewer_id=r['reviewer_id'],t_start_s=a,t_end_s=b,reference_u_m_s=truth[0],reference_v_m_s=truth[1],local_ncc_u_m_s=estimate[0],local_ncc_v_m_s=estimate[1],correlation=corr[0],quality_accepted=bool(quality),epe_m_s=float(np.linalg.norm(estimate-truth)) if np.isfinite(estimate).all() else None,pixel_epe=float(np.linalg.norm(np.array(uv)-[r['pixel_x1'],r['pixel_y1']])) if np.isfinite(estimate).all() else None,spatial_support='IA20/1mm perpx centered on actual annotated initial position; no endpoint used in image matching',geometry_scope='shared nominal z.1m plane; extrapolated locations remain conditional'));patcha.append(pa);patchb.append(pb)
    table(OUT/'fixed/trajectory_local_ncc_comparison.parquet',local);np.savez_compressed(OUT/'fixed/trajectory_local_image_support.npz',first_patches=np.array(patcha),second_patches=np.array(patchb),correlation=np.array([r['correlation'] for r in local]),source_IA_px=20,search_left=18,search_right=5,search_top=18,search_bottom=5)
    good=[r for r in local if r['quality_accepted']];report.update(local_position_comparisons=len(local),local_quality_accepted_intervals=len(good),local_physical_epe_m_s=float(np.mean([r['epe_m_s'] for r in good])) if good else None,local_pixel_epe=float(np.mean([r['pixel_epe'] for r in good])) if good else None,local_protocol='frozen source method; manual initial positions only; original grid coverage stays separately reported')
    if good:report['status']='PASS_LIMITED'
    dump(OUT/'reports/fixed_core_validation_report.json',report);dump(OUT/'validation/manual_trajectory_validation.json',report);print('ACTUAL_HUMAN_VALIDATION',json.dumps(clean(report),ensure_ascii=True),flush=True)
if __name__=='__main__':run()
