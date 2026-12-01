"""Actual revised decision, scope, increments and ready-to-run production plan."""
from .revised_common import *
def generate(result):
    init_revised();report=REV/'reports';dump(report/'preproduction_acceptance_revised.json',result);cert=pd.read_csv(report/'product_level_certification.csv');time=pd.read_csv(REV/'validation/temporal_support_sensitivity.csv');summary=time.groupby(['sequence','window_s','support_threshold']).agg(accepted=('accepted_nodes','sum'),nodes=('analysis_nodes','sum')).reset_index();summary['coverage']=summary.accepted/summary.nodes;table(report/'temporal_support_sensitivity.csv',summary)
    # Preserve original gate report verbatim; the revised decision does not rewrite it.
    old=OUT/'reports/scientific_gate_report_v03.json'
    if old.exists():
        import shutil
        shutil.copy2(old,REV/'metadata/original_scientific_gate_report_v03.json')
    lines=[]
    for r in summary[(summary.window_s.isin([1,60]))&(summary.support_threshold.isin([0,.8]))].itertuples():lines.append(dict(sequence=r.sequence,window_s=r.window_s,filter='observed_support_all' if r.support_threshold==0 else 'historical80',coverage=r.coverage,accepted_vectors=r.accepted))
    comparison=pd.DataFrame(lines);table(report/'time_retention_comparison.csv',comparison)
    physical=pd.read_csv(REV/'validation/physical_velocity_error_distributions.csv');mean=physical[physical.reference_type=='B_AUTHOR_VISUAL_MEAN'];geometry=pd.read_csv(report/'geometry_uncertainty_budget.csv');sparse=pd.read_csv(REV/'reconstruction/sparse_final_metrics.csv');increment=json.loads((REV/'validation/sparse_incremental_recalculation.json').read_text())
    novelty=[dict(contribution='C1',status='SUPPORTED_LIMITED',claim='actual time-resolved conditional city visual velocities and observed-support statistics, notinstantaneoustruth',evidence='revised/velocity_fields;validation/time_retention_comparison.csv'),dict(contribution='C2',status='SUPPORTED_LIMITED',claim='same dictionary/scopedmeaning onWASHTREET andLiège; source-scale inheritance separatefromnewgeometry',evidence='metadata/data_dictionary.yaml;revised/reports/product_level_certification.csv'),dict(contribution='C3',status='SUPPORTED_LIMITED',claim='actualerror distributions,conditionalgeometrypropagation,gaps/Neff/proxyquality; nofalseCI',evidence='revised/reports/*uncertainty_budget.csv;quality/native_vector_qc.zarr'),dict(contribution='C4',status='SUPPORTED_LIMITED',claim='frozen observedvalues,target,masks,actualpredictions; actual changed-input recalculation',evidence='revised/reconstruction;revised/validation/sparse_incremental_recalculation.json')];table(report/'scientific_novelty_evidence_revised.csv',novelty)
    data_dictionary=yaml.safe_load((OUT/'metadata/data_dictionary.yaml').read_text(encoding='utf8'));data_dictionary.update(protocol='v0.3-revised-1',classification={'V0':'time-supported pixel motion','V1':'source-scale conditional visual velocity','V2':'sufficiently validated metric visual velocity, not assignedhere','V3':'scoped independentinstrument validation,notassignedhere','R':'reconstructioninference','Q':'quality/failure/unidentifiable'},primary_temporal_mean='onlyacceptedobservedintervals; notall-windowmean ifmissing',mean_random_se_m_s='approximate randomsamplingSE conditional onstationarity/observability,not totalmeasurementuncertainty',velocity_uncertainty_m_s='NaN unknowntotalerror; never fillbybootstrapdispersionorSE',effective_sample_size='componentwisepairwise-completeACF initialpositive sequence,clipped[1,N]',sampling_gap_max_s='largest contiguous unsupported interval',missingness_bias_risk='0noQCmissing,1biasnotidentifiablefromobserveddata,2noobservations',legacy_metric_velocity_eligible='original strict geometry+water+material certification mask; not revised permission for conditionalV1 reuse',Tiber='onlyframe-indexeddisplacement/Q inqualifiedscope; nominal6.95Hz not actualtime')
    (REV/'metadata/data_dictionary.yaml').write_text(yaml.safe_dump(data_dictionary,allow_unicode=True,sort_keys=False),encoding='utf8')
    plan=yaml.safe_load((OUT/'reports/formal_production_plan.yaml').read_text(encoding='utf8'));plan['status']='AUTHORIZED_LIMITED' if result['production_authorized'] else 'NOT_AUTHORIZED';plan['reason']=result['reason'];plan['authorized_scope']=result['authorized_scope'];plan['quality_gates']='revised mandatoryphysical/provenance/no-leakage rules plus product-level restrictions; no universal2px/70%/80%';plan['not_started_full_production']=True;plan['revised_primary_time_statistic']='observed accepted interval weighted means with duration/gaps/neff, historical80 retained separately';plan['batches']=[dict(product_id=r.product_id,classification=r.certification_level,path=r.scope_path,authorized=bool(r.production_authorized),allowed_use=r.allowed_use,excluded=r.forbidden) for r in pd.read_csv(report/'production_whitelist.csv').itertuples()]
    for batch in plan.get('source_file_batches',[]):
        batch['authorized']=bool(result['production_authorized']);batch['scope_limitation']='Product-level whitelist governs: W-A Test1 conditionalSI, Test4pixel/Q; LiegeV1; Bradano/NoceV1,TiberQ;Bodartconditionalreference/pixel. No rawWB orV2/V3.'
    plan['storage_estimate']['revised_product_bytes']=sum(p.stat().st_size for p in (REV/'velocity_fields').rglob('*') if p.is_file());plan['storage_estimate']['revised_working_release_reserve_bytes']=2*plan['storage_estimate']['revised_product_bytes']
    (report/'formal_production_plan_revised.yaml').write_text(yaml.safe_dump(plan,allow_unicode=True,sort_keys=False),encoding='utf8')
    readiness='''# 修订协议下的Scientific Data准备度

正式生产判断见preproduction_acceptance_revised.json。取消统一内部阈值不等于误差消失，也不等于全部产品已验证。研究仍具有条件性视觉速度、跨源物理语义、真实拒测/质量及可复算补全基准的实际新增价值。可以在白名单内生产V0/V1/R/Q；没有授予V2/V3密集瞬时真值资格。WASHTREET有示踪作者校正影像和Liège单视点允许带假设的V1复用；无示踪反光区域以像素图样/Q为主。Tiber仅作帧索引挑战，不能从平均6.95Hz认证瞬时物理速度。

数据需求和新增价值有实际产品支撑，标准化、来源、独立复算已实现。技术质量以连续误差分布、参考支持和敏感性表达；总测量不确定度仍有未知分量，随机标准误差和蒙特卡洛敏感性不冒充95%CI。空间不完整和低时间支持不自动删除，但也不能作为全域/全窗口平均的无偏估计。原始W-B控制点身份及水面几何仍限制新原始视频SI生产。跨设施定量等级仅到源假设下V1，不扩大为全部设施瞬时认证。

可以继续限定生产，不等于已完成投稿：仍需将新增数据正式存入可长期访问仓库、完成完整数据存档和Data Descriptor，并让论文主张与V1/R/Q范围一致。独立仪器和人工轨迹不是所有产品的通用前置数量条件；若将来主张V2/V3或密集瞬时精度，则必须补与该主张相称的真实证据。不给出人为9分成熟度。
'''
    (report/'scientific_data_readiness_revised_zh.md').write_text(readiness,encoding='utf8')
    text=f'''# HydroFlow-Bench v0.3 科学标准修订与实际有限复验

**{result['decision']}**；在白名单范围允许后续限定生产：{result['production_authorized']}。本轮没有启动正式全量生产。V0/V1/R/Q资格按用途判定；V2/V3没有被授予。

原PSAT协议和原验收结果完整保留在metadata及reports原目录，原候选ZIP不覆盖。修订协议为configs/acceptance_protocol_v03_revised.yaml；来源是用户明确修订，不是根据某个误差选择新数值。旧数值继续作为对标和敏感性，不直接否决所有产品。Tiber尺度/时间和参考支持、控制点身份、水面几何、数据泄漏及变量单位仍属严格约束。

## 真正的代码/科学问题与人为门槛

真实代码问题包括geometry_valid混淆、FB网格越界与匹配失败混用、Fudaa搜索方向映射以及80%边界浮点误拒，均保留修复证据。W-B点身份及水面高程、Tiber采集间隔和雷达支持、未知材料运动/真实误差预算是实际物理或参考限制。2px、70%、80%、60条等数字是内部管理或方法对标，不是统一期刊录用标准。没有因取消这些数字把未知物理量变成真值。

## 实际几何传播

{geometry.to_markdown(index=False)}

W-B固定位置平移在速度差分中影响为0；9.308px重投影残差没有直接除以dt。MC输入0.5/1/2px是明确假设的敏感性场景，200次重采样/场景，控制点身份和镜头/水面误差仍未知，不能把结果解释为真实误差上限。Liège水面Z±.01m场景的速度差异约.000871m/s，只是给定相机模型和源Z.1m下的敏感性，不是高程实测不确定度。独立距离缺失与候选留出点距离误差分开记录。

## 实际时间支持修订

原生向量和局部图像QC没有修改。新主产品保留所有有观测的局部统计，记录真实有效时长、最大连续缺失、近似N_eff、ACF与条件随机SE。数据缺失为NaN而非0；总速度测量不确定度为未知。以下覆盖变化只表示统计可用性，不意味着测速更准确或缺失偏差消失。

{comparison.to_markdown(index=False)}

同时输出.5/.7/.8/.9支持敏感性，没有根据参考误差挑选阈值。大N和小SE不能消除非随机缺失、几何偏差或反光运动混入。真实短窗的材料运动精度仍未得到独立瞬时验证，但并不阻止源支持下的条件V1产品。

## 物理误差和参考支持

{mean.to_markdown(index=False)}

Bodart报告物理EPE、分量MAE/RMSE、幅值偏差、方向和完整分位数，并在共同有效区比较；不再以1px或70%作为全局拒绝。Liège源方向纠正后原2300网格均值EPE.002946m/s/覆盖63.04%，3D留出3.376px和未建模误差仍明示。Bradano/Noce优先保留按全部源测点与冻结支持的有限对照，未重新拟合尺度或时间。Tiber的1.2135vs2.33仅为旧来源平均时率下的诊断，不认证物理瞬时速度。

## 产品资格、稀疏复验与生产

{cert[['product_id','source','certification_level','production_eligible','metric_velocity_authorized','allowed_use','excluded_use']].to_markdown(index=False)}

稀疏结果{len(sparse)}项；{increment['reused_synthetic_trials']}项合成输入未变直接复用，{increment['new_real_trials']}项真实统计输入改变后重算，未重跑历史3360项。真实补全目标只是视觉观测支持下的均值，不是仪器真值。真实任务开发/测试增加边界窗口间隔；历史均值仍仅开发数据，离线双向方法不称在线预测。

C1–C4在限定主张内有实物文件支撑；不主张首次短窗测速、首次汇编或密集水动力真值。正式限定生产方案见formal_production_plan_revised.yaml，严格遵守每个新实验的来源/时间/尺度/参考及质量审核。原始WB、Tiber物理速度和全部V2/V3主张留在黑名单。

独立复算检查{result['checks']}，工程状态{result['engineering_status']}。包外最终ZIP回执提供实际SHA和大小。数据仓库DOI未生成；本地包和GitHub代码不替代长期公开数据存档。剩余证据只针对需要更高等级主张的产品，不再要求所有公开源先同时通过统一数值门槛。
'''
    (report/'pilot_v03_revised_execution_report_zh.md').write_text(text,encoding='utf8')
if __name__=='__main__':
    from .verify_revised import verify
    generate(verify(OUT))
