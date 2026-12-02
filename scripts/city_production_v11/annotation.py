"""Local-only genuine reviewer task preparation; candidates are NEVER human labels."""
from .common import *

def run():
    init();videos=pd.read_csv(OUT/'field/full_video_registry.csv');frames=pd.read_parquet(OUT/'field/full_frame_index.parquet');tasks=[]
    for row in videos.to_dict('records'):
        d=frames[frames.video_id==row['video_id']].sort_values('frame_id');ids=np.linspace(0,max(0,len(d)-4),4).astype(int)
        for i in ids:
            tasks.append(dict(task_id=f'{row["video_id"]}_review_{i:05}',video_id=row['video_id'],source_url_manifest='configs/city_v11_source_files.csv',source_sha256=row['source_sha256'],first_frame=int(i),last_frame=int(i+3),t_start_s=float(d.iloc[i].timestamp_relative_s),t_end_s=float(d.iloc[i+3].timestamp_relative_s),status='UNREVIEWED_CANDIDATE_NOT_HUMAN_REFERENCE',reviewer=None,first_x_px=None,first_y_px=None,last_x_px=None,last_y_px=None,material_identity=None,repeated_review=None,annotation_uncertainty_px=None,required_action='View original two frames and intervening motion; select SAME identifiable material manually; record actual reviewer and reject reflections/nonmaterial patterns. Use raw decoded top-origin coordinates; orientation conversion explicit.'))
    folder=OUT/'references/manual_annotation_tasks';folder.mkdir(exist_ok=True);table(folder/'city_tasks.csv',tasks);(folder/'README_zh.md').write_text('这些仅为真实城市视频审核任务，不是人工轨迹。请按任务帧号查看固定版本原始视频，记录同一物质在起止帧的像素坐标、实际审核者、是否独立复核及像素标注误差。不确定物质身份或跟踪失败时保留拒绝原因。历史Liège人工审核及已发表作者轨迹均不能作为这些新增任务已完成的证据。涉及人脸/车牌的原始图像仅本地查看，公开子集不包含这些原始帧。\n',encoding='utf8');return tasks
if __name__=='__main__':run()
