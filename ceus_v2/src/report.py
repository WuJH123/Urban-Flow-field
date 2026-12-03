from .common import *
import shutil

def run():
    from .verify_science import run as verify
    acceptance=verify();f=pd.read_csv(OUT/'tables/fusion_metrics.csv');t=pd.read_csv(OUT/'tables/tweed_survey_metrics.csv');b=pd.read_csv(OUT/'tables/bfh_model_metrics.csv');l=pd.read_csv(OUT/'tables/liege_selected_holdout_metrics.csv');a=pd.read_csv(OUT/'tables/mobile_capacity_metrics.csv');bd=pd.read_csv(OUT/'tables/bodart_common_support_metrics.csv');profile=json.loads((OUT/'validation/surface_depth_relation.json').read_text(encoding='utf8'));sens=pd.read_csv(OUT/'tables/physical_numerical_sensitivity.csv')
    image=f[(f.mechanism=='ALL')&(f.method=='topology_fusion')];cap=a[(a.variant=='BASE')&(a.method=='topology_fusion')];lh=l[(l.split=='layout_holdout')&(l.unit=='m')].absolute_error.mean();lq=l[(l.split=='layout_holdout')&(l.unit=='m3/s')].absolute_error.mean();bf=b[b.unit=='m'].groupby('case').MAE.mean();bn=bd[(bd.scene=='particles')&(bd.layer=='frame_pair')]
    whitelist=[dict(product='Tweed author-paired statistics',level='source reference diagnostic',allowed='survey-grouped external audit',excluded='frame-level dense synchronized truth'),dict(product='Tweed I raw pixel motion',level='V0',allowed='pixel motion/time diagnostics',excluded='metric water speed without scale/motion/water certification'),dict(product='VGC2/4 local estimates',level='V1',allowed='limited-support external visual comparison',excluded='STIV as independent instrument velocity truth'),dict(product='Liège/BFH h/Q reference pairs',level='independent instrument comparison',allowed='source-matched layout/history evaluation with assumptions',excluded='surface PIV equals depth average'),dict(product='Rive new image observations',level='synthetic map-assisted proxy',allowed='negative results and algorithm regression',excluded='real mobile urban velocity validation'),dict(product='Oracle operator capacity',level='controlled numerical diagnostic',allowed='known-noise coverage/revisit analysis',excluded='operational mobile benefit')]
    table(OUT/'reports/production_whitelist.csv',whitelist);table(OUT/'reports/claim_blacklist.csv',[dict(claim=x,reason=y) for x,y in [('mobile image inputs improve physical background','both new primary histories have nonpositive gain'),('real-city instantaneous dense ground truth','not available'),('surface=depth-average real conversion','Fagour only conditional profile-specific estimates'),('two histories establish universal superiority','too few and same city geometry'),('Oracle gain proves field gain','capacity controls consume numerical reference by design')]])
    failures=[dict(condition='Unreliable image velocities',evidence='fusion_metrics.csv',effect='negative primary image update gain'),dict(condition='Spatial/temporal reference mismatch',evidence='Tweed supporting data_summary.docx',effect='source author-assumed width matching; within10min, not synchronous'),dict(condition='Low-support optical tracking',evidence='vgc_visual_metrics.csv',effect='coverage can be high while speed disagreement remains large'),dict(condition='Geometry/initial-condition approximation',evidence='bfh_model_inputs.json;physical_numerical_sensitivity.csv',effect='h/Q agreement is limited; gate midpoint and initial-layer assumptions'),dict(condition='Unknown real surface-depth relation',evidence='fagour_profile_alpha.csv',effect='no universal alpha and no calibrated physical uncertainty')];table(OUT/'tables/failure_conditions.csv',failures)
    copies={'Table_1_sources.csv':'data_registry/source_evidence_registry.csv','Table_2_external_quality.csv':'tables/tweed_survey_metrics.csv','Table_3_baselines.csv':'tables/fusion_metrics.csv','Table_4_hydraulic_validation.csv':'tables/liege_selected_holdout_metrics.csv','Table_5_ablation.csv':'tables/conditional_physics_ablation.csv','Table_6_group_statistics.csv':'tables/tweed_grouped_statistics.csv','Table_7_uncertainty.csv':'tables/physical_numerical_sensitivity.csv','Table_8_failures.csv':'tables/failure_conditions.csv'}
    for name,src in copies.items():shutil.copy2(OUT/src,OUT/'manuscript'/name)
    gates='\n'.join(f"|{r['gate']}|{r['status']}|{r['evidence']}|" for r in acceptance['gates']);primary=image[['case','background_EPE_m_s','EPE_m_s','gain_fraction']].to_csv(index=False);gain=', '.join(f"{r.case}: {r.gain_fraction*100:.4f}%" for r in image.itertuples());capacity=', '.join(f"{r.case}: {r.gain_fraction*100:.2f}%" for r in cap.itertuples())
    report=f'''# HydroFlow-CEUS v2.0 科研执行与验收报告

日期：2026-12-03。历史冻结提交 df26e186bf7e43d5eda494932d98697cfa4da176；工作分支 ceus-v2。

## 研究结论

**尚不具备按原定“移动视觉改善城市洪涝重建”主张直接投稿的证据。G6 保持 BLOCKED。**
当前图像测速观测相对未更新背景的增益为 {gain}。这些负结果原样保留。数值算子理想观测对照的收益为 {capacity}，它只能说明在已知误差、已知支持的控制实验中存在信息增益，不能替代移动图像算法的实际收益。

## 本轮实际数据及计算

* River Tweed：浏览器取得16份CSV（其中Survey IV两份1TO1完全相同，去重后15份）及支持文档、48,432,368字节俯视原视频。302条作者视觉—仪器配对、50个调查—宽度参考位置、5次调查。仪器位于水面下5cm内，视频在10分钟内采集，作者明确指出测点宽度配对不确定。逐软件—条件—调查误差及整调查留出结果保存在 tables/tweed_*。
* Tweed原视频：解码151帧、PTS跨度5秒；实际运动帧对覆盖至4.9333秒，尾部未用区间不算观测。4662个NCC查询、3758个有限位移。仅V0像素运动，矩形分析域含静态背景，未把它认作已验证水面；没有用流速仪反推尺度。
* VGC2020：1,101,359,386字节原始归档，8段原视频及源参数；USGS是相同8段视频的另一处理版本，不重复计独立样本。实际运行Video2和Video4的NCC及Farnebäck；以外部STIV作视觉一致性诊断，首段与全视频时间支持差异显式保留。部分USGS文件返回HTML并被大小核验拒收，见data_registry/usgs_files.csv。
* 时间支持修复：VGC抽样帧对的速度均值现在按实际有效区间时长加权，逐点发布valid_duration_s/time_support_fraction；不再把首150帧的解码跨度当作全部有效观测时间。源USGS GDH5表中Delta_Q_pct与Q数值的符号冲突亦保留源值和独立复算值，不静默修正。
* Liège：解析8布局HDF5及原始仪器时间链。流量单位根据原论文表1确认为m³/h；复建街网、建筑布局、实测入口流量及出口水位。粗糙度只按CO布局入口水深选取，其他7布局留出。入口水深MAE平均{lh:.6f}m，出口流量MAE平均{lq:.8f}m³/s。没有把视觉水面均值当深度平均速度真值。
* BFHGO3：复用15条源水文过程线及表格，从作者HAL原稿图3取得坡度、几何和测点。实际求解Phi0-HLSS、Phi50-HSLS、Phi100-HLLL；水深测点MAE的案例平均范围{bf.min():.6f}–{bf.max():.6f}m。前后入流未知段不补零，条件初始薄层、门洞中心的图示读取和首10秒排除均公开记录。不能将这些误差称为完全通过物理验证。
* Fagour：65条垂向剖面，条件性alpha中位数{profile['alpha_median']:.4f}、P05–P95为{profile['alpha_p05']:.4f}–{profile['alpha_p95']:.4f}。该范围不是概率置信区间，受床面和顶部外推影响，不能跨设施直接套用。
* Bodart：不重跑历史视频，直接读取实际数组复算相同测试区间和共同支持。粒子帧对共同EPE：{', '.join(f'{r.algorithm}={r.common_EPE_m_s:.6f}m/s' for r in bn.itertuples())}。历史回归不是新盲测；field_i时间关系仍未消除。
* 新数值与移动影像：2个预先冻结的新边界过程及各自偏差背景，180秒、1033单元；32个新渲染片段及实际压缩视频NCC/KLT/PnP。测试参考没有用于Operational代理的融合湿区掩膜；初始分割和地图条件仍是合成代理，不能宣称真实城市移动相机验证。
* 真实城市继承数据：直接读取并纳入111324条Rive-de-Gier实际记录，31405条作者继承V1与79919条新几何Q保持原等级，Q类不进入合格测速或融合输入；21条原作者轨迹保留为B类上下文，不冒充本轮新人工审核。作者本地坐标系与数值模型地理坐标不被强行拼为同一实测事件。
* 融合：实现真实帧间区间的分段线性积分H、静态建筑阻隔图、时空残差先验、异方差误差项、片段共享偏差潜变量；与背景、最近邻、IDW、时空IDW、RBF、固定核GP、残差更新比较，保留逐次预测。条件性散度项只约束背景水深下的速度增量，不是完整连续方程同化。
* 分级模式与留出：另存MAP_ASSISTED、首帧图像颜色分割的OPERATIONAL_PROXY_RENDER_ONLY与ORACLE_OPERATOR_CAPACITY；代理仍依赖提供的初始公制地图对应，不能认证为实地运行。增加空间块/时间块目标排除，训练H与测试支持零交叠；这些属于主试验后、已有参考已曝光的诊断，不能重新包装为新盲测。另计算真实区间积分、时间点近似、强行同步化三种算子的对照。
* 敏感性：Liège与BFH分别实际重跑网格、输出时间步和内部CFL；见tables/physical_numerical_sensitivity.csv。数值敏感性不作95%置信区间。

## 核心实际结果

```csv
{primary}```

## 科学闸门

|闸门|状态|实际依据及限制|
|---|---|---|
{gates}

## 论文新增价值及其边界

已形成可复算的跨来源观测支持、物理量区分、分组外部参考、共享误差融合和失败机制证据。城市水力拓扑与异步支持已在代码和实际试验中落实，但当前图像输入下的独立增益很小，且未超过未更新背景。不能把工程闭环、图件数量或理想算子收益包装成CEUS核心方法优势。英文初稿按此真实结论撰写，属于供作者评估的研究初稿，不是已达期刊录用标准的成稿。

## 仍需补充的最小证据

1. 当前主要问题是图像观测质量和几何支持误差相对于背景误差过大；并非只缺更多随机试验。需要一个在冻结参数下实际图像输入能改善背景、且有合理外部参考的独立采集记录，或明确把论文重定位为观测失效与信息价值边界研究。
2. 真实移动相机—城市非稳态流动尚无同步充分支持的参考链。现有固定城市影像、河流仪器统计与合成移动视频分别提供部分证据，不能拼成已经实现的真实城市瞬时真值。
3. Tweed原视频需源校正文件/尺度物体像素身份及相机稳定性证据，才能把当前V0运动升级为本流程的物理速度；不能借仪器速度标定后再验证。
4. BFH门洞精确位置、初始场及Liège网格影响仍有限制；已有实际敏感性可量化，不能假定仪器级精度。

## 本地交付与复现

所有新增结果在E:\\城市流量场重建\\ceus_v2，历史输入只读。图件Figure1–7各含PNG/SVG/PDF，数值源表在tables与manuscript。核心数组及预测在experiments，统一观测在data_processed，来源与校验在data_registry。代码版本、配置、输入SHA和执行日志随发布包记录。

```powershell
Set-Location "E:\\城市流量场重建"
.\\.venv-city-v11\\Scripts\\python.exe run_ceus_v2.py --stage all --offline --resume
.\\.venv-city-v11\\Scripts\\python.exe run_ceus_v2.py --verify-only
.\\.venv-city-v11\\Scripts\\python.exe -m unittest discover -s ceus_v2/tests -v
```

仅允许公开与对应证据等级相符的结果、诊断及代码；没有启动正式全量生产，没有投稿，没有虚构新DOI。发布包隔离复算及真实Git提交/推送结果另见validation/package_verification.json与reports/git_sync.json。
'''
    (OUT/'reports/CEUS_v2_final_scientific_acceptance_zh.md').write_text(report.replace('\r\n','\n'),encoding='utf8',newline='\n')
    make_paper(image,cap,lh,lq,bf,profile)
    (OUT/'README.md').write_text('''# HydroFlow-CEUS v2.0

Executed research, including negative results. Publication status: **NOT SUBMISSION READY: image-derived gains over unchanged background are not established**.

See reports/CEUS_v2_final_scientific_acceptance_zh.md and manuscript/CEUS_v2_manuscript_draft.md.

Run from the project root with .venv-city-v11/Scripts/python.exe run_ceus_v2.py --stage all --offline --resume. Independent numeric readback: --verify-only. Full historic SHA audit: --verify-only --history-audit.

Raw imagery is cached locally, not pushed to Git. Source references and licenses remain source-specific. New code uses the repository license. Derived tables require the source attributions. No data DOI has been minted.
''',encoding='utf8')
    print('REPORT_AND_MANUSCRIPT',flush=True)

def make_paper(image,cap,lh,lq,bf,profile):
    gains='; '.join(f"{r.case}: background {r.background_EPE_m_s:.6f} m/s, fusion {r.EPE_m_s:.6f} m/s ({r.gain_fraction*100:.4f}% gain)" for r in image.itertuples());capacities='; '.join(f"{r.case}: {r.gain_fraction*100:.2f}%" for r in cap.itertuples())
    text=f'''# When does mobile visual sensing improve urban flood flow reconstruction? A reliability-aware geospatial fusion framework

Research Article working draft for *Computers, Environment and Urban Systems*. Computational research draft; author affiliations, contributions and declarations require author completion. Current evidence does not support a claim of operational image-based superiority.

## Abstract

Mobile cameras can observe flood-surface motion at locations and times that are poorly covered by fixed sensors, but their value depends on measurement reliability and hydraulic support. We investigate this dependency using public river velocimetry references, controlled urban hydraulic experiments and geographic numerical/rendering scenarios. A residual Gaussian fusion formulation represents finite observation intervals, map-constrained spatial connections, heterogeneous measurement error and clip-shared bias. External validation is grouped by survey or layout rather than by correlated vectors. Five River Tweed surveys supply 302 author-paired visual estimates at 50 survey–width reference positions; timing and pairing limitations are retained. Reconstructed Liège experiments give a mean inlet-depth absolute error of {lh*1000:.2f} mm across seven held-out layouts. Three BFHGO3 histories/storage configurations provide complementary unsteady instrument comparisons. In two new geographic numerical histories, actual compressed-video observations do not improve the unchanged background. Operator-consistent, known-noise controls show potential gains of {capacities}, which are explicitly separated from achieved image-processing performance. These results identify an evidence gap between observing motion and obtaining useful hydraulic updates. The present framework supports reproducible analysis of that gap, but does not yet establish real mobile urban-flood reconstruction benefits.

Keywords: urban flooding; mobile sensing; geospatial fusion; observation support; image velocimetry; hydraulic topology.

## 1. Introduction

Urban flood observations are spatially restricted by buildings, visibility and safe access. A moving camera changes both the observed region and its observation time. A set of visual velocities consequently does not constitute a synchronous, spatially complete hydraulic state. Updating a numerical background requires an explicit account of where and when a measurement applies, which physical velocity it represents, and how errors are shared within an acquisition.

Public datasets address parts of this problem. Bodart et al. provide controlled synthetic videos for image-velocimetry evaluation [@source0], and their operator comparison demonstrates substantial processing variability [@source1]. Li et al. provide urban-layout instrument observations and time-averaged visual surface fields [@source2]. The BFHGO3 experiments examine storage and unsteadiness in a city block [@source5]. These resources support complementary tests, but do not collectively supply synchronous dense mobile-camera truth for a real urban flood.

Urban hydrological assimilation studies already investigate model updates from available measurements, including WRF-Hydro assimilation [@source3] and multivariate sewer/surface observations [@source4]. Our question concerns the additional observational complications created by visual surface velocities with moving footprints and asynchronous support. We ask: (RQ1) when are visual observations comparable to external references; (RQ2) what can an interval- and topology-aware fusion operator recover; and (RQ3) under which quality, coverage, revisit and background-error conditions does it add information? We preserve negative outcomes rather than defining success through observation coverage or interpolation smoothness.

## 2. Related work and scope

Image-velocimetry evaluations distinguish particle tracking, correlation-based velocimetry and space–time methods. Their outputs depend on image treatment, interrogation support, geometric correction and the represented flow features. External visual agreement is useful but does not become independent instrument validation merely because a different algorithm produced the reference. VGC2020 and the IVyTools reanalysis use the same eight videos and are treated as a shared source family.

Urban hydraulic validation requires a separate distinction between surface velocity, depth-averaged velocity, depth and discharge. The Fagour steady profiles [@source6] allow conditional examination of vertical integration, but cannot establish a universal conversion for other facilities or natural rivers. We therefore validate experimental models primarily with their actual depth and discharge instruments and retain surface PIV as a separate quantity.

The proposed contribution is an auditable connection between measurement support, a geographic residual update, and information-gain tests. It is not the first use of short-window velocimetry, flood assimilation or sparse interpolation. Whether it constitutes a sufficiently strong CEUS methodological advance depends on the independent gains reported below.

## 3. Study data and evidence hierarchy

River Tweed contains five surveys from July 2024 to June 2025 (dataset DOI10.5285/c5563ca5-60b9-475b-a4a4-c2d6209674ea). The current meter was positioned within 5 cm of the free surface. The source describes videos recorded within 10 minutes of one another and assumes cross-section-width correspondence for visual/meter pairing. We use the author-paired tables for external statistical comparisons, retain unfiltered distributions separately, and do not interpret the source pairs as synchronized dense surface truth. Duplicate Survey IV files are identified by identical SHA-256 hashes.

VGC2020 (DOI10.57745/KVNIHX) provides eight videos, processing configurations and discharge references. The IVyTools release (DOI10.5066/P13RF37Q) contributes external STIV estimates and discharge/uncertainty summaries for those same videos. Scale-only Videos2 and4 support limited raw-image estimates at published scales. Their first decoded segments are compared with whole-video STIV means, so these differences remain support-limited diagnostics. Discharge uncertainty is never assigned as a pixel-velocity uncertainty.

Liège supplies eight urban forms, three measured inflows, three outlet levels, inlet-depth observations and outflow measurements. The primary table defines discharge in cubic metres per hour; conversion to SI uses division by3600. The BFHGO3 source provides ensemble-averaged hydrographs and gauge depths, with surface PIV retained separately. Its source geometry and gauges are recovered from the accepted manuscript in HAL04052550. The gate centres remain figure-based assumptions, not surveyed coordinates.

Rive-de-Gier geographic inputs and the historical observation products are inherited from the frozen v1.1 project. Two new prescribed hydraulic histories, CEUS_H06 and CEUS_H07, are numerical tests on that geography. They are not reconstructions of an observed flood event. Four camera paths at four phases generate32 compressed-video clips. The image estimator consumes a supplied initial metric map and estimates subsequent pose; the rendered initial segmentation makes this a map-assisted synthetic proxy, not a certified field-operational system. Figure1 summarizes these evidence classes.

The actual inherited city table contains111324 records:31405 author-inherited conditional V1 records and79919 unqualified new-geometry Q candidates. The latter are retained as quality/failure data and excluded from qualified physical assimilation. Twenty-one published author tracks remain visual reference context, not new human review. The source-local coordinate systems and numerical geographic state are not silently treated as independently matched observations of one event.

## 4. Methods

### 4.1 Observation model

An observation y_i represents a spatial footprint and a time interval [a_i,b_i]. We approximate its spatial footprint with inverse-distance weights over up to four coarse state nodes, subject to building barriers. This is an explicit approximation to an interrogation-area integral, not an exact reconstruction of the source PIV kernel. Temporal weights integrate the piecewise-linear state exactly across the recorded interval, including intermediate state knots. Missing quantitative times in author statistics remain null rather than being assigned artificial frame times.

The standardized interface stores source/event/frame identifiers, interval endpoints, coordinates, components or scalar speed, variable type, support, scale provenance, quality, uncertainty status, reference relation and rejection reasons. A scalar speed does not become two invented components. Source-specific coordinate systems remain explicit.

### 4.2 Reliability and shared errors

The development history C_H04 supplies an image-error bias, correlation-bin component variances and a background residual scale. A clip-level latent offset represents shared acquisition error. These quantities are frozen before evaluation of the two new primary histories. They are empirical working error models, not calibrated probability coverage. Unknown physical uncertainties remain unknown.

### 4.3 Residual geospatial fusion

Let delta denote the correction to background U_b. The objective is

J(delta,c) = delta^T P delta + (y-HU_b-Hdelta-Zc)^T R_d^(-1)(y-HU_b-Hdelta-Zc) + c^T C_c^(-1)c.

P combines background precision, a static-map spatial graph and a temporal difference prior. Z links observations sharing a clip. Solving the augmented sparse normal equations accounts for shared offsets without treating every vector as independent. Buildings remove graph edges and observation-to-state links that cross solid obstacles. For map-assisted/proxy inference, target wet masks are excluded; reference wetness is used only to define evaluation support.

A separate sensitivity adds a divergence penalty on h_b delta U with frozen background depth. It is an increment constraint rather than complete mass-conserving assimilation, because depth and boundary fluxes are not jointly updated. All predetermined penalty strengths are reported; no test-optimal value is selected.

### 4.4 Hydraulic models and variable compatibility

ANUGA reproduces the documented experimental street geometry, measured inflows and outlet conditions. Liège roughness selection uses only the CO development layout; seven other layouts remain grouped tests. BFH uses documented slope and geometry with a fixed smooth-bed Manning approximation. The finite measured inflow interval is modeled, with a conditional initial thin layer; unrecorded low-flow tails are not filled with zeros. Mesh, output-step and internal-CFL sensitivities are computed separately. Depths and discharges are compared in their own SI units.

For Fagour, vertical integration uses no-slip bed closure and constant/linear top continuation. The resulting profile-specific surface/depth-average ratio is conditional. These ratios are not automatically used to transform river or city observations.

## 5. Experimental design

The primary fusion test contains two new numerical hydraulic histories and their independently perturbed backgrounds. C_H05 is an exposed historical regression, not a new blind test. Survey-level leave-one-out correction uses only other Tweed surveys. Liège layout holdouts and BFH changes in hydrograph/storage provide different forms of external physical evidence, but are not interchangeable with independent real-city mobile acquisition.

Baselines include the unchanged background, nearest neighbor, IDW, spatiotemporal IDW, local RBF, a fixed exponential-kernel GP, and a residual update. Ablations remove heterogeneous reliability, finite temporal support or map topology. Conditional divergence sensitivity is reported separately. Predictions, targets, inputs, H matrices and masks are saved for independent readback.

After the primary outcomes, fixed mechanistic diagnostics vary synthetic observation noise, footprint density, camera path, revisit pattern and background error magnitude. These use H applied to the numerical state plus seeded known noise and shared offsets. They are labeled exploratory oracle/operator-capacity tests; their purpose is to isolate possible information gain, not to replace failed image estimates or establish a new blind success.

Survey bootstrap uses independent survey groups, of which some software/condition combinations have only four available groups. Pixel or vector bootstrap is not used as evidence of independent replication. With two new numerical histories, effects are descriptive and no population-level superiority claim is made.

## 6. Results

### 6.1 External observation quality

The Tweed tables yield302 visual–meter comparisons. Group differences depend strongly on survey, software and viewing/GCP condition (Figure2; Table2). Leave-one-survey-out scalar correction does not consistently improve held-out errors; grouped uncertainty frequently spans no reduction. Width-pairing and acquisition-time limitations remain part of the interpretation rather than errors to be hidden by calibration.

Bodart common-support array readback preserves the substantial distinction between accuracy and coverage (Figure3). These are historical numerical regressions under the retained field-index hypothesis. In the new limited VGC diagnostics, NCC magnitude MAE against external STIV is approximately0.729 and0.307m/s for Videos2 and4; Farnebäck is approximately1.057 and0.527m/s. These are not support-matched instrument accuracy estimates, and therefore cannot rank the methods universally or certify instantaneous river speed.

### 6.2 Physical model comparisons

Across the seven held-out Liège layouts, the mean inlet-depth absolute error is{lh:.6f}m and the mean outlet-discharge absolute error is{lq:.8f}m³/s. These layout averages must be interpreted with their source-specific water levels, flow magnitudes, inlet-operator approximation and mesh sensitivity. BFH case-mean depth MAE ranges from{bf.min():.6f} to{bf.max():.6f}m (Figure4). Very small numerical mass residuals do not make these physical errors disappear.

The65 Fagour profiles give a conditional alpha median of{profile['alpha_median']:.4f}, with empirical P05–P95{profile['alpha_p05']:.4f}–{profile['alpha_p95']:.4f}. This wide distribution, coupled with bed/top closure assumptions, provides no justification for a universal real surface/depth-average conversion. It is a diagnostic of variable compatibility, not a calibrated uncertainty interval.

### 6.3 Actual mobile image observations

The new camera experiments retain uncorrected, oracle-pose and estimated-pose outputs on common image support (Figure5). Compensation outcomes vary with camera path and local geometry. The supplied map and nominal water surface remain consequential assumptions; image availability alone does not establish physical velocity reliability.

Primary fusion outcomes are: {gains}. Thus neither new primary history supports an improvement over the unchanged background (Figure6). Interpolation-only baselines perform substantially worse in several conditions. A conservative residual update avoids much of that deterioration, but avoiding a large error is not equivalent to establishing positive information gain over a useful background.

### 6.4 Capacity and ablation results

Under operator-consistent known-noise observations, baseline capacity gains are{capacities} (Figure7). Results vary with noise, spatial retention, path/revisits and background discrepancy. This is evidence that observation support and reliability can matter in the controlled model; it is not evidence that the current camera estimator supplies observations of that quality.

Actual image-input topology/time/reliability ablations produce only small changes relative to the unchanged background. The conditional divergence term also does not establish a material independent improvement. Consequently, the present results cannot justify a strong claim that each proposed module delivers a practically important benefit. The complete ablation tables retain these weak or negative effects.

Additional post-primary diagnostics remove all input-operator support touching a fixed spatial block or a70–100s temporal block, and save the excluded targets and actual predictions. These are held-out fitting supports but exposed reference cases, not newly blind hydraulic records. A rendered-image chromaticity segmentation proxy removes the supplied initial water mask, while retaining the supplied metric map correspondences; it remains a synthetic operational proxy. Oracle timing controls distinguish actual interval integration from time snapping and from collapsing asynchronous measurements to one epoch (Figure7; mode_comparison.csv and asynchronous_support_ablation.csv). None of these secondary diagnostics replaces the negative primary image result.

## 7. Discussion

The main distinction is between a camera seeing movement, an algorithm estimating a metric velocity, and that estimate improving a hydraulic reconstruction. These are three separate evidential steps. The present external river and laboratory resources help evaluate the first two, while the new numerical mobile experiments expose a gap at the third. An information-gain analysis that omits the unchanged background would overstate progress here.

Representing interval support and building barriers is necessary to make a geographic reconstruction claim interpretable. It is not sufficient to make a noisy visual observation useful. Similarly, a shared-error model can reduce the influence of correlated poor measurements without creating information that the images did not contain. Controlled oracle gains identify potential value, while the actual image failures identify the current bottleneck.

For urban sensing design, low-quality additional coverage can be less useful than a smaller set of reliable measurements. Revisit schedules also interact with nonstationarity and the existing background. This study provides a reproducible way to test these relationships, but the current two-history synthetic experiment does not establish a transferable optimal path or operational sensor-placement rule.

## 8. Limitations and submission readiness

No synchronized dense real mobile urban-flood reference is available in this execution. Real city observations, fixed-river reference statistics and synthetic mobile footage support different claims and are kept separate. Other limitations include uncertain Tweed spatial pairing, partial USGS file access, limited-time STIV comparisons, uncertain raw-video scale mapping, approximated gate positions/initial fields, coarse-state observation footprints and profile-specific surface/depth conversion. Numerical sensitivity is reported as sensitivity, not as a95% uncertainty statement.

The scientific acceptance gate for achieved image-based improvement over a strong background remains BLOCKED. This draft therefore should not be submitted as proof of operational superiority. A defensible next decision is either to obtain one genuinely comparable independent acquisition with achieved image-input gain, or to reposition the study around failure mechanisms and limits of mobile observation value. Repeating more masks on the same unreliable observations would not resolve that gap.

## 9. Conclusions

We implemented and ran a source-traceable chain connecting visual measurements, finite spatiotemporal support, experimental h/Q references, geographic numerical scenarios and sparse residual fusion. The chain supports quantitative external diagnostics and controlled observation-value analysis. It also gives a negative primary result: the current compressed-video observations do not improve the unchanged backgrounds in the two new hydraulic histories. Potential gains with known-noise oracle observations do not alter that conclusion. Reliable scientific use requires retaining both outcomes and their different evidence classes.

## 10. Data and code availability

Source identifiers, versions, licenses, raw-file hashes and access outcomes are recorded in data_registry. Source data retain their original licenses. Large original videos are cached locally and are not pushed to Git. Newly computed observations, model/reference pairs, predictions, masks, protocols and independently recomputed metrics are retained in the local reproducibility package. Code is prepared on the ceus-v2 branch of https://github.com/WuJH123/Urban-Flow-field; the actual commit/push record is provided with the execution report. No new repository DOI or journal submission is claimed. Author review must complete affiliations, funding, CRediT roles, competing interests and any final editorial requirements.

Figures1–7 and Tables1–8 accompany this working draft. Bibliographic metadata are verified against primary DOI registries in citation_verification.csv; dataset references use their official repository metadata.
'''
    (OUT/'manuscript/CEUS_v2_manuscript_draft.md').write_text(text,encoding='utf8');(OUT/'manuscript/outline.md').write_text('\n'.join(line for line in text.splitlines() if line.startswith('#')),encoding='utf8')
if __name__=='__main__':run()
