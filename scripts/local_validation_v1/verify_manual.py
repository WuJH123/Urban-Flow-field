"""Independent checks of real reviewer clicks and their matched velocity errors.

Does not import the annotation producer, NCC producer or their PASS values.
"""
from .common import *
import cv2


def verify():
    folder=OUT/'fixed';work=folder/'annotation_workbench'
    snapshot=json.loads((folder/'human_review_snapshot.json').read_text(encoding='utf8'))
    tasks={r['task_id']:r for r in json.loads((work/'tasks.json').read_text(encoding='utf8'))}
    latest={r['task_id']:r for r in snapshot['submissions']}
    camera=np.asarray(json.loads((work/'camera.json').read_text(encoding='utf8'))['camera'])
    plane=np.column_stack((camera[:,0],camera[:,1],camera[:,2]*.1+camera[:,3]))
    inverse=np.linalg.inv(plane)
    checks=[];expected={};track_rows=[]
    def check(name,value,detail):
        checks.append(dict(check=name,passed=bool(value),detail=clean(detail)))
    for task_id,r in latest.items():
        if r['status']!='HUMAN_REVIEWED' or r.get('material_type')!='MATERIAL_TRACER':continue
        task=tasks[task_id];clicks=[(i,p) for i,p in enumerate(r['coordinates']) if p is not None]
        if len(clicks)<2:continue
        xy=np.asarray([p for i,p in clicks],float)
        times=np.asarray([task['frames'][i]['time_s'] for i,p in clicks])
        check('positive_dt_'+task_id,np.all(np.diff(times)>0),np.diff(times))
        homogeneous=np.c_[xy,np.ones(len(xy))]@inverse.T
        wp=(homogeneous[:,:2]/homogeneous[:,2,None])[:,::-1]
        speed=np.linalg.norm(np.diff(wp,axis=0)/np.diff(times)[:,None],axis=1)
        track_rows.append(dict(task_id=task_id,clip=task['clip'],reviewer_id=r['reviewer_id'],duration_s=float(times[-1]-times[0]),mean_reference_speed_m_s=float(speed.mean())))
        for j in range(len(times)-1):expected[(task_id,round(times[j],6),round(times[j+1],6))]=dict(velocity=(wp[j+1]-wp[j])/(times[j+1]-times[j]),start_xy=wp[j],end_pixel=xy[j+1])
    original=pd.read_parquet(folder/'trajectory_piv_comparison.parquet')
    local=pd.read_parquet(folder/'trajectory_local_ncc_comparison.parquet')
    patches=np.load(folder/'trajectory_local_image_support.npz')
    check('unique_annotation_intervals',len(expected)==len(original),dict(click_intervals=len(expected),table_intervals=len(original)))
    reference_delta=[];stored_error_delta=[];local_estimate_delta=[];accept_equal=[];local_errors=[];grid_errors=[]
    for r in original.to_dict('records'):
        e=expected[(r['task_id'],round(r['t_start_s'],6),round(r['t_end_s'],6))]
        reference_delta.append(np.max(np.abs(e['velocity']-[r['reference_u_m_s'],r['reference_v_m_s']])))
        if r['matched']:
            error=np.linalg.norm(np.array([r['piv_u_m_s'],r['piv_v_m_s']])-e['velocity'])
            grid_errors.append(error);stored_error_delta.append(abs(error-r['epe_m_s']))
    for i,r in enumerate(local.to_dict('records')):
        # Independently reconstruct the source search geometry and peak fit.
        first=patches['first_patches'][i];second=patches['second_patches'][i]
        cc=cv2.matchTemplate(second[4:47,4:47],first[22:42,22:42],cv2.TM_CCOEFF_NORMED)
        y,x=np.unravel_index(np.argmax(cc),cc.shape);peak=float(cc[y,x]);disp=np.array([np.nan,np.nan])
        if 0<x<cc.shape[1]-1 and 0<y<cc.shape[0]-1:
            dx=[]
            for v in (cc[y,x-1:x+2],cc[y-1:y+2,x]):
                a,b,c=np.log(np.maximum(v,1e-6));den=2*a-4*b+2*c
                dx.append((a-c)/den if abs(den)>1e-8 else 0.)
            disp=np.array([x+dx[0]-18,y+dx[1]-18])
        velocity=np.array([-disp[1],disp[0]])*.001/(r['t_end_s']-r['t_start_s'])
        stored=np.array([r['local_ncc_u_m_s'],r['local_ncc_v_m_s']])
        if np.isfinite(velocity).all():local_estimate_delta.append(np.max(abs(velocity-stored)))
        else:check('missing_local_vector_'+str(i),np.isnan(stored).all(),stored)
        accepted=np.isfinite(velocity).all() and .6<=peak<=.98 and np.linalg.norm(velocity)<=.45 and (velocity>=-.1).all() and (velocity<=.45).all()
        accept_equal.append(accepted==r['quality_accepted'])
        e=expected[(r['task_id'],round(r['t_start_s'],6),round(r['t_end_s'],6))]
        if accepted:
            err=np.linalg.norm(velocity-e['velocity']);local_errors.append(err);stored_error_delta.append(abs(err-r['epe_m_s']))
    check('clicked_reference_velocity',max(reference_delta,default=0)<1e-9,max(reference_delta,default=0))
    check('independent_local_NCC',max(local_estimate_delta,default=0)<1e-6,max(local_estimate_delta,default=0))
    check('independent_local_quality_mask',all(accept_equal),sum(accept_equal))
    check('stored_EPE_recomputed',max(stored_error_delta,default=0)<1e-6,max(stored_error_delta,default=0))
    intervals=sorted(set((a,b) for task,a,b in expected));unique_duration=0.;end=-np.inf
    for a,b in intervals:
        unique_duration+=max(0,b-max(a,end));end=max(end,b)
    local_good=local[local.quality_accepted];grid_good=original[original.matched]
    common=grid_good.merge(local_good,on=['task_id','t_start_s','t_end_s'],suffixes=('_grid','_local'))
    summary=dict(submission_events=len(snapshot['submissions']),unique_reviewed_tasks=len(latest),accepted_unique_material_tracks=len(track_rows),reviewers=len({r['reviewer_id'] for r in track_rows}),clips=len({r['clip'] for r in track_rows}),unique_frame_intervals=len(intervals),unique_time_union_s=unique_duration,summed_track_duration_s=sum(r['duration_s'] for r in track_rows),independent_repeat_annotations=0,reference_intervals=len(expected),grid_matched_intervals=len(grid_errors),grid_EPE_m_s=float(np.mean(grid_errors)) if grid_errors else None,local_accepted_intervals=len(local_errors),local_EPE_m_s=float(np.mean(local_errors)) if local_errors else None,common_grid_local_intervals=len(common),common_grid_EPE_m_s=float(common.epe_m_s_grid.mean()) if len(common) else None,common_local_EPE_m_s=float(common.epe_m_s_local.mean()) if len(common) else None,grid_matched_tracks=int(grid_good.task_id.nunique()),local_accepted_tracks=int(local_good.task_id.nunique()),reference_speed_median_m_s=float(original.apply(lambda r:np.hypot(r.reference_u_m_s,r.reference_v_m_s),axis=1).median()),reference_speed_p10_m_s=float(np.quantile(np.hypot(original.reference_u_m_s,original.reference_v_m_s),.1)),reference_speed_p90_m_s=float(np.quantile(np.hypot(original.reference_u_m_s,original.reference_v_m_s),.9)),evidence='B_HUMAN_REVIEWED_VISUAL',status='PASS_LIMITED',limitations=['Single acquisition, two short clips, one reviewer; no independent repeat annotation','Intervals from the same track and clip are correlated; not 105 independent trials','Shared original calibration and nominal water elevation; not instrument truth','Automatic candidate selection and match rejection may cause selection bias','Manual reference availability is established; general short-time velocity accuracy is not thereby certified'])
    table(OUT/'validation/manual_reference_independent_checks.csv',checks)
    table(OUT/'fixed/independently_verified_track_statistics.csv',track_rows)
    dump(OUT/'validation/manual_reference_independent_verification.json',dict(all_computational_checks_passed=all(c['passed'] for c in checks),checks=len(checks),summary=summary,input_hashes={str(p.relative_to(OUT)):sha(p) for p in [folder/'human_review_snapshot.json',folder/'trajectory_piv_comparison.parquet',folder/'trajectory_local_ncc_comparison.parquet',folder/'trajectory_local_image_support.npz',work/'camera.json',work/'tasks.json']}))
    if not all(c['passed'] for c in checks):raise AssertionError('Independent manual validation mismatch')
    return summary


def report_and_figure(summary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
    f=OUT/'fixed';g=pd.read_parquet(f/'trajectory_piv_comparison.parquet');l=pd.read_parquet(f/'trajectory_local_ncc_comparison.parquet');tasks=json.loads((f/'annotation_workbench/tasks.json').read_text(encoding='utf8'));s=json.loads((f/'human_review_snapshot.json').read_text(encoding='utf8'));latest={r['task_id']:r for r in s['submissions']}
    dump(OUT/'figures/manual_reference_figure_contract.json',dict(conclusion='Human visual references are now available but sparse source-grid overlap and measured errors restrict velocity claims',panels=['actual reviewer clicks on raw frames','physical EPE on accepted supports','selection and coverage','independent timing/annotation limits'],backend='Python matplotlib',exports=['SVG','PDF','PNG'],statistics='No confidence interval: only one acquisition and two clips; overlapping intervals are not independent',integrity='Raw laboratory frames; reviewer identities pseudonymized; no endpoint used in local NCC'))
    fig,axes=plt.subplots(2,2,figsize=(7.1,5.7),layout='constrained')
    for clip,ax in zip(sorted({t['clip'] for t in tasks if t['task_id'] in latest})[:2],axes[0]):
        task=next(t for t in tasks if t['clip']==clip);im=cv2.imdecode(np.fromfile(f/'annotation_workbench'/task['frames'][0]['file'],np.uint8),cv2.IMREAD_COLOR);ax.imshow(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
        for t in [t for t in tasks if t['clip']==clip and t['task_id'] in latest]:
            points=np.array([p for p in latest[t['task_id']]['coordinates'] if p is not None]);ax.plot(points[:,0],points[:,1],'-',lw=.9);ax.scatter(points[0,0],points[0,1],s=6)
        points=np.array([p for t in tasks if t['clip']==clip and t['task_id'] in latest for p in latest[t['task_id']]['coordinates'] if p is not None]);ax.set_xlim(max(0,points[:,0].min()-60),min(im.shape[1],points[:,0].max()+60));ax.set_ylim(min(im.shape[0],points[:,1].max()+60),max(0,points[:,1].min()-60));ax.set_title(f'Liège: {task["frames"][0]["time_s"]:.2f}–{task["frames"][-1]["time_s"]:.2f} s');ax.set_xlabel('Raw image x (px)');ax.set_ylabel('Raw image y (px)')
    ax=axes[1,0]
    for values,label,color in [(g.loc[g.matched,'epe_m_s'],'Frozen grid','#4878a8'),(l.loc[l.quality_accepted,'epe_m_s'],'Track-centred NCC','#c88747')]:
        a=np.sort(values.to_numpy());ax.step(a,np.arange(1,len(a)+1)/len(a),where='post',label=f'{label} (n={len(a)})',color=color)
    ax.set_xlabel('Physical endpoint error (m/s)');ax.set_ylabel('Empirical cumulative fraction');ax.legend(fontsize=7);ax.set_title('Different accepted supports\nShared geometry')
    ax=axes[1,1];counts=[len(g),int(g.spatial_support_present.sum()),int(g.matched.sum()),int(l.quality_accepted.sum())];ax.barh(['Human intervals','Grid spatial support','Grid accepted','Local NCC accepted'],counts,color=['#b8bcc2','#91abc0','#4878a8','#c88747']);ax.invert_yaxis();ax.set_xlim(0,125);ax.set_xlabel('Correlated trajectory intervals')
    for i,n in enumerate(counts):ax.text(n+1,i,str(n),va='center')
    for ax,letter in zip(axes.flat,'abcd'):ax.text(-.12,1.04,letter,transform=ax.transAxes,fontweight='bold',fontsize=11)
    fig.suptitle('Human-reviewed material trajectories: limited visual reference (B)',fontsize=10)
    for ext in ['png','svg','pdf']:fig.savefig(OUT/'figures'/('human_trajectory_validation.'+ext),dpi=240)
    plt.close(fig)
    table(OUT/'figures/human_trajectory_validation_source_data.csv',pd.concat([g[['task_id','t_start_s','t_end_s','matched','epe_m_s']].assign(comparison='frozen_grid'),l[['task_id','t_start_s','t_end_s','quality_accepted','epe_m_s']].rename(columns={'quality_accepted':'matched'}).assign(comparison='track_centred_NCC')],ignore_index=True))
    text=f'''# 真实轨迹人工审核接入与有限复验

当前人工参考状态：**PASS_LIMITED**。该状态表示人工视觉参考已经存在，不表示所有短时流速精度通过。

实际文件去重后为 {summary['accepted_unique_material_tracks']} 条物质示踪轨迹，{summary['submission_events']} 次保存事件；3次重复保存不作为独立重复标注。来自1位审核者、1次Liège实验采集、2个短片段。原历史协议及v0.3验收记录未修改。

105个轨迹区间只有 {summary['unique_frame_intervals']} 个不同物理帧间时段，时间并集为 {summary['unique_time_union_s']:.2f} s；各轨迹时长相加为 {summary['summed_track_duration_s']:.2f} 轨迹秒。不能将105个区间当作105次独立采集。

| 比较支持 | 有效区间 | 平均EPE (m/s) |
|---|---:|---:|
| 冻结PIV网格、同时间及轨迹空间支持 | {summary['grid_matched_intervals']}/105 | {summary['grid_EPE_m_s']:.6f} |
| 轨迹起点局部NCC、相同冻结源参数 | {summary['local_accepted_intervals']}/105 | {summary['local_EPE_m_s']:.6f} |
| 两种方法共同有效支持：冻结网格 | {summary['common_grid_local_intervals']} | {summary['common_grid_EPE_m_s']:.6f} |
| 两种方法共同有效支持：局部NCC | {summary['common_grid_local_intervals']} | {summary['common_local_EPE_m_s']:.6f} |

人工轨迹参考速度中位数 {summary['reference_speed_median_m_s']:.6f} m/s，P10–P90 为 {summary['reference_speed_p10_m_s']:.6f}–{summary['reference_speed_p90_m_s']:.6f} m/s。以上误差具有实质量级，不能仅以人工参考数量达标判定速度可信。局部NCC使用人工起点定位测量窗口，人工终点未进入相关匹配；它是人工定位条件下的算法诊断，不能当作全域自主检测性能。

两种物理速度共享原摄影测量参数与0.1 m水面假设，属于B级视觉对照，不能认证独立仪器V3，也不验证真实移动城市相机。没有独立重复标注，标注不确定性保持UNKNOWN；不报告伪造的95%测量置信区间。候选由自动特征筛选，光学条件、流速及空间覆盖存在选择偏差。

独立程序从匿名化点击坐标、相机矩阵、实际时间和保存的图像块复算参考速度、局部NCC及筛选掩膜；全部计算一致性检查通过。该计算通过仅证明结果可复算，不替代物理质量认证。

## 可复算证据

- `fixed/human_review_snapshot.json`：匿名审核事件快照。
- `fixed/reviewed_tracks.parquet`：去重轨迹及时间支持。
- `fixed/trajectory_piv_comparison.parquet`：冻结网格匹配及失败。
- `fixed/trajectory_local_ncc_comparison.parquet`：轨迹起点局部匹配。
- `fixed/trajectory_local_image_support.npz`：真实图像块。
- `validation/manual_reference_independent_verification.json`：独立检查、数值及输入SHA-256。
- `figures/human_trajectory_validation.*`：实际轨迹及误差图。

复现：`python -m scripts.local_validation_v1.verify_manual`。

## 闸门影响

人工参考存在性从BLOCKED修订为PASS_LIMITED；无人复核的其他场景仍保持原状态。真实短时速度准确性、独立标注误差、独立物理仪器、真实移动城市相机及全链条生产决策均不自动升级。旧协议保持冻结，本记录为新增证据，不作为事后放宽误差门槛的依据。
'''
    (OUT/'reports/human_trajectory_review_update_zh.md').write_text(text,encoding='utf8')
    dump(OUT/'validation/manual_gate_evidence_update.json',dict(historical_records_modified=False,reference_availability='PASS_LIMITED',independent_repeat_annotation='BLOCKED',independent_instrument='NOT_ESTABLISHED',real_mobile_city_camera='NOT_ESTABLISHED',automatic_global_upgrade=False,summary=summary))


if __name__=='__main__':
    result=verify();report_and_figure(result);print(json.dumps(clean(result),ensure_ascii=True))
