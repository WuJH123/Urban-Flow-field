"""Independent acceptance, scoped release and measured remote-production plan."""
from .common import *
from . import verify_science
import shutil,zipfile,tempfile,os,platform,importlib.metadata as im

def footprint():
    rows=[]
    for folder in sorted(p for p in OUT.iterdir() if p.is_dir()):
        files=[p for p in folder.rglob('*') if p.is_file()];rows.append(dict(category=folder.name,files=len(files),bytes=sum(p.stat().st_size for p in files)))
    return rows

def leakage_audit():
    # Functional causality intervention on ACTUAL benchmark observations, without
    # using targets. Targets are independent evaluation artifacts.
    from .reconstruction import predict
    p=OUT/'reconstruction/B_IMAGE_ESTIMATED_R03_ASYNC_PATHS_inputs.npz';z=np.load(p);v=z['observed_values'];mut=v.copy();mut[10:]=np.where(np.isfinite(mut[10:]),mut[10:]+1000,mut[10:]);checks=[]
    for method in ['nearest','idw','rbf','spacetime_idw','temporal_linear','background_update']:
        a=predict(z['xy'],z['available_at'],v,z['observed_mask'],z['background_prediction'],method,'CAUSAL',z['known_water_domain_mask']);b=predict(z['xy'],z['available_at'],mut,z['observed_mask'],z['background_prediction'],method,'CAUSAL',z['known_water_domain_mask']);checks.append(dict(method=method,earlier_predictions_unchanged=bool(np.allclose(a[:10],b[:10],equal_nan=True)),future_perturbation_m_s=1000.,first_modified_index=10))
    dump(OUT/'validation/leakage_audit.json',dict(actual_input=p.relative_to(OUT),source_sha256=sha(p),causal_future_intervention=checks,target_values_passed_to_predictor=False,hidden_target_fields_in_inputs=False,split='historical exposed development and 2 new camera trajectories; same kinematics not independent hydraulics',wet_mask='provided benchmark input, velocity inference conditional on known numerical wet domain',all_interventions_passed=all(r['earlier_predictions_unchanged'] for r in checks)))
    return checks

def reports(result,isolated=None):
    facts=result['facts'];field=facts['field'];human=facts['human'];motion=facts['motion'];gains=facts['reconstruction']['common_support_gains'];checks=result['computational_integrity'];image=[r for r in gains if r['input_type']=='B_IMAGE_ESTIMATED' and r['mode']=='CAUSAL'];ideal=[r for r in gains if r['input_type']=='A_IDEAL_GEOMETRIC' and r['mode']=='CAUSAL'];decision='GO_LIMITED' if checks else 'GO_CONDITIONAL'
    gate_report=dict(gates=result['gates'],computational_integrity=checks,checks=result['computational_checks'],failed_checks=result['failed_computational_checks'],scope='Each PASS applies only to its stated evidence; no global physical accuracy certification')
    dump(OUT/'reports/scientific_gate_report.json',gate_report)
    final=dict(decision=decision,engineering_status='COMPUTATIONAL_INTEGRITY_VERIFIED' if checks else 'CHECK_FAILURE',scientific_status='SCOPED_GENERATIVE_BENCHMARK_AND_CONDITIONAL_OBSERVATIONS',publication_readiness='NOT_SUBMISSION_READY: limited real field precision and real moving-camera evidence; no persistent new-data DOI',production_authorized=bool(checks),authorized_scope=['controlled 3D synthetic motion/reference under documented geometry','numerical prototype scenarios with independent mesh/solver checks','explicitly generative surface-depth assumption paired videos','path benchmark R and failure/quality Q records'],excluded_scope=['certified real flood dense physical velocities','real urban moving/dashcam accuracy claim','dense independent instrument city truth','field simultaneous mosaics','claim that current image observations improve independent model background'],mandatory_remaining_evidence=['For high-quality field metric claims, independently support survey/water-plane/time-chain and motion-reference validity','For real mobile-city performance claims, acquire qualified public moving-camera reference or limit paper to generative camera benchmark','Show independent hydraulic scenario coverage before generalization claims','Persistent open dataset archive, source attribution and license review before manuscript submission'],local_full_production_started=False,remote_full_production_started=False,artificial_global_numeric_vetoes=False,isolated_package_verification=isolated)
    dump(OUT/'reports/local_preproduction_decision.json',final)
    inherited=facts.get('field_author_inherited',[])
    if inherited:
        final['authorized_scope'].append('V1 author-calibrated field inheritance only for source_inheritance_metrics.csv projects; each new source must pass its raw/unit/time correspondence audit')
        dump(OUT/'reports/local_preproduction_decision.json',final)
    # Do not silently retain the early engineering label "six qualified fields".
    p=OUT/'reports/field_qualification_report.json';old=json.loads(p.read_text(encoding='utf8'));backup=OUT/'reports/field_qualification_producer_diagnostic.json'
    if not backup.exists():shutil.copy2(p,backup)
    old.update(qualified_metric_products=0,conditional_source_scaled_candidates=len(field),conditional_author_inherited_products=len(inherited),author_inherited_evidence='source_inheritance_report.json; field/*/inherited_source_vector_audit.npz',final_scope='New DLT/NCC candidates remain Q/conditional. Separately audited original-author inheritance permits scoped V1 observations, without independent physical precision certification',physical_precision_certification='NOT_ESTABLISHED; substantial source mismatch and missing independent geometric/reference evidence, not a global numerical cutoff')
    dump(p,old)
    klt=[r for r in motion if r['baseline']=='KLT'];orb=[r for r in motion if r['baseline']=='ORB'];dump(OUT/'reports/moving_camera_validation_report.json',dict(status='PASS_LIMITED',actual_3D_cases=len({r['case'] for r in motion}),ORB=orb,KLT=klt,automatic_inputs='only video, known initial static metric map and fixed calibration; no future true pose or particle target',actual_new_trajectory_holdouts=['M07_TRANSLATION_HOLDOUT','M08_TURN_HOLDOUT'],same_kinematic_field_not_independent_hydraulics=True,real_moving_city_camera=False,real_dashcam=False,scale_free_metric_velocity='NOT_IDENTIFIABLE',counterfactual_scope='fixed-view material and static-particle camera effects; no additive identity under perspective or guaranteed counterfactual visibility'))
    dump(OUT/'reports/static_water_false_velocity_report.json',dict(status='PASS_LIMITED',results=[r for r in motion if r['case'] in ['M01','M02']],finding='Automatic camera compensation introduces substantial false speed in M02; failure preserved',not_real_mobile_city_validation=True))
    storage=footprint();table(OUT/'reports/storage_by_category.csv',storage);units=[]
    for folder in sorted((OUT/'motion').glob('M*')):
        if folder.is_dir():units.append(dict(case=folder.name,video_bytes=(folder/'video.mp4').stat().st_size,reference_bytes=(folder/'reference.npz').stat().st_size,total_bytes=sum(f.stat().st_size for f in folder.rglob('*') if f.is_file())))
    hydro=pd.read_csv(OUT/'transient/hydro_scenario_registry.csv');code_hash=__import__('hashlib').sha256(''.join(sha(p) for p in sorted((ROOT/'scripts/local_validation_v1').glob('*.py'))).encode()).hexdigest()
    dump(OUT/'reports/storage_forecast.json',dict(actual_categories=storage,actual_motion_case_units=units,measured_case_mean_bytes=float(np.mean([r['total_bytes'] for r in units])),prospective_10_additional_render_variants_bytes=int(np.mean([r['total_bytes'] for r in units])*10),estimate_scope='same render dimensions/duration only, not ten independent hydraulic experiments',actual_hydro_reference_bytes=[dict(scenario=r['scenario'],bytes=(OUT/r['reference_file']).stat().st_size,cells=r['cells'],frames=r['frames']) for r in hydro.to_dict('records')],whole_session_peak='NOT_MEASURED; do not infer from final occupancy',instrumented_run='logs/latest_cli_run.json sampled peak only during CLI invocation',gpu='RTX4060 laptop observed; no GPU baseline or deep network training run',budget_gb=config()['storage_budget_gb']))
    plan=dict(status='AUTHORIZED_LIMITED' if checks else 'NOT_AUTHORIZED',actually_started=False,code_sha256=code_hash,checkout='https://github.com/WuJH123/Urban-Flow-field',source_order=['3D kinematic benchmark','independent numerical scenario batches','RK2 coupled render and observation benchmark','qualified real-source diagnostics'],raw_download_core_bytes=facts['raw_sources']['raw_bytes'],source_manifest='metadata/source_file_inventory.parquet',source_versions='metadata/source_registry.csv',parameters='configs/local_validation_v1.yaml plus preserved config/*amendment*',batches=dict(unit='independent hydraulic scenario before camera/appearance variants',render_paths_per_scenario=['FIXED','FORWARD','TURN'],initial_batch_scenarios=3,workers=3,omp_threads_per_solver=1),environment=dict(main='Python with requirements-local-validation.txt',hydro='separate Python3.11+ environment; anuga==4.2.0; HYDROFLOW_ANUGA_PYTHON points to interpreter'),cache='frozen config, code SHA256, stage signatures and reference SHA256; verify inputs before reuse; failed partial stage never marked complete',quality_gates='physical time/scale/reference semantics, solver quality, explicit uncertainty, no target leakage; per-product certification',storage_forecast='storage_forecast.json actual per-case units; recompute before adding longer/larger scenes',failure_isolation='write task failure log and keep Q diagnostics; continue independent stages',remote_commands=['python run_local_validation_v1.py --stage P04 --resume','python run_local_validation_v1.py --stage P05 --resume','python run_local_validation_v1.py --stage P06 --resume','python run_local_validation_v1.py --stage P07 --resume','python run_local_validation_v1.py --verify-only'],forbidden_scope=final['excluded_scope'],new_scenarios='Must specify independently meaningful hydraulic boundary/geometry/friction change. Added cameras alone do not increase independent physics count.',archive='versioned DOI repository for derived data; raw data by fixed DOI+file checksum; no DOI minted in this run')
    (OUT/'reports/remote_production_plan.yaml').write_text(yaml.safe_dump(clean(plan),allow_unicode=True,sort_keys=False),encoding='utf8')
    states=['PASS','PASS','PASS_LIMITED','PASS_LIMITED','PASS_LIMITED','PASS_LIMITED','PASS_LIMITED','PASS_LIMITED','BLOCKED','PASS','PASS_LIMITED','PASS_LIMITED','PASS' if (OUT/'figures/figure_08.png').exists() else 'BLOCKED','PASS_LIMITED' if checks else 'FAIL'];names=['Freeze and audit','Acquire core files','Real urban field qualification','Actual manual short references','3D camera benchmark','Transient numerical solver','Visual-hydro pairing','Async reconstruction','MARV external image/instrument comparison','Unified interface','Quality and leakage','Real data increment','Actual validation figures','Independent acceptance and scoped release']
    table(OUT/'reports/task_checklist.csv',[dict(task=f'P{i:02}',description=n,status=s,reason='MARV image pixels and pairwise dt missing; ADCP quantity/date mismatch' if i==8 else 'See scientific_gate_report and actual report; limited status does not imply physical failure absent evidence') for i,(n,s) in enumerate(zip(names,states))])
    evidence=pd.read_csv(OUT/'reports/scientific_novelty_evidence.csv');fn=lambda case,mode:next(r['epe_m_s'] for r in klt if r['case']==case and r['mode']==mode)
    rows='\n'.join(f"|{r['project']}|{r['pairs']}|{r['actual_support_s']:.3f}|{r['coverage']:.2%}|{r['heldout_rmse_px']:.3f}|{r['mean_epe_m_s']:.4f}|" for r in field)
    gate_rows='\n'.join(f"|{g['gate']}|{g['status']}|{g['reason']}|{g['evidence']}|" for g in result['gates'])
    gain_rows='\n'.join(f"|{r['mechanism']}|{r['common_n']}|{r['background_epe_m_s']:.4f}|{r['spatial_idw_epe_m_s']:.4f}|{r['visual_model_update_epe_m_s']:.4f}|" for r in image)
    text=f'''# HydroFlow-Bench v1.0 本地科学验证执行报告

## 1. 总科研决策

**{decision}**。实际跑通了真实城市现场资料资格核验、人工短时参考、三维移动相机生成参考、非稳态水动力—视觉配对和路径约束异步重建。链条各模块的证据性质不同，尚未构成真实移动城市相机的独立物理精度闭环。

允许范围限于已声明的合成/数值参考、R重建评价与Q失败质量产品；真实现场物理速度保留为条件估计和诊断，不能宣传为高可信真值。没有启动本地或远端全量生产，也没有虚构公开数据DOI。

## 2. 实际数据获取

核心固定版本下载36个文件，{facts['raw_sources']['raw_bytes']:,}字节：Rive-de-Gier 15个，BFHGO3 21个；原始字节、仓库校验和及本地SHA256可追溯。实际获取6个原始现场视频及6个对应项目。MARV另获取元数据与ADCP小文件，影像像素未获取，不能写成已完成MARV测速。Dataverse原表格与入库.tab体积不同，按format=original及原始校验核验。归档大文件的实际HTTP206续传及最终MD5留有日志。

证据：`metadata/source_file_inventory.parquet`、`metadata/MARV_file_inventory.csv`、`logs/republique_range_recovery.json`。

## 3. 真实城市洪涝观测

事件为2024-10-17 Rive-de-Gier，两条街道。文件名时钟可以支持相对回访描述，时区及精确绝对UTC未知；源项目图像与原视频精确裁剪时刻未完成锚定。以项目实际图像数量和源帧间隔报告支持，绝不以原视频总长度替代测速支持。

|项目|帧对|实际支持(s)|接受覆盖率|留出标定RMSE(px)|与源视觉统计EPE(m/s)|
|---|---:|---:|---:|---:|---:|
{rows}

这些误差不是独立物理仪器误差。源统计采用相同源选择帧对，但新方法没有完全复现源搜索方向及所有过滤器；部分控制点几何约束有限。没有用源速度反调尺度或选择最有利控制点。所有六个候选均不认证为高准确现场物理产品；保留V1条件数值和Q诊断，避免将高覆盖误当高精度。

`field/field_revisit_analysis.csv`保留同街回访及源坐标邻近关系，不拼接成同步瞬时二维场。源仓库已包含逐帧对速度，新增逐时输出本身不能被当作首次数据创新。

## 4. 真实短时视觉参考

实际24次保存、去重21条人工审核物质轨迹，1位审核者、1次采集、2片段。105个区间仅10个不同物理帧间区间，时间并集0.40s，非105独立采集。参考速度中位数{human['reference_speed_median_m_s']:.4f}m/s。

既有网格匹配10/105，EPE={human['grid_EPE_m_s']:.5f}m/s；人工起点局部NCC接受45/105，EPE={human['local_EPE_m_s']:.5f}m/s。共同10区间内两者EPE分别{human['common_grid_EPE_m_s']:.5f}和{human['common_local_EPE_m_s']:.5f}m/s。人工终点不参与NCC匹配，局部窗口定位是人为给定条件。共享原相机/0.1m水面模型，标注重复误差UNKNOWN，属于B视觉参考，非V3仪器真值。

## 5. 三维移动相机验证

实际8个三维生成场景，真实透视、遮挡和物质轨迹。原ORB/PnP失败结果完整保留；KLT/PnP因果滤波使用已知初始度量静态地图，而非未知尺度自由单目系统。M07/M08为新增冻结相机路径留出，仍共享同一运动场，不是独立水动力实验。

|KLT场景|不补偿EPE(m/s)|已知位姿EPE(m/s)|自动补偿EPE(m/s)|
|---|---:|---:|---:|
|M02 静水移动|{fn('M02','UNCOMPENSATED'):.5f}|{fn('M02','ORACLE_POSE'):.5f}|{fn('M02','AUTO_MAP_POSE'):.5f}|
|M07 路径留出|{fn('M07_TRANSLATION_HOLDOUT','UNCOMPENSATED'):.5f}|{fn('M07_TRANSLATION_HOLDOUT','ORACLE_POSE'):.5f}|{fn('M07_TRANSLATION_HOLDOUT','AUTO_MAP_POSE'):.5f}|
|M08 转向留出|{fn('M08_TURN_HOLDOUT','UNCOMPENSATED'):.5f}|{fn('M08_TURN_HOLDOUT','ORACLE_POSE'):.5f}|{fn('M08_TURN_HOLDOUT','AUTO_MAP_POSE'):.5f}|

因此自动补偿有条件改善，同时静水移动失败。无尺度单目物理速度不可辨识，通过联合缩放场景与相机平移产生相同投影的实际检查说明。2D变换回归使用明确添加的静态标记边框，不冒充真实三维移动相机。未运行RAFT或大型网络训练。

## 6. 非稳态水动力和视觉配对

实际ANUGA4.2.0/DE1：LAKE平衡、S01/S02/S03、独立扰动S02_BACKGROUND及网格/输出间隔敏感性。粗网格1156单元、细网格4620；S01–S03各20s、0.2s输出。原始双精度质量收支残差约1e-15m³；从发布float32数组独立复算使用量化误差上界，不能宣传存储数组达到双精度残差。

原封断言的上游干床溃坝测试实际通过178.255s，打印的速度误差全部保留，不能由水位/动量断言通过推断所有速度精度通过。S02网格细化速度差异约0.08849m/s、水深RMSE0.01222m；输出间隔差异约0.000376m/s，这不是CFL收敛证明。

BFHGO3实际表格支持实验水位/流量/源视觉速度，但没有原始视频，且MURI实验布局与本地12×4m原型不同，不计算不匹配的实验RMSE。

同一个S02参考实际渲染FIXED/FORWARD/TURN三条相机路径，共51帧、0.4s支持。非自治RK2时刻错误已修复并逐步独立复算；旧结果在本地标为不合格诊断。粒子采用u_surface=u_bar仅作为生成假设，不是实测水面/深均转换关系。

## 7. 异步移动观测与重建

实际168组：A理想几何观测、B图像估计；随机、单路径、交替异步路径和三种深度可见性假设；7基线、因果/离线模式。输入与目标文件分离，观察可用时刻为帧对结束，数值主湿域作为明确给定输入。遮挡、视锥及路径来自实际生成相机；不宣称真实车辆可通行规律。固壁线段约束及平行边界漏洞已测试修复。

以下为B图像因果结果，共同有效支持比较：

|机制|共同留出数|独立背景EPE|图像空间IDW EPE|图像+模型更新EPE|
|---|---:|---:|---:|---:|
{gain_rows}

单位m/s。**当前图像观测在{sum(r['improved_over_background'] for r in image)}/{len(image)}个因果机制上改善背景**。虽然优于简单空间IDW，但相对于独立扰动水动力模型出现退化。理想A观测与实际B观测分开报告，不能用理想A增益证明实际视觉状态估计有效。

## 8. C1–C4数据增量

'''+'\n'.join(f"- {r['contribution']}：{r['status']}。{r['actual']}。限制：{r['limit']}。证据：`{r['evidence']}`。" for r in evidence.to_dict('records'))+f'''

## 9. Scientific Data审稿级评价

最强的实际增量是可审计三维物质/相机运动参考、非稳态生成配对、路径异步输入/目标及失败基线。现场资料证明真实城市事件存在，但高误差条件场不能当作高质量密集监督。训练适用性限于已知生成域；真实现场与有限人工轨迹适于诊断/评价，不代表移动城市相机泛化。

技术验证与证据语义已有实物支撑，但真实移动城市观测、代表性独立水动力范围、现场条件标定及长期开放存档仍不足。**目前不建议直接以高精度真实城市瞬时流场数据集投稿**。期刊强调技术质量、充分描述和可获取复用，不以本项目内部像素/覆盖率门槛作为官方录用条件。官方依据见`literature/primary_evidence_registry.csv`。

## 10. 存储和远端生产

实际分类占用见`storage_by_category.csv`，逐场景视频和参考实测容量见`storage_forecast.json`。全历史会话空间峰值未测量，不虚构；统一入口运行期间的采样峰值见`logs/latest_cli_run.json`。没有将GPU存在写成已运行深度学习算法。

远端方案为AUTHORIZED_LIMITED，限定合成/数值/R/Q范围；按独立水动力情景分批，而不是靠相机外观变体虚增情景数。实际未启动正式生产。

## 11. 独立科学闸门、交付与复现

数组重算一致性检查{result['computational_checks']}项，失败{len(result['failed_computational_checks'])}项。工程核验不替代物理精度。

|闸门|状态|判断|实际证据|
|---|---|---|---|
{gate_rows}

14项任务均有PASS、PASS_LIMITED或BLOCKED解释；MARV外部影像/仪器比较明确BLOCKED。8张实际SVG/PDF/PNG及源表在`figures/`。候选包与合格限定子集在`release/`；新目录解压核验见`validation/release_isolated_verification.json`。Git真实提交和推送见`reports/git_sync_receipt.json`。

复现：

```text
python run_local_validation_v1.py --config configs/local_validation_v1.yaml --stage all --offline --resume
python run_local_validation_v1.py --verify-only
python -m scripts.local_validation_v1.verify_science --root <extracted-package>
```

首条完整历史复现需要原始固定DOI文件和已有v0.2/v0.3回归数据；独立包验收无需隐藏旧目录。ANUGA使用独立环境，支持环境变量HYDROFLOW_ANUGA_PYTHON。细节见`docs/local_validation_v1_usage_zh.md`。

## 12. 最终科学边界与最小剩余证据

没有真实行车记录仪；没有真实移动城市相机独立验证。现场与实验图像所得为视觉估计，三维相机参考为生成数据，ANUGA为深均数值模型，补全为预测R。真实现场准确性和视觉增益不足不是通过增加相同软件运行次数可以解决的问题。

保留公开数据研究定位时，最小补充是：核验现场源图像时间裁剪、局部物理尺度/水面及物质运动证据；获取具备时间/尺度/参考支持的公开真实移动影像，或明确将移动部分限定为生成基准；增加独立水动力情景后再评价泛化。没有实际开展或虚构新的真实水力实验。
'''
    if inherited:
        inherited_rows='\n'.join(f"|{a['project']}|{a['pairs']}|{a['support_s']:.3f}|{a['coverage']:.2%}|{a['unit_conversion_max_difference_m_s']:.2g}|" for a in inherited)
        supplement='''### 作者校正继承型现场产品（与新DLT/NCC分开）

直接读取原作者过滤后的物理向量，逐向量核验它与原始像素位移、源GSD和源dt的对应关系。没有用速度参考拟合比例或时钟。通过者可作为V1继承型条件视觉观测；这是格式/单位和来源一致性，不是独立物理精度。

|项目|帧对|支持(s)|非零接受覆盖率|单位换算最大差(m/s)|
|---|---:|---:|---:|---:|
'''+inherited_rows+'''

另外三个项目的原始/过滤向量不满足此对应检查，原因及首个差异位置保留在`validation/source_inheritance_failures.json`，不能无依据混用版本。源双方分量为零的记录按含义不明的拒测/缺失处理，不当作静水真值。继承型产品保留原作者尺度/过滤及水面假设限制，不宣称新生成了原仓库没有的逐帧对速度。新增价值集中于统一参考关系、时间支持和可复算接口。

'''
        text=text.replace('## 4. 真实短时视觉参考',supplement+'## 4. 真实短时视觉参考')
    interface=facts.get('interface_observation_diagnostics',[])
    if interface:
        selected=[r for r in interface if r['context'].endswith('R02_SINGLE_PATH') or r['context'].endswith('R03_ASYNC_PATHS')]
        detail='\n'.join(f"|{r['context']}|{r['observed_intervals']}|{r['observed_EPE_m_s']:.5f}|{r['background_same_observed_support_EPE_m_s']:.5f}|{r['fraction_observed_vectors_better_than_background']:.2%}|{r['estimated_endpoint_inside_solid']}|" for r in selected)
        supplement='''### 水动力—图像—异步输入的独立接口复算

独立程序直接从原水动力输出的三个采样点重建区间目标，并只使用图像NCC、估计位姿、初始度量地图和名义水面重建实际B类输入；核验路径交替、单位、节点及可用时间，未读取未来真实相机位姿来重建观测。所有接口数值一致，不存在以真实速度冒充图像输入的现象。

|场景|观测向量区间|观测EPE(m/s)|同观测位置背景EPE(m/s)|优于背景的观测比例|估计终点落入固体|
|---|---:|---:|---:|---:|---:|
'''+detail+'''

因此当前观测本身已比背景更嘈杂，不能把无增益归结为没有连接计算链。终点落入已知固体是额外几何拒测标记，保存在`quality/mobile_observation_geometry_qc.parquet`；其生成不使用目标速度。原冻结噪声输入及168组结果保持原样以供回归，不能把这些噪声观测称为V2合格物理测量，也不事后删除不利样本制造增益。接口审计与误差归因见`validation/end_to_end_interface_audit.json`和`observation_background_error_decomposition.csv`。

'''
        text=text.replace('## 8. C1–C4数据增量',supplement+'## 8. C1–C4数据增量')
    table(OUT/'metadata/verified_data_increment_statistics.csv',[dict(product='real_flood_video_projects',count=len(field),unit='acquisitions',independence='one event, two streets'),dict(product='conditional_author_inherited_field_products',count=len(inherited),unit='acquisitions',independence='same event; source outputs already public'),dict(product='human_reviewed_tracks',count=human['accepted_unique_material_tracks'],unit='tracks',independence='one acquisition, two clips'),dict(product='3D_kinematic_reference',count=len({r['case'] for r in motion}),unit='camera cases',independence='same kinematic water velocity'),dict(product='transient_hydro_reference',count=3,unit='numerical scenarios',independence='prototype, not experiment validated'),dict(product='coupled_visual_hydro',count=len(facts['coupled']),unit='camera paths',independence='one S02 hydraulic simulation'),dict(product='async_reconstruction',count=facts['reconstruction']['trials'],unit='evaluation trials',independence='one reference hydraulic scenario')])
    text=text.replace('实际168组：','初始6种基线预先列入配置；background_update为回顾性标准残差基线。S02是已暴露的回归样本，不以这些结果宣称盲测算法增益。图像NCC窗口提供局部影像运动，而评价目标是数值单元位置的区间平均深均速度；粒子路径、窗口和单元支持差异也是误差来源，不将其当作支持完全一致的仪器精度。实际168组：')
    (OUT/'reports/local_validation_execution_report_zh.md').write_text(text,encoding='utf8')
    (OUT/'reports/scientific_data_readiness_zh.md').write_text('# Scientific Data 数据产品成熟度\n\n'+text[text.index('## 8.'):text.index('## 10.')],encoding='utf8')
    return final

def selected_files(qualified=False):
    files=[]
    for p in OUT.rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(OUT);parts=rel.parts
        if parts[0] in ['logs','release','sources','literature']:continue
        if any(s in parts for s in ['diagnostics','cache_A','official_dam_break','coupled','__pycache__']):continue
        if p.name in ['project.xml','human_reviews.jsonl','reviewer_identity_map.local.json','controls_origin_diagnostic.jpg','source_static_mask_interpretation.png']:continue
        if 'local_only' in p.name or p.name.endswith('.sww'):continue
        if parts[0]=='transient' and p.suffix=='.npz' and 'boundaryfix' not in p.name and 'coupled_rk2' not in parts:continue
        if p.name in ['independent_science_recalculation.json','release_isolated_verification.json','qualified_isolated_verification.json','git_sync_receipt.json','final_local_acceptance_receipt.json']:continue
        if qualified and parts[0] in ['field','fixed']:continue
        if qualified and p.name=='standardized_observations.parquet':continue
        files.append(p)
    for name in ['anuga_official_validation_final.log','republique_range_recovery.json']:
        if (OUT/'logs'/name).exists():files.append(OUT/'logs'/name)
    for p in (OUT/'literature').glob('*.csv'):files.append(p)
    for p in (OUT/'sources/experiment').glob('*.tab'):files.append(p)
    return files

def package(result):
    release=OUT/'release';release.mkdir(exist_ok=True)
    (OUT/'metadata/DATA_LICENSES.md').write_text('''# License and attribution

New synthetic/numerical/reference and reconstruction products: CC BY 4.0, with HydroFlow-Bench attribution and source citations. New local_validation_v1 code: MIT. Third-party original licenses remain authoritative.

Rive-de-Gier (Dramais and Le Coz), DOI10.57745/EITAMZ V1.0 and MURI DOI10.57745/BFHGO3 V1.0: Etalab 2.0. Liège source: DOI10.5281/zenodo.5254164, CC BY 4.0. Human visual tracks inherit shared camera limitations, and reviewer identities are pseudonymized. ANUGA4.2.0 is GPL software used to generate outputs; its source license is independent of new simulation output licensing. All citations and fixed file checksums must accompany reuse.

Raw city video/image frames, private workstation project.xml and actual reviewer names are excluded from derived packages. Raw files are retrieved from their fixed public DOI versions. Figure2 uses a water-only crop. Synthetic rendered image data contain no actual people/vehicles. No new DOI is claimed.
''',encoding='utf8')
    (OUT/'metadata/README_release.md').write_text('''# HydroFlow-Bench local scientific validation

Decision: GO_LIMITED, not high-precision real urban ground truth. Read reports/local_validation_execution_report_zh.md, metadata/data_dictionary.yaml and product certification before use.

The candidate preserves conditional field estimates, true human visual evidence, synthetic camera/hydro references, predictions and negative results. The qualified subset is explicitly limited to generated/numerical references and R/Q benchmark usage; it does NOT certify real field accuracy.

Reference targets are separate from *_inputs.npz. Known numerical wet domain and initial metric static scene are supplied inputs. Never use future true poses or target velocity as estimator inputs. CAUSAL availability is interval end. Read source license notices.

From the extracted package root: python -m scripts.local_validation_v1.verify_science --root .
Full raw regeneration requires fixed DOI retrieval plus optional historical real-lab regression data; independent package verification does not.
''',encoding='utf8')
    codefiles=list((ROOT/'scripts/local_validation_v1').glob('*.py'))+[ROOT/'scripts/__init__.py',ROOT/'run_local_validation_v1.py',ROOT/'configs/local_validation_v1.yaml',ROOT/'requirements-local-validation.txt',ROOT/'docs/local_validation_v1_usage_zh.md',ROOT/'tests/test_local_validation_v1.py',ROOT/'LICENSE-local-validation-v1.txt']
    receipts=[]
    for qualified,label in [(False,'candidate'),(True,'qualified-subset')]:
        files=selected_files(qualified)+[p for p in codefiles if p.exists()];files=sorted(set(files));manifest=dict(version='v1.0-local',scope='generated/numerical references plus R/Q only' if qualified else 'all required derived successes, conditional/failure evidence; no raw field frames',exclusions=['raw large city sources by DOI pointers','private reviewer identity','private project.xml','superseded faulty coupled arrays retained locally'],code_commit=git('rev-parse','HEAD'),files=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
        mp=release/('qualified_release_manifest.json' if qualified else 'release_manifest.json');dump(mp,manifest);name='HydroFlow-Bench-v1.0-local-'+('qualified-subset' if qualified else 'validation-candidate')+'.zip';archive=release/name
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in files:z.write(p,p.relative_to(ROOT).as_posix())
            z.write(mp,'local_validation_v1/release/release_manifest.json')
        # New directory, same complete relative tree; verifier must not see ROOT's old data.
        scratch=Path(tempfile.mkdtemp(prefix='hydroflow_psat_',dir=release));
        with zipfile.ZipFile(archive) as z:z.extractall(scratch)
        env=os.environ.copy();env['PYTHONPATH']=str(scratch)
        r=subprocess.run([sys.executable,'-m','scripts.local_validation_v1.verify_science','--root',str(scratch)],cwd=scratch,env=env,capture_output=True,text=True,encoding='utf8')
        # The qualified subset deliberately excludes field/human data, so use its
        # own scope verifier rather than requiring non-included real references.
        if qualified:
            errors=[]
            for item in manifest['files']:
                p=scratch/item['path']
                if not p.exists() or sha(p)!=item['sha256']:errors.append(item['path'])
            with np.load(scratch/'local_validation_v1/transient/coupled_rk2/FORWARD/reference.npz') as ref:reference_hash=str(ref['hydro_reference_sha256'])
            checks_ok=not errors and reference_hash==sha(scratch/'local_validation_v1/transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz')
            receipt=dict(package=name,bytes=archive.stat().st_size,sha256=sha(archive),isolated_directory=scratch.relative_to(ROOT),scope='qualified generated/reference/R/Q subset only; real field/human records excluded',hash_failures=errors,paired_reference_hash_valid=bool(checks_ok),independent_verifier_returncode=r.returncode,stdout=r.stdout[-12000:],stderr=r.stderr[-4000:],passed=bool(checks_ok and r.returncode==0))
        else:receipt=dict(package=name,bytes=archive.stat().st_size,sha256=sha(archive),isolated_directory=scratch.relative_to(ROOT),returncode=r.returncode,stdout=r.stdout[-16000:],stderr=r.stderr[-4000:],passed=r.returncode==0)
        target=scratch.resolve();parent=release.resolve()
        if target.is_relative_to(parent) and target.name.startswith('hydroflow_psat_'):
            try:shutil.rmtree(target);receipt['temporary_isolation_removed_after_verification']=True
            except PermissionError:receipt['temporary_cleanup_status']='Windows external file lock; retained diagnostic directory, no impact on verified bytes'
        dump(OUT/'validation'/('qualified_isolated_verification.json' if qualified else 'release_isolated_verification.json'),receipt);receipts.append(receipt)
        print('ISOLATED_RELEASE',label,'passed',receipt['passed'],'bytes',receipt['bytes'],flush=True)
    dump(release/'package_receipts.json',receipts)
    return receipts

def run():
    init()
    from .audit_chain import run as replay_interfaces
    replay_interfaces(ROOT,write=True)
    import zarr
    dataset=zarr.open_group(str(OUT/'reconstruction/reconstruction_predictions.zarr'),mode='a');dataset.attrs.update(methods_frozen=False,baseline_protocol='Six initial baselines; background_update is retrospective standard residual baseline, no blind independent efficacy claim');zarr.consolidate_metadata(str(OUT/'reconstruction/reconstruction_predictions.zarr'))
    d=pd.read_csv(OUT/'reconstruction/reconstruction_metrics.csv');d['protocol_role']=np.where(d.method=='background_update','RETROSPECTIVE_STANDARD_BASELINE','INITIAL_BASELINE');table(OUT/'reconstruction/reconstruction_metrics.csv',d)
    dump(OUT/'config/post_exposure_metadata_amendment.json',dict(date='2026-12-02',changes=['Source author vector inheritance branch, per-project raw/filter/unit correspondence without velocity-fitted scale','Additional dimension-wise primary source comparison including FRED and MARV2025','Background residual update identified as retrospective baseline; S02 is exposed regression, not a blind scientific holdout'],unchanged=['original frozen protocol','predicted numeric arrays and target split','physical input parameters and quality thresholds'],purpose='accurate evidence and reuse boundary, not post-hoc numerical acceptance relaxation'))
    leakage_audit();r=verify_science.run(write=True,check_manifest=False);reports(r)
    receipts=package(r)
    # Report the independently observed isolated result without mutating frozen package files.
    gates=r['gates']
    for g in gates:
        if g['gate']=='G10':g['status']='PASS' if all(x['passed'] for x in receipts) else 'FAIL';g['reason']='Actual isolated candidate array/manifest recomputation and qualified scoped checks'
    reports(r,isolated=[dict(package=x['package'],passed=x['passed'],scope='actual preliminary isolated array/manifest validation; final archives independently rechecked below') for x in receipts])
    if all(x['passed'] for x in receipts):receipts=package(r)
    dump(OUT/'reports/final_local_acceptance_receipt.json',dict(packages=receipts,decision='GO_LIMITED' if r['computational_integrity'] and all(x['passed'] for x in receipts) else 'GO_CONDITIONAL',report_note='Isolated verification receipts and this final receipt postdate frozen package reports. The final signed local report is authoritative; frozen package contains construction-stage G10 status.'))
    if not r['computational_integrity'] or not all(x['passed'] for x in receipts):raise RuntimeError('Independent acceptance/package checks failed')

if __name__=='__main__':run()
