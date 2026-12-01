"""Finite actual annotation material; never label automatic tracks as human truth."""
from .common import *
import cv2
def run():
    folder=OUT/'references/manual_annotation_tasks';folder.mkdir(parents=True,exist_ok=True);rows=[];tracks=[]
    mm=np.load(OUT/'cache/washtreet_test1_roi_frames.npy',mmap_mode='r');c=cfg()
    for j,roi in enumerate(c['washtreet']['rois']):
        l,t,w,h=c['washtreet']['rois'][roi]
        for start in [300,625,1000,1250]:
            images=[np.asarray(mm[start+k,j,48:560,48:816]) for k in range(6)]
            points=cv2.goodFeaturesToTrack(images[0],maxCorners=5,qualityLevel=.03,minDistance=50)
            for k,a in enumerate(images):
                p=folder/f'{roi}_{start+k:04}.png';cv2.imencode('.png',a)[1].tofile(p)
            if points is None:continue
            initial=points.copy();paths=[points[:,0].copy()];allgood=np.ones(len(points),bool)
            for a,b in zip(images[:-1],images[1:]):
                nxt,status,_=cv2.calcOpticalFlowPyrLK(a,b,points,None,winSize=(21,21),maxLevel=3);back,bs,_=cv2.calcOpticalFlowPyrLK(b,a,nxt,None,winSize=(21,21),maxLevel=3);good=status.ravel().astype(bool)&bs.ravel().astype(bool)&(np.linalg.norm(points-back,axis=-1).ravel()<1);allgood&=good;paths.append(nxt[:,0].copy());points=nxt
            paths=np.asarray(paths)
            for q in range(len(initial)):
                identity=f'{roi}_{start}_{q}';rows.append(dict(task_id=identity,roi=roi,start_frame=start,end_frame=start+5,start_time_s=start/25,end_time_s=(start+5)/25,source='automatic_feature_candidate_not_particle_identity',reviewer_1=None,reviewer_2=None,annotation_error_px=None,particle_identity_confirmed=False,annotation_status='AWAITING_HUMAN_REVIEW',automatic_fb_pass=bool(allgood[q]),source_scale_m_px=.001,scale_certification='V1 inherited; geometry not independently certified',speed_stratum='UNKNOWN_UNTIL_HUMAN_LABEL',piv_support_matching='Match validated human trajectory support to actual IA and interval; no nearest-error optimization'))
                for k,pos in enumerate(paths[:,q]):tracks.append(dict(task_id=identity,frame=start+k,t_s=(start+k)/25,pixel_x=float(pos[0]+l),pixel_y=float(pos[1]+t),annotation_origin='AUTOMATIC_ASSIST_ONLY',human_reviewed=False))
    table(folder/'annotation_tasks.csv',rows);table(folder/'automatic_assist_tracks.parquet',tracks)
    table(OUT/'references/real_tracer_validation.parquet',[],columns=['track_id','reviewer_1','reviewer_2','annotation_error_px','matched_piv_error_m_s','status'])
    (folder/'ANNOTATION_INSTRUCTIONS_zh.md').write_text('# 待人工标注\n\n每个任务提供原作者处理影像的6个真实连续帧。自动角点可能是反光、气泡或纹理，并未确定粒子身份。请两名标注者独立确认同一物质粒子、逐帧坐标、误差及遮挡，无法确认则拒标。禁止直接接受自动轨迹作人工真值。当前独立人工轨迹数为0，G5仍BLOCKED。每条时间支持0.2秒；不同轨迹可能共享帧，不能充当独立水力实验。\n',encoding='utf8')
    dump(OUT/'validation/manual_tracer_status.json',dict(status='BLOCKED_NO_HUMAN_ANNOTATOR',human_reviewed_trajectories=0,automatic_candidate_tasks=len(rows),target=60,task_csv='references/manual_annotation_tasks/annotation_tasks.csv',automatic_candidates_not_human_reference=True))
if __name__=='__main__':run()
