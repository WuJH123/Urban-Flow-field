"""Scientific status reporting: blocked and failed evidence is never counted as passed."""
from .common import *
import xarray as xr,shutil

def read(path,default=None):
 p=OUT/path;return json.loads(p.read_text(encoding='utf8')) if p.exists() else default

def generate(cfg):
 report=OUT/'reports';report.mkdir(exist_ok=True);rows=[];bodart=pd.read_csv(OUT/'validation/bodart_source_parameter_baseline.csv');particle=bodart[(bodart.case=='01_particles')&(bodart.scope=='held_out_test')&(bodart.reference_alignment=='forward_i')].iloc[0].to_dict();wash=pd.read_csv(OUT/'validation/washtreet_author_mean_comparison.csv');catalog=pd.read_csv(OUT/'metadata/product_catalog.csv');sparse=pd.read_csv(OUT/'reconstruction/sparse_metrics.csv');quality=pd.read_csv(OUT/'uncertainty/quality_comparison.csv');increment=read('benchmark/increment_summary.json',{});geometry=read('calibration/washtreet/test4_cam1_control_hypothesis.json',{});radial=read('calibration/washtreet/test4_radial_sensitivity.json',{});cross=read('validation/cross_facility_validation_report.json',{'status':'BLOCKED_RAW_ARCHIVE_NOT_READY'});release=read('validation/release_reverification.json',{});independent=read('validation/independent_local_recalculation.json',{});preserve=read('audit/v01_preservation_check.json',{})
 def gate(id,status,reason,evidence):rows.append(dict(gate=id,status=status,reason=reason,evidence=evidence))
 gate('G0','PASS' if len(catalog)>=20 else 'FAIL','Original source DOI/version and SHA/CRC inventories retained; ranged ZIP extraction verifies member CRC, not whole archive MD5.','sources/washtreet/frame_inventory.parquet; metadata/source_licenses.json')
 gate('G1','PARTIAL','Source-local time chains explicit; 1500 frames provide59.96s pair support. Source reference field convention and instrument clock remain conditional.','metadata/product_catalog.csv; validation/perspective_reference_status.json')
 gate('G2','FAIL','Test4 Cam1 held-out reprojection RMSE='+str(geometry.get('heldout_reprojection_rmse_px'))+'px exceeds2px. Author-rectified1mm path is inherited and explicitly restricted; raw chain is not certified.','calibration/washtreet/test4_cam1_control_hypothesis.json; calibration/washtreet/test4_radial_sensitivity.json')
 gate('G3','PASS_LIMITED','Local regression remains reproducible and expanded OpenPIV is evaluated. Source Case1 NCC uses750points andcorr>.85; particle filtered coverage='+str(particle['roi_coverage'])+' must be read against70% internal coverage gate. Native perspective is px/s; source elevation statistics support conditional SI sensitivity only.','validation/bodart_source_parameter_baseline.csv; validation/perspective_height_evidence_update.json')
 gate('G4','PASS_LIMITED','Two complete nominal60s source sequences, three ROIs each, six aggregation windows and author mean comparison computed; low retained areas and inherited/provisional geometry limit interpretation.','benchmark/time_product_increment.csv; validation/washtreet_author_mean_comparison.csv')
 gate('G5','BLOCKED','No new visual record establishes independent instrument geometry, time and footprint simultaneously. USGS fallback metadata/video and radar examined; not synchronous city shallow-flow validation.','validation/instrument_reference_status.json; references/usgs_file_inventory.csv')
 gate('G6','PASS_LIMITED','Synthetic held-out risk/coverage, high-coverage failure cases and explicit abstention computed. Transfer to real-water physical risk and statistical CIs unvalidated.','uncertainty/quality_comparison.csv; uncertainty/risk_coverage.csv')
 gate('G7','PASS_LIMITED','3360 actual reference/visual sparse trials with exact heldout masks and predictions; one simulation, unverified obstacle topology, offline temporal interpolation.','reconstruction/protocol.json; reconstruction/sparse_metrics.csv')
 gate('G8','PASS_LIMITED' if cross.get('status','').startswith('COMPUTED') else 'BLOCKED','Second-facility outcome: '+str(cross.get('status'))+'. Different camera viewpoints are never merged into a synchronous field.','validation/cross_facility_validation_report.json')
 gate('G9','PASS' if release.get('engineering_status')=='PASS' else 'PENDING','Standalone extracted-ZIP hash and numeric recomputation '+str(release.get('engineering_status','not yet complete'))+'. Reproducibility is separate from physical validity.','validation/release_reverification.json (external final-package receipt)')
 decision=dict(decision='GO_CONDITIONAL',engineering_status=release.get('engineering_status','LOCAL_RECOMPUTATION_'+independent.get('engineering_status','PENDING')),scientific_status='PARTIAL_WITH_GEOMETRY_FAILURE_AND_INSTRUMENT_BLOCK',data_maturity='CONDITIONAL_CANDIDATE_NOT_VALIDATED',allow_unconditional_scale_up=False,allowed_scope='continue bounded author-rectified visual products and qualified synthetic benchmarks; retain unknown/failed regions',not_allowed='full physically certified city velocity production, real moving-camera reconstruction, cross-hydrodynamic-generalization or calibrated95%CI claims',reason='New time-resolved products and reproducible sparse tasks exist, but raw geometry/instrument pairing and cross-facility certification have critical gaps.',scientific_data_ready=False)
 gate_report=dict(gates=rows,strict_pass=sum(r['status']=='PASS' for r in rows),limited_pass=sum(r['status']=='PASS_LIMITED' for r in rows),failed=sum(r['status']=='FAIL' for r in rows),blocked=sum(r['status']=='BLOCKED' for r in rows),partial=sum(r['status']=='PARTIAL' for r in rows),pending=sum(r['status']=='PENDING' for r in rows),blocked_counted_as_pass=False,**decision);dump(OUT/'validation/scientific_gate_report.json',gate_report);dump(OUT/'validation/scientific_gates.json',gate_report);dump(report/'next_stage_decision.json',decision)
 physical=dict(new_independent_instrument_validation_passed=False,particle_synthetic_heldout=particle,washtreet_reference_class='B_author_visual_mean_with_provisional_axes',washtreet_mean_rows=wash.to_dict('records'),raw_geometry=geometry,cross_facility=cross,uncertainty_calibrated_CI=False,decision=decision)
 physical['perspective_source_height_prior']=read('validation/perspective_height_evidence_update.json');physical['perspective_source_height_sensitivity']=pd.read_csv(OUT/'validation/perspective_source_height_sensitivity.csv').to_dict('records') if (OUT/'validation/perspective_source_height_sensitivity.csv').exists() else []
 dump(OUT/'validation/physical_validation_report.json',physical);dump(OUT/'validation/washtreet_calibration_report.json',dict(same_condition_cam1=geometry,radial_sensitivity=radial,photo_dynamic_registration=read('calibration/washtreet/test4_raw_geometry_audit.json'),author_processed_grid=read('calibration/washtreet/author_processed_grid_registration.json'),certified=False))
 operator=dict(status='UNDEFINED_PHYSICAL_OBSERVATION_OPERATOR',pairing_class='S5',quantity='source radar surface-velocity statistic; required viewing-direction and footprint aggregation must be established',clock_offset_s=None,clock_drift=None,radar_image_footprint=None,viewing_direction=None,independent_metric_geometry_certified=False,can_compute_new_independent_error=False,usgs_actual_pilot=read('validation/usgs_minimal_pilot.json'),leitao='original author SSIV/radar table is retained as source reference, not counted as our new measurement');dump(OUT/'references/sensor_observation_operator.json',operator)
 (report/'unresolved_reference_requirements.md').write_text('''# 独立参考仍需的最小资料

Leitão：独立尺度/相机模型和留出距离；视频与雷达时钟变换；雷达足迹在图像中的位置及大小；表面速度观测方向和时间积分支持。

USGS ACS：已获得原始视频、两个源尺度点、雷达记录及图像局部运动；仍需核对视频09:52:24Z与雷达12:07:22的时钟关系，建立相机运动/透视校正和独立留出尺度，以及最大速度雷达位置/足迹的图像投影。不得把任意ROI均速直接与雷达极值比较，也不得把ADCP深度平均速度当作水面速度。

无法建立观测算子时，独立误差为缺失/BLOCKED，不伪造零误差或以算法间一致性替代物理验证。
''',encoding='utf8')
 timerows=[]
 for p in (OUT/'velocity_fields').glob('washtreet*/*/pairs.zarr'):
  ds=xr.open_zarr(p);r=dict(sequence=ds.attrs['sequence'],method=ds.attrs['method'],source_frames=1500,pairs=ds.sizes['time'],nominal_exposure_s=60,measured_pair_support_s=float(ds.t_end.max()-ds.t_start.min()),unmeasured_tail_s=.04,pair_valid_fraction=float(ds.valid.values.mean()));windows=[]
  for q in p.parent.glob('window_*s.zarr'):
   a=xr.open_zarr(q);windows.append(dict(window=q.stem,count=a.sizes['time'],finite_fraction=float(np.isfinite(a.velocity.values).all(-1).mean()),median_support_fraction=float(np.median(a.support_fraction.values))))
  r['windows']=windows;timerows.append(r)
 dump(OUT/'validation/washtreet_time_resolution_report.json',dict(experiments=2,unique_frames=3000,products=timerows,quality_support_threshold=.8,mean_reference_is_not_instantaneous_truth=True))
 aliases={'audit/v01_reproduction_report.json':'v01_reproduction_report.json','validation/scientific_gate_report.json':'scientific_gate_report.json','validation/physical_validation_report.json':'physical_validation_report.json','validation/washtreet_calibration_report.json':'washtreet_calibration_report.json','validation/washtreet_time_resolution_report.json':'washtreet_time_resolution_report.json','validation/bodart_source_parameter_baseline.csv':'bodart_reproduction_metrics.csv','uncertainty/quality_comparison.csv':'quality_calibration_metrics.csv','reconstruction/sparse_metrics.csv':'sparse_reconstruction_metrics.csv','benchmark/competitor_dataset_matrix.csv':'competitor_dataset_matrix.csv','benchmark/scientific_novelty_evidence.csv':'scientific_novelty_evidence.csv','metadata/product_catalog.csv':'data_product_inventory.csv'}
 for src,dst in aliases.items():shutil.copyfile(OUT/src,report/dst)
 table(report/'real_reference_validation_metrics.csv',[dict(source='Leitao',reference='radar',new_comparison='BLOCKED',EPE_m_s=None,reason='scale/clock/footprint not established'),dict(source='USGS_ACS',reference='radar',new_comparison='BLOCKED',EPE_m_s=None,reason='source times differ, only2 scale points, radar pixel footprint absent; no invalid RMS produced')])
 shutil.copyfile(report/'real_reference_validation_metrics.csv',OUT/'validation/real_velocity_metrics.csv');shutil.copyfile(OUT/'validation/physical_validation_report.json',OUT/'validation/real_physical_validation_report.json');shutil.copyfile(OUT/'references/instrument_pairing_inventory.csv',OUT/'references/sensor_pairing_table.csv')
 direct=[]
 for p in (OUT/'literature').glob('*.html'):direct.append(p)
 for p in (OUT/'sources/usgs').rglob('*'):
  if p.is_file() and p.suffix.lower() in ['.json','.csv','.xml','.jpg','.bat','.py'] and p.stat().st_size<20e6:direct.append(p)
 for name in ['LSPIV-ParameterDescription.pdf','Dataset 1.rar','Dataset 2.rar','ModelsParameters.rar']:
  p=OUT/'sources/liege'/name
  if p.exists():direct.append(p)
 bulk=read('metadata/download_ledger.json',{});dump(OUT/'metadata/download_accounting_scope.json',dict(tracked_range_and_standalone_video_payload_bytes=bulk.get('bytes'),saved_direct_GET_source_payload_bytes=sum(p.stat().st_size for p in direct),direct_payload_scope='small source archives, paper responses, USGS metadata/calibration files; measured saved bodies, not exact TCP/TLS traffic',bulk_request_counter_scope='completed tracked HTTP Range requests; direct GETs and rejected Range handshakes separate',interrupted_old_downloader_payload_uncertainty_upper_bound_bytes=64*1024*1024,budget_gb=cfg['resources']['download_budget_gb'],installation_downloads_included=False,bulk_ledger=bulk))
 provenance=dict(source_records=[str(p.relative_to(OUT)) for p in (OUT/'sources').glob('*record.json')],frame_inventory='sources/washtreet/frame_inventory.parquet',bulk_network=read('metadata/download_ledger.json'),secondary=read('sources/secondary_acquisition.json'),v01_preservation=preserve,source_licenses=read('metadata/source_licenses.json'),original_v01_inputs='metadata/v01_frozen_files.json');dump(report/'source_provenance.json',provenance)
 tasks=[('P00','PASS','v0.1 immutable inventory and environment frozen'),('P01','PASS','v0.1 metrics/ZIP independently audited'),('P02','PASS_LIMITED','expanded/native/source-parameter baseline and perspective downgrade computed'),('P03','FAIL','same-condition Cam1 control holdout exceeds2px; no certification'),('P04','PASS_LIMITED','two1500-frame experiments,3ROIs,2methods,6windows; support limits explicit'),('P05','BLOCKED','Leitao and USGS new instrument pairing unresolved'),('P06','PASS_LIMITED','synthetic risk/coverage calibrated; real transfer/CI unvalidated'),('P07','PASS_LIMITED' if cross.get('status','').startswith('COMPUTED') else 'BLOCKED',str(cross.get('status'))),('P08','PASS_LIMITED','3360 reproducible frozen sparse trials; topology/cross-simulation claims excluded'),('P09','PASS','typed native/window/reference/evidence products and source licenses'),('P10','PASS','six-source competitor matrix and C1-C4 measured increments'),('P11','PASS','8actual SVG/PDF/600dpi PNG figures with caveats'),('P12','PASS' if release.get('engineering_status')=='PASS' else 'PENDING','independent local and standalone extracted package verification')];table(report/'task_checklist.csv',[dict(task=t,status=s,outcome=o) for t,s,o in tasks])
 text=f'''# HydroFlow-Bench v0.2 科研执行报告

决策：**GO_CONDITIONAL**。已实际生产时间分辨产品，不能启动无依据全量物理测速生产。工程复算通过与物理精度通过是不同结论。

Bodart 扩大区域、源参数NCC留出时段：粒子 EPE={particle['epe']:.6f}m/s，中位幅值偏差={particle['median_rme_percent']:.3f}%，EE<1px={particle['epe_under_1px']:.3%}，覆盖率={particle['roi_coverage']:.3%}。Case1采用IA60、搜索x[0,25]/y[-10,10]、相关系数>.85，750点声明网格覆盖源参考域（边界内缩.01m）；不套用Case2的.4门槛与速度范围。原作者精确网格坐标未知，参考field_i时间约定未得到作者独立确认；保留三种时间关系敏感性结果，未根据测试误差选定约定。透视主基准保持px/s；原文提供水面Z均值.428m、范围.407–.447m，已用于条件SI敏感性产品，逐点逐时高程仍未知，不冒充完全验证物理观测。

WASHTREET：两组各1500帧，2998个独特帧间区间，6个固定区域，8994个区域帧对、17988个算法区域帧对，{increment.get('new_window_fields')}个实际聚合场，支持.5/1/2/5/10/60s。真实相邻帧支持59.96s，末尾.04s未虚构。作者均值参考B类为视觉均值，不是独立仪器真值。作者坐标网格转置和1基像素偏移精确吻合，但原始几何链和绝对轴向仍带限制。

同工况Test4 Cam1：27个候选控制点，留出RMSE={geometry.get('heldout_reprojection_rmse_px',float('nan')):.3f}px，径向模型敏感性={radial.get('heldout_rmse_px',float('nan')):.3f}px，均未通过2px门槛。标定照片至动态视频的独立特征留出中位误差为{(read('calibration/washtreet/test4_raw_geometry_audit.json') or {}).get('independent_feature_holdout_median_px')}px；这不是尺度验证。新编号图及可编辑CSV可复核，未以降低速度RMSE选控制点。

真实参考：Leitao独立尺度、雷达足迹和时钟尚未闭合；USGS替代路径已实际检查GCP、视频元数据、雷达频谱及场点汇总，视频和雷达时钟不能直接配对。新独立仪器误差保持空值/BLOCKED，未复用原作者SSIV—雷达表冒充新精度。

质量：基于同一合成模拟的开发时段选择阈值，留出时段评价风险—覆盖率；无法达到开发风险门槛时明确拒测。质量变量不是概率置信度。真实域只有代理质量与多帧间隔稳定性，不能认定合成误差校准已迁移。RBF有限但爆炸的数值结果通过输入侧稳定性保护显式回退；源图像像素元数据修复保留了原始速度数组哈希不变的记录。

稀疏重建：{len(sparse)}组真实运行，5种子×4观测比例×4缺失机制×7方法×6任务语境。区分模拟参考→稀疏→参考验证、视觉估计→稀疏→模拟参考验证以及真实视觉场留出。真实WASHTREET目标是视觉参考，不能叫独立物理真值。仅一个独立水动力模拟；矩形域未完成水面/建筑/排水口人工拓扑核验，不能宣称真实道路路径约束。时间方法为离线双向插值；历史均值仅使用开发时段。

Liège：{cross.get('status')}。实际细节见cross_facility_validation_report.json，不同步视点不拼接为瞬时全街区场。

贡献：C1部分成立（完整时序候选场）；C2部分成立（统一物理/像素单位与支持，跨源几何缺口）；C3部分成立（模拟域参考验证，真实域风险未校准）；C4在有限任务上成立（实际掩膜、观测、目标、预测和可复算结果）。不支持完整原论文实现完全复现、同步真实移动相机观测、跨模拟泛化、全域可靠测速或已校准95%CI。

尚未达到Scientific Data正式投稿条件。P0补充为同工况控制点身份及独立几何/距离核验、雷达时钟和足迹配对、真实水面/固壁/排水口拓扑及第二设施物理核验、源方法与新增短时窗精度更直接的独立证据，以及正式可供评审的数据仓库DOI。

来源政策与原始方法见literature/primary_source_registry.csv；HTTP失败和内容尚需核验的状态保留。官方政策：[投稿指南](https://www.nature.com/sdata/submission-guidelines)、[审稿指南](https://www.nature.com/sdata/policies/for-referees)。本轮冻结的数值阈值是内部试生产门槛，不是期刊官方录用标准。

任务状态详见task_checklist.csv；失败和阻塞没有计为科学通过。最终ZIP复算回执是包外文件，以避免ZIP哈希自引用。v0.1保留核验见audit/v01_preservation_check.json。
'''
 (report/'pilot_v02_execution_report_zh.md').write_text(text,encoding='utf8')
 readiness='''# Scientific Data 投稿准备度

当前：未达到正式投稿条件，GO_CONDITIONAL。

已有内容：完整时间分辨候选速度、真实有限支持、原作者均值比较、模拟误差与质量风险、明确证据/配对类别、3360组可复算稀疏试验、8张实际图件与独立发布包读取工具。

关键缺口：原始同工况几何留出失败、独立视觉—仪器物理配对阻塞、作者校正影像绝对轴向仍需独立锚定、低可观测区域不能凭少量剩余向量宣称平均场复现、真实道路拓扑未核验、第二设施精度有限、统计置信区间未校准、正式数据仓库DOI及匿名评审链接尚未建立。

最小补充实验：同一固定视点采集带可见时钟的稳态浅水视频；预先测量至少4个拟合控制点和额外5个分布均匀的留出点，并用独立距离检查尺度；记录水面高程及镜头标定；雷达采样时间与视频时钟同步，测量/投影雷达足迹，明确雷达所测表面速度与图像支持的一致性；按冻结开发/测试时间划分报告面积覆盖和误差。采集规模与具体精度需依现场仪器量程确定，不凭空写出保证值。

官方要求的充分技术验证与可复用性不能用工程测试数量替代。源数据可开放不意味着二次生产结果自动获得独立物理真实性。
'''
 (report/'scientific_data_readiness_zh.md').write_text(readiness,encoding='utf8')
 return gate_report
