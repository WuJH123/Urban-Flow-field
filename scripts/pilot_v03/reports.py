"""Evidence-based final decision and finite stopping requirements."""
from .common import *
import shutil
def generate(result=None):
    if result is None:
        from .verify_science import verify
        result=verify(OUT,manifest=False)
    report=OUT/'reports';gates=result['gates'];decision=result['scientific_status'];dump(report/'scientific_gate_report_v03.json',dict(gates=gates,engineering_status=result['engineering_status'],checks=result['checks'],failures=result['failures'],scientific_status=decision,counts={s:sum(g['status']==s for g in gates) for s in ['PASS','PASS_LIMITED','FAIL','BLOCKED']}));dump(report/'preproduction_acceptance.json',dict(**{k:v for k,v in result.items() if k not in ['gates','details','authorized_scope','excluded_scope','mandatory_remaining_evidence']},authorized_scope=[],excluded_scope=result['excluded_scope'],mandatory_remaining_evidence=result['mandatory_remaining_evidence'],production_not_started=True))
    tasks=[('P00','PASS','Historical byte manifest and prospective protocol frozen'),('P01','PASS','Actual arrays, reference controls, sparse trials and all v02ZIP members independently read'),('P02','PASS_LIMITED','W-A inherited1mm pixel/grid relation verified; W-B9.308px fails, identities/distances missing; finite models stopped'),('P03','PASS_LIMITED','True2pass48->24 deformation50%overlap; source preprocessed input;2019/2020 vs2021 methods explicitly differ; no exact author software claim'),('P04','BLOCKED','Full60s actual sequences produced but manual/material trajectory reference0; no certified minimum short window'),('P05','PASS_LIMITED','Three actual instrument acquisitions; Tiber polygon and all7+13sourcepoints; precision/exact interval unknown and errors retained'),('P06','PASS_LIMITED','Common546-node grid and historicaltest; particleNCC coverage68.2% below70% target'),('P07','PASS_LIMITED','Source-parameterNCC IA20/asymmetricsearch on2300points,54.96s; corrected meanEPE.002946,DLT3.376px exceeds historical target'),('P08','PASS_LIMITED','Separate geometry/water/motion; unknown semantic labels; actual rejection and syntheticrisk, real probabilities uncalibrated'),('P09','PASS_LIMITED','Changed-product two-seed regression with exact observations/targets/predictions; real visual diagnostic and no topology claim'),('P10','PASS','V1 scope, blacklist and nonauthorizedproduction whitelist; no false V2/V3'),('P11','PASS_LIMITED','Measured incrementsC1-C4; main physical evidence incomplete'),('P12','PASS','Eight actual EnglishSVG/PDF/PNGfigures with source data and failure labels'),('P13','PASS' if result['engineering_status']=='PASS' else 'FAIL','Independent numeric and package checks separate from conditional science decision')]
    table(report/'task_checklist_v03.csv',[dict(task=t,status=s,outcome=o) for t,s,o in tasks])
    aliases={'metadata/acceptance_protocol_v03.yaml':'acceptance_protocol_v03.yaml','metadata/threshold_justification.md':'threshold_justification.md','audit/v02_independent_audit.json':'v02_independent_audit.json','audit/v02_issue_root_cause_matrix.csv':'v02_issue_root_cause_matrix.csv','validation/washtreet_final_calibration_report.json':'washtreet_final_calibration_report.json','calibration/washtreet_geometry_scope.json':'washtreet_geometry_scope.json','validation/source_method_reproduction_report.json':'source_method_reproduction_report.json','quality/velocity_rejection_waterfall.csv':'velocity_rejection_waterfall.csv','validation/time_resolved_product_acceptance.json':'time_resolved_product_acceptance.json','validation/qualified_time_windows.csv':'qualified_time_windows.csv','validation/bodart_final_acceptance_report.json':'bodart_final_acceptance_report.json','validation/independent_real_reference_report.json':'independent_real_reference_report.json','validation/liege_final_validation_report.json':'liege_final_validation_report.json','validation/cross_facility_compatibility_report.json':'cross_facility_compatibility_report.json','quality/real_domain_quality_validation.csv':'real_domain_quality_validation.csv','reconstruction/sparse_final_metrics.csv':'sparse_final_metrics.csv','benchmark/leakage_audit.json':'leakage_audit.json','metadata/data_dictionary.yaml':'data_dictionary.yaml'}
    for src,dst in aliases.items():shutil.copyfile(OUT/src,report/dst)
    requirements='''# 最小不可替代证据与停止条件

当前停止额外调参，正式全量生产未授权。

1. **几何/数据不足**：Test4 Cam1的RP身份仍是假设，平面9.308px、径向敏感性7.696px均失败。需要独立确认的控制点编号、至少一个不参与拟合的测量距离及控制面到水面的高程。单幅平面照片不能独立识别完整相机内参。原作者校正影像仅继承尺度，不冒充W-B通过。
2. **人工视觉证据缺失**：已有60个实际六帧标注任务及自动辅助轨迹，但0条人工审核。至少完成分层的真实物质粒子身份确认、逐帧坐标、误差、独立重复标注，再按冻结IA/时间支持比较。自动角点不能填补这个科学闸门；没有完成前不认证城市瞬时水面速度。
3. **仪器信息缺失**：Perks已下载并实际比较三个记录，网络不再是阻塞。需要原始仪器精度、测量方向/足迹和平均时段；Tiber/Bradano/Noce的有限视觉覆盖及实际大误差不得隐藏。河流区域/单点均速不代表城市密集瞬时场。
4. **第二设施几何限制**：Liège已按源IA20、搜索范围及相关阈值重新处理，仍需独立镜头/控制几何及留出距离核验。不能通过视觉均值匹配反推相机。
5. **原始平均场复现限制**：原2020论文与2021方法配置不同。精确PIVlab/Fudaa项目和原始平均场所对应裁剪时段未全部取得，不能宣称精确发表实现已复现。
6. **工程代码缺陷已修复的范围**：分离geometry_finite与certified、FB越界与残差、重叠区间支持。工程修复不补足水面身份和独立观测。

若公开资料无法补齐核心短时真值，最小自主实验：固定相机，独立测量控制点及留出距离，记录水面高程；至少三个稳定速度工况，每工况有/无示踪及重复采集；视频、表面速度仪及水深使用同一时钟/可见触发；记录仪器方向、测量体积/足迹和精度。单点仪器只验证其时空支持。密集二维瞬时验证须另用独立且已验证的密集测量系统（同步高精度粒子成像等），并报告两系统独立误差，不能用单点代替全场。原始标定、触发、视频、仪器记录开放；这些实验尚未开展，不计入本次成果。

**投稿开放性**：本地ZIP和GitHub代码不是新数据永久仓库DOI。只完成发布准备；未执行正式仓库发布或虚构DOI。
'''
    (report/'unresolved_evidence_requirements.md').write_text(requirements,encoding='utf8')
    readiness='''# Scientific Data 投稿准备度

当前为GO_CONDITIONAL，未授权正式全量生产，尚不适合直接投稿。

数据需求：城市浅水时间分辨、质量及配对接口仍有明确复用价值。新增价值：实际多级PIV时序、原始拒测原因、统一时间支持、Perks观测算子及稀疏评价均可独立读取；不主张首次1秒测速或首次跨地区汇编。技术质量：合成数值、Liège均值及参考误差已计算，但城市真实短窗参考、原始几何与仪器支持精度仍有限。标准化：跨源数据字典和认证等级已实现；几何有限的V1不能改称V2/V3。开放性：源DOI及许可清楚，新增派生包实际存在，正式长期仓库存档尚未执行。可复用性：提供原始向量、窗口、质量、参考、失败样本及独立复算代码；水体拓扑和真实概率误差仍不可泛化。

C1和C2仅限定成立，C3在合成域和可观察代理层面成立，C4在冻结数据补全任务上成立。核心物理证据不足时不给出9分成熟度。下一步只补不可替代证据，不再增加同类软件试验数量。

官方政策来源见literature/primary_evidence_registry.csv及本轮HTTP200正文。所有数值闸门是内部PSAT协议，不是期刊官方录用条件。
'''
    (report/'scientific_data_readiness_v03.md').write_text(readiness,encoding='utf8')
    was=pd.read_csv(OUT/'validation/washtreet_v03_mean_reference_metrics.csv');lie=json.loads((OUT/'validation/liege_final_validation_report.json').read_text());sensor=pd.read_csv(OUT/'quality/real_domain_quality_validation.csv');inc=pd.read_csv(report/'verified_data_increment_statistics.csv');protocol=yaml.safe_load((OUT/'metadata/frozen_velocity_config.yaml').read_text(encoding='utf8'));sparse=pd.read_csv(OUT/'reconstruction/sparse_final_metrics.csv')
    text=f'''# HydroFlow-Bench v0.3 原固定门槛协议前验验收记录

协议范围：metadata/acceptance_protocol_v03.yaml及其数值修复记录。用户修订协议的最新用途认证另存revised/reports/，不以新规则覆盖本记录。

**最终决策：{decision}。不启动正式全量生产。** 工程复算{result['engineering_status']}，不等同于物理精度通过。

当前可信复用范围为固定来源/尺度/时间的V0/V1条件性图像运动与视觉速度、合成参考回归和明确参考的稀疏补全。未认证V2城市瞬时表面速度、未授予完整时空场V3，也未将自然河流仪器对照外推到城市浅水。

## 关键计算结果

WASHTREET：27个候选RP，21拟合、6留出；独立复算平面RMSE9.30845294px、径向敏感性7.69618949px，均超过2px，独立距离和水面几何仍未知。W-A作者1mm/px路径的源网格、转置和一基偏移独立核验；原始W-B未通过。原尺寸编号图与27张局部图供人工确认，未改不利测试点。

实际两级变形：两工况冻结IA48->24、50%重叠、stride1，4sigma、归一化中值epsilon.15/threshold3及额外SNR/FB质量；保留越界与匹配失败。源2020方法描述IA128/64/32及时间/空间过滤，2021研究使用两级方案，故本轮明确SOURCE_INSPIRED_REPRODUCTION，不宣称精确复现发表软件。原作者预处理TIFF已含背景处理，本轮不虚构重新执行原始SLB。

两组1500帧、每组三个ROI完整重新处理，实际相邻支持59.96s，保留.5/1/2/5/10/60s且支持率门槛80%。每一区域误差/覆盖详见下表，低覆盖的微小均值误差不能代表全域精度。最小可靠物理短窗尚不能认证：0条独立人工审核轨迹，60个自动辅助任务仅作待标注资料。

{was.to_markdown(index=False)}

Perks：4TU v2原始32.9GBZIP采用Range获取必要成员，实际新增网络计数见metadata/download_ledger.json。Tiber410帧、Bradano600帧、Noce70帧及工作簿逐项核验。Tiber源雷达多边形四角(535,79),(693,79),(693,252),(535,252)，使用冻结等面积有效节点速度幅值平均，视觉1.213517m/s，对比雷达2.33m/s，绝对误差1.116483m/s，相对47.9177%，覆盖44.95%。全部Bradano7点、Noce13点与预定16/32/64px支持敏感性保留；仪器精度及精确平均时段未知，源A参考对照不等于全场V3认证。Noce从未参与参数选择。

{sensor[['case','reference_id','reference_m_s','visual_m_s','absolute_error_m_s','coverage']].to_markdown(index=False)}

Bodart：共同546节点网格、相同历史测试时段、forward_i条件参考。粒子共同有效区NCC/OpenPIV/Farneback EPE分别.044456/.052480/.228326m/s，共同覆盖43.383%；各自有效域覆盖和拒测全部报告。原NCC68.604%和1sOpenPIV69.769%已直接复算，新的共同网格不能与旧不同支持数值解释为单纯精度提升。透视主产品保持像素空间，平均水面高程只支持敏感性分析。

Liège：重新处理1375帧、1374区间、54.96s，原始2300点网格、IA20、搜索左18右5上18下5、corr.6..98；均值EPE={lie['mean_comparison']['epe']:.8f}m/s、覆盖{lie['mean_comparison']['coverage']:.3%}、EPE/参考平均速度={lie['mean_comparison']['relative_vector_error']:.3%}。DLT留出3.375533px仍失败，均值视觉参考B，不是仪器瞬时真值。v0.2的.013336m/s位于不同网格，见同支持回归文件，不能直接断言新法改善。

稀疏：{len(sparse)}个冻结实际任务，2种子、4保留率、4机制、6方法；真实V1产品仅标记视觉补全诊断。观察值、掩膜、目标、预测及错误保留；历史只用开发时段；双向时间插值为离线。几何/水体未知时不声称道路拓扑认证。

## 科学闸门与贡献

{pd.DataFrame(gates).to_markdown(index=False)}

{pd.read_csv(report/'scientific_novelty_evidence_v03.csv').to_markdown(index=False)}

正式生产白名单是范围及条件清单，本轮production_authorized=false。W-A候选视觉产品和固定合成基准可限定复用，黑名单覆盖原始失败几何、未验证短窗、透视SI及完整V3主张。正式方案NOT_AUTHORIZED，未启动全量处理。

## 实际新增及复算

{inc.to_markdown(index=False)}

独立程序不导入生产指标函数。局部检查数{result['checks']}；最终解压ZIP的清单、全部SHA及关键数值回执见validation/release_reverification.json。候选包保留成功/失败证据；若没有V2/V3合格城市产品，不生成误导的qualified-subset包。新增数据未正式公开DOI。Git提交及远端结果写入包外Git回执，防止哈希自引用。

复现：`.\\.venv-pilot\\Scripts\\python.exe run_pilot_v03.py --config configs/pilot_v03.yaml --stage all --download-budget-gb 5 --resume`；独立包验收：同入口`--verify-only`；缓存齐备后可追加`--offline --resume`。科学BLOCKED不会被工程退出0改为PASS。

最小补充证据及自主实验方案见unresolved_evidence_requirements.md；本轮到此停止无证据调参，不通过条件不进入正式物理生产。
'''
    (report/'pilot_v03_execution_report_zh.md').write_text(text,encoding='utf8')
    (OUT/'native_vectors/README.md').write_text('Complete native vectors are stored without duplication in velocity_fields/*/*/pairs.zarr or pairs.npz. They retain raw displacement, conditional velocity and rejection flags. The product catalog locates every actual array; this directory is an index, not a second estimate.\n',encoding='utf8')
    native=pd.read_csv(OUT/'metadata/product_catalog.csv').drop_duplicates(['source_id','video_id','method'])[['source_id','video_id','method','path','spatial_nodes','certification_level']].copy()
    native['path']=[str(Path(p).parent/('pairs.zarr' if s=='WASHTREET' else 'pairs.npz')).replace('\\','/') if s in ['WASHTREET','Liege'] else p.replace('_1s.npz','.npz') for p,s in zip(native.path,native.source_id)]
    table(OUT/'native_vectors/product_index.parquet',native)
if __name__=='__main__':generate()
