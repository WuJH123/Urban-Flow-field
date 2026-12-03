from .common import *
def write(name,text):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text.strip()+'\n',encoding='utf8',newline='\n')
def md(d,columns=None):
 if columns:d=d[columns]
 header='| '+' | '.join(d.columns)+' |\n| '+' | '.join(['---']*len(d.columns))+' |\n';return header+'\n'.join('| '+' | '.join(f'{v:.6g}' if isinstance(v,(float,np.floating)) else str(v) for v in row)+' |' for row in d.itertuples(index=False,name=None))
def run():
 s=pd.read_csv(OUT/'tables/predictive_value_summary.csv');v=s[(s.scope=='frozen_independent')&(s.method=='V2')].iloc[0];standard=s[(s.scope=='frozen_independent')&(s.method=='V1')].iloc[0];lab=s[(s.scope=='real_lab_holdout_noCE')&(s.method=='V2')].iloc[0];verification=json.loads((OUT/'validation/verification.json').read_text(encoding='utf8'));full=pd.read_csv(OUT/'tables/bfh_full_support.csv');primary=full[(full.alpha_case=='unit')&(full.anchor_s==0)&(full.method=='topology_fusion')&(full.stage=='full')];gain_min=primary.gain.min();gain_max=primary.gain.max();paired=pd.read_csv(OUT/'tables/paired_mobile_static_effects.csv');p=paired[(paired.method=='V2')&(paired.budget=='effective')&(paired.quality=='ideal')];effects=p.groupby(['history','kind']).moving_minus_fixed_gain.mean().unstack();grid=pd.read_csv(OUT/'tables/grid_robustness_paired_metrics.csv');grid=grid[grid.method=='V2'];age=pd.read_csv(OUT/'tables/observation_age_response.csv');age=age[(age.method=='V2')&(age.target_time_s==120)&(age.strategy=='moving')];e02=pd.read_csv(OUT/'tables/shared_bias_identifiability.csv')
 scientific='PREDICTIVE_CORE_NOT_SUPPORTED' if lab.negative_case_specificity==0 or v.rank_correlation<standard.rank_correlation else 'PREDICTIVE_VALUE_SUPPORTED_LIMITED'
 gates=[('G1','PASS_LIMITED','真实实验全预定支持','全部八布局/六留出/四转换完整汇总；BFH三HLSS完整2s稀疏目标；CE来源矛盾未唯一修复、尾部Q为条件假设','real_experiment_full_support.csv'),('G2','PASS_LIMITED','共享误差可辨识性','四受控条件确认全局偏移秩亏；经验先验和多片段不足以替代独立几何偏差锚点','shared_bias_identifiability.csv'),('G3','FAIL' if scientific=='PREDICTIVE_CORE_NOT_SUPPORTED' else 'PASS_LIMITED','可靠价值预测','无真值计算与独立排名已实现，但V2未超越V1且真实视觉参考负例识别不成立；不是调低阈值即可通过','predictive_value_summary.csv'),('G4','PASS_LIMITED','水力空间机制','几何预定义分层、路径和欧氏消融完成；未发现可外推的统一拓扑领先规律','hydraulic_topology_stratified_metrics.csv'),('G5','PASS_LIMITED','固定/移动优势转换','同一过程交叉背景误差、同预算对照、同位置同数量年龄干预完成；路径非实地车辆路线','paired_mobile_static_effects.csv'),('G6','PASS_LIMITED','冻结独立与网格稳健性','H10/H11新增过程含一个受控新障碍布局；H08/H09三网格实际配对重算；非跨真实城市','final_independent_validation.csv'),('G7','PASS_LIMITED','视觉前端依赖','NCC/Farneback/两级变形PIV同图像同位姿比较及Bodart外部固定裁剪；RAFT环境/权重不具备，不宣称测试','visual_frontend_comparison.csv')]
 dump(OUT/'reports/scientific_gate_report.json',dict(research_decision=scientific,mechanism_evidence='SUPPORTED_LIMITED',predictive_deployment_authorized=False,publication_readiness='NOT_READY_FOR_RELIABLE_PREDICTIVE_METHOD_CLAIMS',engineering_verified=verification['engineering_verified'],historical_v21_decision='MECHANISM_SUPPORTED preserved',gates=[dict(gate=g,status=st,task=t,reason=r,evidence='tables/'+f) for g,st,t,r,f in gates],not_new_dataset_release=True,no_score_based_acceptance=True))
 claims=[dict(claim='C1',status='SUPPORTED_LIMITED',statement='Source-supported laboratory information and actual-image losses have bounded physical evidence',evidence='real_experiment_full_support.csv;visual_frontend_comparison.csv'),dict(claim='C2',status='NOT_SUPPORTED_FOR_RELIABLE_ACCEPT_REJECT',statement='Truth-free rankings exist, but calibrated value and harmful-observation detection are unproven',evidence='predictive_value_summary.csv;observation_selection_regret.csv'),dict(claim='C3',status='SUPPORTED_LIMITED',statement='Background-error type and controlled observation age change fixed/mobile trade-offs; no universal rule',evidence='paired_mobile_static_effects.csv;observation_age_response.csv')];table(OUT/'reports/claim_whitelist.csv',claims);table(OUT/'reports/claim_blacklist.csv',[dict(claim=c,reason=r) for c,r in [('Reliable deployable observation-value prediction','Real-reference sign/calibration transfer fails; numerical class imbalance makes raw accuracy misleading'),('V2 predictor generally superior to V1','Independent V1 ranks better and has lower selection regret'),('True state and measurement bias fully identifiable','Design remains rank deficient without an independent bias anchor'),('Raw0.04s BFH rows are independent instantaneous velocities','Source PIV support2s; prespecified2s targets explicitly thinned'),('Missing forcing is measured zero','Zero/hold are bracketed conditional continuations'),('Actual vehicle-path or cross-city validation','Controlled map trajectories and modified obstacle in one geographic model'),('Source/estimated velocity is dense instrument truth','B visual references or C numerical controls; no new dense instrument measurements'),('No source coordinate uncertainty','CE array extent unresolved; include/exclude sensitivity retained')]])
 table(OUT/'reports/task_checklist.csv',[dict(stage=k,status=st,scope=sc) for k,st,sc in [('P00','PASS','Freeze v2.1 and independently audit original arrays'),('P01','PASS_LIMITED','Full prescribed laboratory support with explicit limits'),('P02','PASS_LIMITED','Controlled identifiability and signal retention'),('P03','FAIL','Implementation executed; reliable predictive-use scientific claim fails'),('P04','PASS_LIMITED','Predefined geometry-stratified ablations'),('P05','PASS_LIMITED','Crossed background types and age-only controls'),('P06','PASS_LIMITED','Two fresh histories and paired grid experiments'),('P07','PASS_LIMITED','Three existing image frontends and external synthetic crop'),('P08','PASS_LIMITED','Updated figures, evidence manuscript and local reproducible research bundle; no formal DOI')]])
 report=f'''# HydroFlow-CEUS v2.2：最后一轮聚焦补强实际执行报告

## 最终科研决策

**{scientific}；机制证据限定成立，可靠观测价值预测尚未成立。**

这不是又一个数据集版本。六组实验及前端对照已实际执行，保留失败结论，不启动全量数据生产、不为了正增益继续无边界调参。本轮目标1、3获得限定支持；目标2完成方法、预测、选择和独立评价，但没有达到可靠收拒观测的科学目标。不能据此宣布CEUS预测型方法论文已达到投稿要求，也不给出人为9分。

## 1. 真实实验全支持验证

“全支持”指全部预先约定、源参考实际可用的统计支持，不是全城市任意时空位置的仪器真值。Liège完整汇总八方法、六留出和四种速度转换，逐数组复算。HDF轴向按源资料和几何建立，不按最低速度误差选择。

CE的260×188数组仍不含可唯一解释的坐标向量；1cm间距及0.2m起点隐含范围与说明图2.7m端点矛盾。该问题没有被虚假“修复”。同时发布包含CE和排除CE、排除CO开发布局的结果。源Fudaa rapport实际读取到20px对应0.02m interrogation支持；已有0.04m中心分离足以隔开这些已核验窗口，但并不代表每个历史视点都有完整独立标定。

BFH三个HLSS工况扩展到完整可用速度期。原始0.04s行是重叠的2s平均；本轮沿用每50条源行的2s预定目标，原始/目标首末时间和末端间隔另存velocity_source_coverage.csv。全部目标均有模型输出，没有用插值制造缺失参考速度。入流低于仪器范围的首尾仍缺测：主零入流延续依据论文无基流描述，但仍属条件假设；末值延续作为对照，不能称测得零入流。

单位转换、零时间锚偏移下，全时段双测点分别计算的拓扑更新改善范围 **{gain_min*100:.3f}%–{gain_max*100:.3f}%**，包含因果/离线及两种尾段假设，不是所有相位或转换都同样改善。完整涨水、峰值、退水和全时段表均发布。新模型的h/Q也与实际仪器表逐量比较并归一化；这只验证背景，不能称速度更新改善h/Q。标量PRS/PLS速度仍为B级视觉参考，不是密集二维仪器真值。

## 2. 共享误差与真实信号的可辨识性

四种受控实验分别设置无状态偏差/有测量共享偏差、有状态偏差/无共享误差、两者共存、空间非均匀状态及四片段重复。状态增量模板来自源视觉均值与模型之差，被作为已知控制量注入；不把该差直接当独立仪器测得的真实水动力误差。

单片段矩阵秩60、参数61；四片段秩63、参数64。公共状态偏移与共享测量偏移存在结构性混淆，增加向量或重复片段不能自动消除。无共享项可保留状态信号却也泄漏测量偏差；自由共享项可过滤测量误差却依赖先验。H04经验共享方差不是独立几何标定。本轮没有虚构新的几何误差先验或独立传感器锚点，故不能宣称两类偏差已完全识别。

## 3. 无测试真值的观测价值预测与真实失败

实现V0覆盖价值、V1标准可靠性价值、V2水力拓扑/时间积分/共享误差和二阶矩风险。背景协方差来自实际参数模拟集合及收缩；观测误差只用H04开发残差和明确工作先验。预测接口不接受测试参考速度、测试误差或参考湿域，观测误差类别也不作为输入。参数冻结后才生成H10/H11，保留环境和网格支持修正的版本记录，没有按独立结果改权重或阈值。

预测量是加权分量均方误差降低量，单位m²/s²；实现价值也用同一损失。EPE和EPE改善单列，不把二者混为一谈。负预测值选择保持背景；选择评价包含接纳率、错误拒绝、错误接纳、oracle regret及固定V1更新器下的评分器迁移对照。没有用参考最优策略进行实际选择。

| 评价范围 | V2秩相关 | V1秩相关/基线 | 重要限制 |
|---|---:|---:|---|
| 两个冻结后新增数值过程 | {v.rank_correlation:.6f} | {standard.rank_correlation:.6f} | V2不是较优评分器 |
| 六个真实实验融合留出布局，排除CO及CE | {lab.rank_correlation:.6f} | 见完整表 | 校准和负例识别不能支持安全收拒 |

新增数值过程V2原始正负准确率{v.sign_accuracy*100:.3f}%，但其中实际正收益比例为{v.actual_positive_fraction*100:.3f}%，全部接纳基线准确率同样高达{v.always_use_accuracy*100:.3f}%；平衡准确率仅{v.balanced_sign_accuracy:.6f}，负例特异度{v.negative_case_specificity:.3f}。因此高原始准确率不是可靠预测证据。

真实实验留出且排除CE后，V2平衡准确率{lab.balanced_sign_accuracy:.3f}，负例特异度{lab.negative_case_specificity:.3f}；约{lab.false_accept_fraction*100:.2f}%已接纳设计的实现点估计不为正。**这个比例不是现场物理危害概率**：设计包含同一场景的转换敏感性，视觉参考本身误差未知，微小正负差异不能当作显著物理效果。它说明当前模型尚不能证明其跨域价值校准和安全使用能力。不能仅凭数值场排序较好就升级部署主张。

计算量有限的核心创新检验已经得到否定/限定结果：风险公式和真值隔离可以实现，但二阶矩、表面代表性和共享偏差先验不够可靠，不能自动得到可靠价值预测。继续优化已暴露结果会破坏本轮最终验证的意义。

## 4. 分离移动与固定优势转换的因素

H06–H09分别交叉幅值、延时和粗糙度三类真实运行的背景，而不是将一个过程与一种背景误差绑定。固定、移动、多路径在同样预定输入和目标上比较。有效预算使用三策略共同可用的匹配数量，目标为120；尝试预算固定120个尝试，拒测成为成本。实际数量和尝试次数逐项保留。

下表为V2、理想受控观测、有效预算下跨预定重访条件的移动减固定平均增益（不是独立事件显著性检验）：

{md((effects*100).reset_index())}

单位为百分点。同一过程换背景误差，符号也会改变，因此不能把原H08/H09反转归因于洪水波形本身。另有固定空间位置、数量和理想质量，只移动测量时间到目标之前0、8、24s的年龄控制；所有观测在目标前可用。该对照是因果的数值机制实验，不是声称车辆能够在这些时空位置真实行驶。完整数据见observation_age_response.csv。主空间重建本身仍为离线，不能把该表的因果性扩展到整条主算法。

年龄效应并不统一单调：t=120s的移动支持上，H08的V2增益由约31.81%上升至40.94%，H09则由约32.26%下降至19.25%。普通V1也出现同方向差异，不能只归因于共享偏差修正。age_response_decomposition.csv将实际MSE收益精确拆成“与当前所需修正的对齐交叉项减更新能量”，用于检验旧时段残差信号与当前背景偏差的互补性；该诊断读取参考，只能事后解释，绝不输入部署决策。不能把较老观测机械判为低价值，也不能仅凭这两个受控过程宣称一般水动力因果规律。

建筑/水力图分层按几何路径比值1.25、1.75预先定义，比较欧氏、直视阻隔、路径和联合可靠性传播。公开的水力可达面积、有效距离、连通分量覆盖、协方差有效秩和局部内切直径均有明确含义；不再把图节点度叫实际路口密度，也不再将特定多边形面积亏缺叫城市建筑覆盖率。局部结果存在异质性，未获得“阻隔越强拓扑一定越好”的统一规律。

## 5. 独立过程、参考网格与视觉前端

H10长退水和H11双峰/受控新障碍布局是在初始方法冻结后生成的两个独立边界过程。H11只是同一地理背景中的受控几何干预，不是第二真实城市。Phi75虽有速度表，但未独立核验储水几何，本轮保持该扩展BLOCKED，未套用其他配置冒充独立真实实验。

H08、H09分别在1033、3847及约8701单元的实际网格上重新模拟参考/背景并配对融合。目标坐标、粗网格规划支持、面积时间权重和观测日程跨网格一致，只有各网格的模型值改变。该组粗糙度误差、24s重访、理想观测条件下，V2移动策略在两过程的三个网格均优于固定，但绝对EPE仍明显变动。不能据此证明所有误差类型、所有重访条件或实地速度精度都网格稳健。质量平衡、负深修正日志及最大速度单列numerical_model_diagnostics.csv。

视觉前端在相同图像、相同自动位姿下比较NCC、Farneback及实际两级变形PIV，并保存已知2px/1px平移的方向测试。H06选45s、H07选80s依据已知入流过程，不按最低误差选段；原15s近静初始控制被保留，避免将相同初始影像当独立有效证据。部分估计位姿结果的误差仍达1–4m/s，更换前端未自动解决投影/相机误差。

Bodart实际固定512×512裁剪、帧0→1的共同58点上，forward条件参考的NCC/PIV/Farneback EPE约0.06424/0.06593/0.71635m/s；完整next/center时间定义敏感性同时保留。不能称全视频精度复现。RAFT未具备torch环境和已核验权重许可，标记NOT_APPLICABLE，不虚构运行。

## 6. 独立复算、历史保护与交付

独立程序直接读取实际预测、参考和权重，复算源全时段、主价值损失、排名、PIV公共支持和设计矩阵秩。真值隔离和矩阵加速等价性另用独立测试验证。它没有独立重新实现整个价值预测器，更不构成仪器精度认证。验算记录见validation/verification.json；历史保护清单内的v2.1文件重新计算SHA-256（运行日志、缓存和旧解压副本除外），原稿、负结果、源数据和历史闸门未覆盖。

本地根目录为E:\\城市流量场重建\\ceus_v22。十二张指定核心表均已生成，带实际数组路径或明确推导关系；七张英文图输出PNG、SVG、PDF。研究证据包用于复算本轮实验，不作为新的速度数据集版本，也未创建公开DOI。

```powershell
Set-Location "E:\\城市流量场重建"
.\\.venv-city-v11\\Scripts\\python.exe run_ceus_v22.py --stage all --offline --resume
.\\.venv-city-v11\\Scripts\\python.exe run_ceus_v22.py --verify-only
```

## 7. 最终主张和停止结论

允许：真实源参考的完整统计支持；共享误差/真实信号的不可辨识性；背景误差和时间因素对策略排序的受控影响；不使用测试真值的条件性排名。禁止：可靠部署级收拒观测、普遍优于V1、跨真实城市泛化、实地行车记录仪速度精度、密集仪器真值、统一临界误差或重访阈值。

**这轮应结束综合软件补强。** 若继续追求可靠部署决策，缺少的是可验证的共享测量偏差锚点、代表性误差证据及背景/观测二阶矩校准，不是更多同类参数组合。若不补这些信息，应将论文定位限制为诊断/机制研究；是否足以支撑CEUS创新仍需作者审查，而非宣称9.2分或自动投稿通过。代码、包大小、实际Git提交和推送状态在独立记录中给出。
'''
 write('reports/CEUS_v22_final_execution_report_zh.md',report);write('reports/publication_readiness_zh.md',report[report.index('## 7.'):]);write('reports/predictive_value_verdict_zh.md',report[report.index('## 3.'):report.index('## 4.')]);write('reports/full_support_report_zh.md',report[report.index('## 1.'):report.index('## 2.')]);write('reports/identifiability_report_zh.md',report[report.index('## 2.'):report.index('## 3.')]);write('reports/spatial_mechanism_report_zh.md',report[report.index('## 4.'):report.index('## 6.')])
 write('README.md',f'''# HydroFlow-CEUS v2.2 — focused final research strengthening

Scientific decision: **{scientific}**. This is a research experiment bundle, not a new dataset version or certified deployment product. The no-truth predictor is executable, but reliable observation acceptance and rejection are not established. Negative results and earlier versions remain intact.

See reports/CEUS_v22_final_execution_report_zh.md, reports/scientific_gate_report.json and manuscript/CEUS_v22_manuscript.md. Numeric readback from the repository: `.venv-city-v11/Scripts/python.exe run_ceus_v22.py --verify-only`. Complete raw reruns require frozen historical inputs, both existing Python environments and DOI-referenced sources. Isolated package readback needs numpy, pandas and scipy: `python readback.py .`.

Prediction is conditional on acquired observations and known quality metadata, before assimilation; it does not forecast unknown future image quality, certify vehicle accessibility or use test truth. Main reconstructions are offline; the age-only control and BFH causal modes are labelled separately. See metadata/measurement_support_scope.json.
''')
 write('LICENSE_AND_ATTRIBUTION.md', (OLD/'LICENSE_AND_ATTRIBUTION.md').read_text(encoding='utf8')+'\n\nThis v2.2 bundle is focused scientific evidence. New controlled simulations and altered obstacles are not observations of a historical flood. Source rights remain source-specific. No new blanket owner-approved code/data license or data DOI is invented. Archive licensing confirmation remains an author task.\n')
 write('manuscript/CEUS_v22_manuscript.md',manuscript(v,standard,lab,gain_min,gain_max,effects,age,verification))
 write('manuscript/figure_captions.md',captions())
 dump(OUT/'metadata/evidence_inventory.json',dict(required_tables={name:dict(path='tables/'+name,exists=(OUT/'tables'/name).exists(),rows=len(pd.read_csv(OUT/'tables'/name))) for name in ['real_experiment_full_support.csv','surface_conversion_robustness.csv','shared_bias_identifiability.csv','signal_retention_metrics.csv','predictive_observation_value.csv','observation_value_calibration.csv','observation_selection_regret.csv','hydraulic_topology_stratified_metrics.csv','mobile_static_factorial_comparison.csv','observation_age_response.csv','grid_robustness_paired_metrics.csv','final_independent_validation.csv']},not_a_pass_certificate=True))

def captions():
 return '''# Figure captions

Figure1. Evidence chain and claim boundaries. Full source support, post-acquisition truth-free prediction and spatial mechanism tests are separate. Successful computation does not imply validated predictive use.

Figure2. Source experimental support. CO and CE show paper-coordinate visual means and input points. CE extent remains unresolved. BFH velocity periods extend beyond measured inflow support; missing tails are bracketed with conditional continuations, never represented as measured zero.

Figure3. Experimental robustness. Left: all seven/six fusion-held-out layouts, spatial-block task, four conversion scenarios, with and without CE. Right: source-valid2s local speed targets over their complete periods, both conditional forcing tails and causal/offline estimates, unit mapping and centre-anchor hypothesis. Complete stage/conversion/anchor results remain in tables. Visual velocity references are not independent dense instrument truth.

Figure4. Information loss and confounding. Signal retention is the projection of recovered increments onto a known imposed control template. The state and shared-bias design is rank deficient. Frontend errors use the same estimated pose and actual decoded images, on common finite reference support. These generated-image tests do not certify field dashcam accuracy.

Figure5. Predictive value. Predicted and realized component-MSE reductions are compared in matching units. CO development and unresolved CE are excluded from the primary real-reference display. The two new numerical histories contain few negative outcomes; high raw sign accuracy is therefore not evidence of a safe rejection policy. Three scorers and balanced metrics show that V2 does not establish superiority or calibrated cross-domain acceptance. Each point is a design, not an independent event.

Figure6. Strategy trade-offs. Left: V2 ideal controls at matched retained budgets, averaged descriptively over prespecified revisits, crossed by background-error type within each history. Right: same selected locations/count/quality, source time shifted0/8/24s before target t=120s; this isolates age under a causal numerical counterfactual, not a feasible vehicle path. Sign changes must not be assigned to hydrograph shape alone.

Figure7. Independent and mesh checks. Reference and background models at three actual meshes are remapped to the same coarse-background geographic targets, weights and measurement schedule. The illustrated ideal-control roughness-error case does not establish robustness of all observation types or field physics. Regret is relative to the best evaluated candidate plus a background option, used only for evaluation. Comparisons across scorers with different update engines are complemented by a separately labelled fixed-V1-engine transfer ablation.
'''

def manuscript(v,standard,lab,gmin,gmax,effects,age,verification):
 return f'''# When is mobile visual sensing informative for urban flood flow reconstruction? A geospatial framework for observation value and information loss

Evidence-based research draft for Computers, Environment and Urban Systems. The tested framework supports bounded mechanisms; reliable predictive observation acceptance is not established. Author details and final archival licensing remain to be completed by the research authors.

## Abstract

Mobile visual sensing offers geographically selective information about urban flood flows, but observation coverage does not determine reconstruction value. We investigate this gap through complete source-supported laboratory comparisons, controlled measurement-bias experiments, truth-free value prediction and crossed sensing strategies. Eight laboratory layouts and three unsteady storage configurations provide visual velocity references, with instrument depth/discharge checks treated separately. We retain uncertain coordinate extents, source averaging support, missing forcing tails and surface/depth conversion as explicit sensitivity conditions. A low-rank ensemble framework predicts weighted mean-square error reduction without held-out velocities or reference wetness. In two new numerical histories, its V2 scorer achieves rank correlation {v.rank_correlation:.3f}, compared with {standard.rank_correlation:.3f} for a standard reliability scorer. However, source visual-reference transfer remains weak: excluding development and unresolved-coordinate layouts gives correlation {lab.rank_correlation:.3f}, and reliable identification of detrimental updates is not established. Crossed background-error experiments and same-location observation-age interventions show why fixed/mobile rankings cannot be attributed to hydrograph shape alone. Three paired meshes preserve one controlled strategy ordering while changing absolute errors. The evidence supports a geospatial diagnostic framework, but not a calibrated deployment policy or operational mobile flood-velocity accuracy.

Keywords: urban flood sensing; observation value; asynchronous support; hydraulic connectivity; shared measurement bias; independent validation.

## 1. Introduction

The practical question in urban flood monitoring is not simply how many velocity vectors a camera produces. Information must constrain the locations and times relevant to an inference task. Fixed cameras repeatedly observe limited corridors, whereas mobile cameras can extend coverage while revisiting each location less often. Buildings alter hydraulic connectivity, and camera motion or uncertain water geometry can introduce video-wide biases. More observations can therefore increase coverage without reducing uncertainty or error.

Several component ideas are established. Gaussian-process sensor placement provides mature information-value theory (Krause, Singh and Guestrin,2008). Flood assimilation must account for observation and representation errors (Waller et al.,2018; DOI10.5194/hess-22-3983-2018). Observation location, timing and frequency affect flood-extent assimilation (Dasgupta et al.,2021; DOI10.1029/2020WR028238), and physical barriers should alter spatial dependencies (Bakka et al.,2019; DOI10.1016/j.spasta.2019.01.002). State-dependent sampling can also distort inference (Diggle et al.,2010; DOI10.1111/j.1467-9876.2009.00701.x). None of these principles alone establishes the value of an uncertain asynchronous urban velocity observation.

Hou et al.(2025; DOI10.1016/j.compenvurbsys.2025.102288) compare population coverage by mobile and static urban sensing. Franchi et al.(2026; DOI10.1038/s41467-026-75938-1) study flood detection from dashboard imagery. Coverage and flood detection differ from quantitative water-surface velocity inference. This distinction motivates linking physical support, measurement error and state reconstruction, rather than rebranding existing sensing or Gaussian-process theory as new.

Earlier experiments established conditional information value but nearly zero actual-image fusion gains. The present work is a final focused strengthening rather than another dataset version. It asks whether experimental conclusions survive complete support, whether a truth-free value model transfers to independent cases, and which spatial/temporal mechanisms change fixed/mobile advantages. Failure to validate predictive use is retained as a result.

## 2. Data and experimental evidence

### 2.1 Laboratory urban layouts

Li et al.(2022; DOI10.1038/s41597-022-01282-w; dataset10.5281/zenodo.5254164) provide eight urban layouts with mean visual velocities and depth/discharge observations. We use the actual HDF5 arrays and source processing documentation. Paper-coordinate axes are distinguished from the swapped Fudaa coordinates. The source CE array has260×188 entries; its documented1cm spacing and0.2m origin conflict with the stated terminal x coordinate. The array contains no coordinate vectors resolving that conflict. We therefore retain CE diagnostics and report both inclusion and exclusion, without choosing an axis or origin by minimum velocity error.

Source visual fields are means from separate views and are not synchronous instantaneous2D truth. Source zeros have ambiguous missing-value semantics and are excluded from the velocity reference. Local source rapports confirm20pixel interrogation support corresponding to0.02m. The existing0.04m observation/target separation protects the verified supports, but is not proof that every uninspected historical view has independent geometric certification.

All eight reconstruction methods, six holdout designs and four surface-conversion scenarios are retained. CO is a fusion development layout; other layouts have earlier hydraulic exposure. Excluding CO leaves seven fusion holdouts, and additionally excluding CE gives six less coordinate-ambiguous cases. Neither group is described as a completely new hydraulic blind dataset.

### 2.2 Unsteady laboratory speed support

The BFHGO3 source (Mejía-Morales et al.,2023; DOI10.1029/2022WR032984; dataset10.57745/BFHGO3) provides local PRS/PLS PIV speeds for HLSS conditions. Three actual storage configurations are used. Other hydrographs without corresponding velocity measurements remain depth/discharge evidence, not invented speed sequences.

The source speed uses2s/50image averaging. Rows spaced0.04s are strongly overlapping, so evaluation uses every50th actual valid row as a prespecified2s target. Source/retained first and last times are explicitly tabulated; these are not independent instantaneous25Hz measurements. Unknown time anchoring is tested at−1,0,+1s. Causal availability is conservatively source time+2s.

Recorded inflow terminates before some velocity references. Source descriptions indicate no base flow, while low-discharge tails are below instrument support. We simulate from the explicit thin initial layer through the complete speed period under zero-after-record and held-endpoint continuations. Both are hypotheses, not measured forcing. All retained velocity targets are inside model support, and no reference velocity is zero-filled or interpolated across missing observations. Full, rising, peak and recession scores are reported per location. Independent measured depths and outlet flows are also compared with the background on their valid supports; velocity reconstruction is not claimed to improve them.

### 2.3 Surface representation and geographic numerical controls

Surface and depth-average quantities differ in urban flows (Li et al.,2024; DOI10.1029/2023WR035149). We preserve unit mapping, an external straight-profile median1.1057347 and empirical percentile alternatives from dataset10.57745/IEQVN6. These are conditional assumptions, not universal conversions calibrated on target velocities. Percentages normalized by a characteristic velocity are not interpreted as percentages of every local speed.

H06–H09 are exposed geographically constrained numerical histories. Their backgrounds are crossed by amplitude, lag and roughness errors instead of binding each history to one error type. H10 long recession and H11 double pulse are generated after an initial method freeze; H11 includes a predetermined artificial obstacle in the same geographic model. It is a controlled geometry intervention, not a second real city or a reconstruction of a historical flood event. Two environment/grid bookkeeping amendments are documented without changing the learned value parameters or using independent losses for tuning.

Three actual meshes, approximately1,033,3,847 and8,701cells, are used for paired H08/H09 experiments. Common geographic positions, coarse planning support, area/time weights and observation schedules are fixed across meshes. Model interpolation rejects links through solid polygons. Mesh sensitivity is not treated as calibrated real-world uncertainty.

## 3. Methodology

### 3.1 Spatiotemporal observation support

The observation operator integrates a piecewise-linear model trajectory over the actual measurement interval, splitting at every model output. Input locations, timestamps, acquired image quality and static/background geometry are observable inputs. True wetness, held-out velocities and realized observation errors are excluded from the prediction interface. Known numerical state fields are used to generate controlled observations outside that interface, then retained only for evaluation.

City targets are selected static geographic model locations, weighted by native coarse-cell area and endpoint-corrected time quadrature. Planning wetness comes from the background. A dry numerical cell has a model velocity convention of zero; that is not an observed zero water velocity. The primary support is fixed by the background, and limitations of this conditional state loss are explicit. Steady laboratory computations use a logical constant-support coordinate, not invented1s physical measurements.

### 3.2 Observation uncertainty and shared error

H04 development residuals provide component biases, correlation-stratified working variances and video-shared variability. They are not certified field error distributions. External source visual measurements use a declared working uncertainty inherited from development, with unresolved absolute reference accuracy. Background ensembles use actual parameter simulations; low-rank anomalies are supplemented by a shrinkage spatial covariance.

The model y=H(b+delta)+Z beta+epsilon can confound a spatially coherent state increment with a shared measurement bias. Four controlled cases isolate measurement bias, state error, both, and nonuniform multi-clip signals. State templates and imposed nuisance terms are known controls, not newly measured instrument truth. We inspect design rank and posterior state/nuisance correlation and compare no-shared, free-shared, historical-prior and joint-clip estimates. An empirical historical prior is not relabelled as a new independent geometric calibration.

### 3.3 Hydraulic residual propagation

Solid-aware graph edges remain inside the experimental fluid polygon. A normalized resolvent of I+ell²L gives a positive-definite working covariance. Separate comparisons use Euclidean propagation, direct-line barrier constraints, hydraulic paths and joint reliability/topology. Geometry-only strata use nearest hydraulic/Euclidean distance ratios fixed before evaluation, with cut points1.25 and1.75 and an unreachable class.

Physical descriptors include hydraulic reachable reference-grid area, effective observation distance, component coverage, covariance effective rank and local fluid-inscribed diameter. They do not represent vehicle accessibility, road intersection density or surveyed city-wide building coverage. A local advantage is tested in those predefined strata rather than selected after inspecting where a method wins.

### 3.4 Predictive observation value

V0 represents coverage value; V1 is a standard diagonal-reliability comparator; V2 adds hydraulic covariance, interval support, shared errors and a second-moment risk sensitivity. In an unbiased independent linear setting, expected target error reduction is the weighted trace difference between prior and posterior covariance. This classical nonnegative quantity is not a new theory and cannot alone explain detrimental actual updates.

For a fixed update K, analysis error is (I−KH)e_b+K e_o. Nonzero means and cross-moments contribute to the full second moment. We use a declared working correlation sensitivity rho in−0.5,0,+0.5 and historical shared-bias uncertainty, reporting conservative value bounds rather than a calibrated probability interval. Low-rank background/observation cross-covariances avoid dense whole-field covariance matrices. An exact trace identity accelerates computation and is checked against the full matrix expression.

Predicted and realized values share the weighted component-MSE loss in m²/s². EPE and relative EPE gain are separate quantities. A positive lower predicted value permits updating; otherwise the action is background retention. This is conditional post-acquisition evaluation before assimilation. It does not predict unknown future image quality or certify an advance vehicle route. The main event reconstruction is offline; causal BFH and age-only experiments are labelled separately.

### 3.5 Selection and matched budgets

Fixed, moving and multipath candidates are compared on common targets. A retained-vector experiment matches the minimum feasible count across strategies, with120 as the requested budget. A separate120-attempt experiment allows visibility, background wetness and quality rejection to reduce the usable count. Potential repeated measurements have distinct time supports and are not counted as independent geometric area.

Each candidate's expected value is computed without target truth; realized losses are then used only to evaluate ranking, calibration, false acceptance/rejection and regret. The oracle includes background retention but is never an inference input. Different scorers also use different update structures, so end-to-end selection results are complemented by a fixed-V1-engine scorer-transfer ablation. This distinction avoids attributing a better update engine to a better value predictor.

### 3.6 Mechanism and independent checks

Background amplitude, delay and roughness are crossed within each exposed history. A separate age-only counterfactual fixes locations, quantity and ideal quality while moving measurement support0,8,24s before target times80,120,160s. Observations are available before each target and future measurements are excluded. The age-only spatial intervention is not asserted to be a physically feasible vehicle trajectory.

H10/H11 provide new process-level checks after the initial freeze. H08/H09 are separately re-evaluated across three meshes with identical targets and schedules. Numerical mass balance, recorded minimum depths and high speeds are retained. A potential extra public Phi75 holdout is not used because its storage geometry was not independently established; another configuration is not substituted for it.

Actual rendered-image frontends compare NCC, Farneback and two-pass deformation PIV on the same frames and estimated camera poses. Known2px/1px translation verifies axis conventions. Representative H06/H07 phases follow the known forcing schedule, while identical early controls are retained as controls rather than independent dynamic evidence. A fixed Bodart particle crop adds an external synthetic comparison under forward/next/centre reference-time hypotheses. No method is trained, no new annotation is produced and no unrun RAFT result is asserted.

## 4. Results

### 4.1 Experimental evidence of velocity information value

Complete tables retain all layout/task/conversion combinations rather than the best case. Source CE ambiguity does not disappear under velocity fitting; inclusion/exclusion changes the appropriate scope. Source rapports provide a direct physical window check for available views. Full-support BFH unit-mapping, centre-anchor comparisons range from{gmin*100:.2f}% to{gmax*100:.2f}% improvement over background across locations, modes and continuation hypotheses. These are full-period local visual-reference results, not universal improvements in every stage or a dense instantaneous validation.

The continuation alternatives change results, especially in the recession. They demonstrate that measured forcing support must be distinguished from an assumed tail even when all speed targets can be modeled. Conversion and time-anchor sensitivities remain material. Independent depth/discharge checks describe background quality but do not establish that velocity corrections improve conservation, depth or flow rate.

### 4.2 Information loss and shared-signal confusion

Single-clip state/bias designs have rank60 for61parameters. Repeating four clips gives rank63 for64parameters, preserving a global offset ambiguity. More vectors therefore do not guarantee more independently identifiable state information. Shared models can suppress imposed measurement bias, while a no-shared model can better retain some imposed state increments. Neither observation count nor a prior-driven posterior estimate proves that the two causes were identified by data.

Different image frontends change common-support errors, but estimated-pose errors in representative dynamic clips remain of order1–4m/s in some cases. This result cannot be explained solely by the choice of NCC. On the fixed external Bodart crop and forward reference hypothesis, common58-point NCC/PIV/Farneback EPE is approximately0.06424/0.06593/0.71635m/s. The other time hypotheses are preserved. The crop is not a reproduction of whole-video published accuracy, and its dense finite Farneback output is not evidence of accuracy.

### 4.3 Predicting useful and detrimental observations

The no-truth computational pathway is executable and auditable. In the new numerical histories V2 rank correlation is{v.rank_correlation:.6f}, but standard V1 reaches{standard.rank_correlation:.6f}. Ranking exists within this numerical setting without establishing a distinctive V2 advantage or magnitude calibration.

The new-history raw sign accuracy is{v.sign_accuracy*100:.3f}%, while an always-use action already reaches{v.always_use_accuracy*100:.3f}% because positive realized values dominate. Balanced accuracy is{v.balanced_sign_accuracy:.6f}; negative-case specificity is{v.negative_case_specificity:.3f}. Thus a seemingly strong accuracy is mostly a class-prevalence result. The model does not demonstrate safe identification of detrimental observations.

Transfer to six real-reference fusion-held-out layouts, after excluding CO and CE, gives rank correlation{lab.rank_correlation:.6f}. Its balanced sign accuracy is{lab.balanced_sign_accuracy:.3f}, and{lab.false_accept_fraction*100:.2f}% of accepted design point estimates are nonpositive. This frequency is not a probability of physical harm: conversion scenarios are dependent and source measurement uncertainty is unknown. It is evidence that the proposed expected-value model is not sufficiently calibrated to substantiate a reliable cross-domain acceptance claim.

Selection regret and fixed-engine transfer tables preserve the distinction between a scorer and a fusion engine. Oracle utility is an evaluation bound over tested candidates, not a deployment decision rule or certified theoretical optimum. V2's end-to-end utility cannot be assigned solely to better observation-value prediction when its update structure differs from V1.

### 4.4 Urban topology and fixed/mobile trade-offs

Within-history crossing shows that changing background-error type changes the moving-minus-fixed sign. Original history-level reversals are consequently confounded if each history retains only its original background. Hydraulic geometry, placement, background wet support and error structure jointly determine which residuals can be corrected.

Predefined geometry strata also produce heterogeneous propagation results. The analysis does not support the universal rule that a larger hydraulic/Euclidean distance ratio always makes the topology method superior. The relevant descriptors describe fluid connectivity and sampled information gaps; they do not imply a validated city traffic or safe-access network.

The age-only counterfactual removes changing point locations and count. Its phase-dependent curves show how measuring the same support earlier alters inference, while the background, geometry and quality model remain fixed. These causal interventions are narrower than the offline main reconstruction. A relationship between age diagnostics and offline gain is not presented as proof that the main method is a causal flood forecast.

Age is not uniformly detrimental in these controls. At target120s the selected H08 moving-support V2 gain rises from about31.81% to40.94% across0–24s age, whereas H09 falls from32.26% to19.25%. V1 has the same qualitative contrast, so shared-bias correction alone does not explain it. A separately stored post-evaluation identity expresses realized MSE reduction as the alignment cross-term with the required current correction minus update energy. It links these outcomes to time-varying background residuals without turning a reference-derived diagnostic into an operational feature or claiming a universal flood-dynamics law.

### 4.5 Independent validation and numerical robustness

H10/H11 introduce distinct boundary evolution, with a controlled obstacle modification in H11. They do not establish cross-real-city generalization. Their predicted-value scores and realized targets are retained regardless of sign, with model parameter hashes frozen before generation. Environment preprocessing and fixed-grid support amendments are recorded rather than hidden.

In the selected roughness-error,24s-revisit ideal-control experiment, V2's moving strategy is better than fixed at all three tested meshes for both H08 and H09. Absolute EPE nevertheless changes substantially. Ranking stability in this narrow condition is more defensible than absolute mesh-independent velocity precision, but does not extend automatically to every error type, revisit or actual image observation.

Separate readback code recalculates actual array losses, ranks, source scalar supports, common masks and design ranks. Algebra and truth-column interventions check the value implementation separately. This is reproducible computational evidence, not independent implementation of the entire forecaster or a physical measurement certificate. All files in the frozen historical protection manifest are rehashed without changes.

## 5. Discussion and conclusions

The experiments close several evidential gaps while leaving the central predictive-use claim unsupported. Complete source support makes the laboratory conclusions easier to interpret, but cannot create missing forcing observations or uniquely resolve absent coordinate metadata. A declared bracket or excluded ambiguous layout is scientifically preferable to a favourable fitted interpretation.

Identifiability is a second limitation. A common state offset and a common measurement bias can be observationally equivalent. Historical priors choose an allocation between them; they do not necessarily reveal which is physically correct. More images or vectors will not resolve that ambiguity without complementary constraints. An independently auditable bias anchor and representative background/observation second moments are more relevant than additional uncontrolled parameter combinations.

The value framework illustrates a third limitation: truth-free calculation is necessary but insufficient for useful prediction. Classical positive expected covariance reduction assumes an adequate error model. Risk sensitivity can broaden that model, yet a high numerical ranking or raw classification accuracy does not demonstrate calibration or safe rejection. The observed transfer failure prevents a reliable deployment claim, even though selected end-to-end numerical reconstructions improve substantially.

Spatial and temporal mechanisms remain informative within their scope. Fixed/mobile comparisons require the same budget and target, and should separate hydrograph evolution from background-error type. Controlled same-support age interventions and solid-aware geometry tests offer that separation without claiming real vehicle behavior. A stable paired-grid ranking in one condition is also a useful bounded result rather than an assertion of universally accurate flood velocities.

This final focused round therefore supports an auditable diagnostic/mechanism study, not an automatically submission-ready predictive method. Further algorithm tuning on exposed cases would not supply the missing physical information. If reliable deployed observation use is retained as the scientific claim, corresponding bias and uncertainty calibration evidence is required. Otherwise the manuscript must explicitly limit itself to conditional observation value and information-loss mechanisms, with its CEUS novelty assessed on that narrower contribution.

## Data, code and disclosure

This is a research-evidence bundle, not a new dataset version. Published sources retain their DOI versions and licenses. Source visual velocities are B references; geographic hydraulic and rendered controls are C references. Independent depth/discharge observations do not become dense instantaneous velocity truth. Actual predictions, observation support and evaluation targets are included for isolated numerical readback. Full raw regeneration requires registered source inputs and the existing software environments. No data DOI or owner-approved blanket release license is fabricated.

AI assistance was used for code and manuscript preparation. The experiments were executed and their stored arrays checked separately; responsibility for scientific interpretation, authorship, source rights and final submission remains with the research authors. No new human trajectory annotation or unperformed field experiment is claimed. References are provided in references.bib; figure captions and source tables accompany all seven figures.
'''
if __name__=='__main__':run()
