# HydroFlow-Bench v0.3 原固定门槛协议前验验收记录

协议范围：metadata/acceptance_protocol_v03.yaml及其数值修复记录。用户修订协议的最新用途认证另存revised/reports/，不以新规则覆盖本记录。

**最终决策：GO_CONDITIONAL。不启动正式全量生产。** 工程复算PASS，不等同于物理精度通过。

当前可信复用范围为固定来源/尺度/时间的V0/V1条件性图像运动与视觉速度、合成参考回归和明确参考的稀疏补全。未认证V2城市瞬时表面速度、未授予完整时空场V3，也未将自然河流仪器对照外推到城市浅水。

## 关键计算结果

WASHTREET：27个候选RP，21拟合、6留出；独立复算平面RMSE9.30845294px、径向敏感性7.69618949px，均超过2px，独立距离和水面几何仍未知。W-A作者1mm/px路径的源网格、转置和一基偏移独立核验；原始W-B未通过。原尺寸编号图与27张局部图供人工确认，未改不利测试点。

实际两级变形：两工况冻结IA48->24、50%重叠、stride1，4sigma、归一化中值epsilon.15/threshold3及额外SNR/FB质量；保留越界与匹配失败。源2020方法描述IA128/64/32及时间/空间过滤，2021研究使用两级方案，故本轮明确SOURCE_INSPIRED_REPRODUCTION，不宣称精确复现发表软件。原作者预处理TIFF已含背景处理，本轮不虚构重新执行原始SLB。

两组1500帧、每组三个ROI完整重新处理，实际相邻支持59.96s，保留.5/1/2/5/10/60s且支持率门槛80%。每一区域误差/覆盖详见下表，低覆盖的微小均值误差不能代表全域精度。最小可靠物理短窗尚不能认证：0条独立人工审核轨迹，60个自动辅助任务仅作待标注资料。

|   test | roi        | method          |   n |          epe |   coverage |   median_bias_percent |   relative_vector_error |   direction_deg | reference_type       | pairing                              | same_physical_quantity   | same_spatial_grid                           | same_time_interval_confirmed   | passes_relative_15pct   |
|-------:|:-----------|:----------------|----:|-------------:|-----------:|----------------------:|------------------------:|----------------:|:---------------------|:-------------------------------------|:-------------------------|:--------------------------------------------|:-------------------------------|:------------------------|
|      1 | regression | deformation_piv |   0 | nan          |  0         |             nan       |             nan         |      nan        | B_AUTHOR_VISUAL_MEAN | S3_EXACT_REFERENCE_WINDOW_UNANCHORED | True                     | source mean interpolated to native new grid | False                          | False                   |
|      1 | upstream   | deformation_piv |  73 |   0.00165321 |  0.0265262 |               1.58726 |               0.0307452 |        0.925706 | B_AUTHOR_VISUAL_MEAN | S3_EXACT_REFERENCE_WINDOW_UNANCHORED | True                     | source mean interpolated to native new grid | False                          | True                    |
|      1 | downstream | deformation_piv |   0 | nan          |  0         |             nan       |             nan         |      nan        | B_AUTHOR_VISUAL_MEAN | S3_EXACT_REFERENCE_WINDOW_UNANCHORED | True                     | source mean interpolated to native new grid | False                          | False                   |
|      4 | regression | deformation_piv |   0 | nan          |  0         |             nan       |             nan         |      nan        | B_AUTHOR_VISUAL_MEAN | S3_EXACT_REFERENCE_WINDOW_UNANCHORED | True                     | source mean interpolated to native new grid | False                          | False                   |
|      4 | upstream   | deformation_piv |   0 | nan          |  0         |             nan       |             nan         |      nan        | B_AUTHOR_VISUAL_MEAN | S3_EXACT_REFERENCE_WINDOW_UNANCHORED | True                     | source mean interpolated to native new grid | False                          | False                   |
|      4 | downstream | deformation_piv |   0 | nan          |  0         |             nan       |             nan         |      nan        | B_AUTHOR_VISUAL_MEAN | S3_EXACT_REFERENCE_WINDOW_UNANCHORED | True                     | source mean interpolated to native new grid | False                          | False                   |

Perks：4TU v2原始32.9GBZIP采用Range获取必要成员，实际新增网络计数见metadata/download_ledger.json。Tiber410帧、Bradano600帧、Noce70帧及工作簿逐项核验。Tiber源雷达多边形四角(535,79),(693,79),(693,252),(535,252)，使用冻结等面积有效节点速度幅值平均，视觉1.213517m/s，对比雷达2.33m/s，绝对误差1.116483m/s，相对47.9177%，覆盖44.95%。全部Bradano7点、Noce13点与预定16/32/64px支持敏感性保留；仪器精度及精确平均时段未知，源A参考对照不等于全场V3认证。Noce从未参与参数选择。

| case    | reference_id   |   reference_m_s |   visual_m_s |   absolute_error_m_s |   coverage |
|:--------|:---------------|----------------:|-------------:|---------------------:|-----------:|
| Tiber   | SVR_mean       |            2.33 |     1.21352  |           1.11648    |  0.449544  |
| Bradano | Vert1          |            0.84 |     1.04382  |           0.203819   |  0.0146398 |
| Bradano | Vert2          |            1.48 |     1.31539  |           0.164612   |  0.0859766 |
| Bradano | Vert3          |            1.04 |     0.984126 |           0.055874   |  0.0707846 |
| Bradano | Vert4          |            0.77 |     0.795923 |           0.0259227  |  0.191653  |
| Bradano | Vert5          |            0.53 |     0.643735 |           0.113735   |  0.108514  |
| Bradano | Vert6          |            0.43 |     0.718426 |           0.288426   |  0.05064   |
| Bradano | Vert7          |            0.63 |     0.97985  |           0.34985    |  0.0243461 |
| Noce    | Vert1          |            0.25 |     0.112835 |           0.137165   |  0.0289855 |
| Noce    | Vert2          |            0.38 |     0.60482  |           0.22482    |  0.0289855 |
| Noce    | Vert3          |            0.47 |     0.466336 |           0.00366432 |  0.182609  |
| Noce    | Vert4          |            0.44 |     0.540835 |           0.100835   |  0.623188  |
| Noce    | Vert5          |            0.48 |     0.472943 |           0.00705726 |  0.128986  |
| Noce    | Vert6          |            0.48 |     0.485605 |           0.00560515 |  0.129227  |
| Noce    | Vert7          |            0.46 |     0.370698 |           0.0893025  |  0.22343   |
| Noce    | Vert8          |            0.47 |     0.554926 |           0.0849257  |  0.25      |
| Noce    | Vert9          |            0.48 |     0.535796 |           0.0557965  |  0.548309  |
| Noce    | Vert10         |            0.47 |     0.540277 |           0.0702772  |  0.166667  |
| Noce    | Vert11         |            0.44 |     0.272593 |           0.167407   |  0.103865  |
| Noce    | Vert12         |            0.42 |     0.192566 |           0.227434   |  0.044686  |
| Noce    | Vert13         |            0.34 |     0.122969 |           0.217031   |  0.2       |

Bodart：共同546节点网格、相同历史测试时段、forward_i条件参考。粒子共同有效区NCC/OpenPIV/Farneback EPE分别.044456/.052480/.228326m/s，共同覆盖43.383%；各自有效域覆盖和拒测全部报告。原NCC68.604%和1sOpenPIV69.769%已直接复算，新的共同网格不能与旧不同支持数值解释为单纯精度提升。透视主产品保持像素空间，平均水面高程只支持敏感性分析。

Liège：重新处理1375帧、1374区间、54.96s，原始2300点网格、IA20、搜索左18右5上18下5、corr.6..98；均值EPE=0.00294595m/s、覆盖63.043%、EPE/参考平均速度=1.446%。DLT留出3.375533px仍失败，均值视觉参考B，不是仪器瞬时真值。v0.2的.013336m/s位于不同网格，见同支持回归文件，不能直接断言新法改善。

稀疏：960个冻结实际任务，2种子、4保留率、4机制、6方法；真实V1产品仅标记视觉补全诊断。观察值、掩膜、目标、预测及错误保留；历史只用开发时段；双向时间插值为离线。几何/水体未知时不声称道路拓扑认证。

## 科学闸门与贡献

| gate   | status       | reason                                                                                                                                                                                                                                                                                                          | evidence                                                                                                 | threshold                                                                                                                    |
|:-------|:-------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------------------|
| G0     | PASS         | Fixed original DOI/version/license and SHA inventory; ranged extraction verifies member CRC, not full archive MD5                                                                                                                                                                                               | sources/perks/file_inventory.csv;metadata/source_licenses.json                                           | 100% packaged manifest hashes                                                                                                |
| G1     | PASS_LIMITED | Relative frame times and clipped unique interval supports verified; simulation reference index and some source mean windows conditional                                                                                                                                                                         | velocity_fields/*;metadata/development_test_split.json                                                   | support>=.8; actual59.96/54.96s                                                                                              |
| G2     | PASS_LIMITED | W-A source1mm coordinate inheritance checked; W-B fails 9.30845293950147px and independent distance/water-plane evidence absent                                                                                                                                                                                 | calibration/washtreet/projective_model.json;calibration/washtreet_geometry_scope.json                    | rawRMSE<=2px AND distance<=2%                                                                                                |
| G3     | PASS_LIMITED | Particle same-support thresholds recomputed; coverage below70% is retained as failure of full-domain target, not passed                                                                                                                                                                                         | references/bodart_fair_01_particles_ncc.npz;validation/bodart_same_support_metrics.csv                   | bias<=5%;EE<1px>=70%;coverage>=70%                                                                                           |
| G4     | PASS_LIMITED | All ROI author mean errors retained; W-A mean exact interval not anchored; Liège same55s visual mean with failed geometry                                                                                                                                                                                       | validation/washtreet_v03_mean_reference_metrics.csv;references/liege_v03_mean_comparison.npz             | EPE/mean(reference_speed)<=15%;same spatial/time/quantity                                                                    |
| G5     | BLOCKED      | Actual independently human-reviewed trajectories=0; automatic feature candidates are not manual material-motion references                                                                                                                                                                                      | references/manual_annotation_tasks/annotation_tasks.csv;validation/time_support_validation.csv           | support>=80%,corecoverage>=50%;60 reviewed track target                                                                      |
| G6     | BLOCKED      | Three actual river instrument comparisons are recomputable; frozen complete instrument/support error budget remains unspecified. Tiber source geometry/footprint and frame timing have a published dispute, so its large error is diagnostic, not a successful precision validation. No V3 accepted acquisition | references/perks_*_operator.npz;validation/perks_*_validation.csv;literature/tiber_pairing_conflict.json | at least1 valid scoped acquisition with pre-frozen source-based error budget; current budget=null, not invented after errors |
| G7     | PASS_LIMITED | Synthetic regression quality-risk and observed real aggregate errors exist; real city vector error calibration absent                                                                                                                                                                                           | quality/quality_risk_coverage.csv;quality/real_domain_quality_validation.csv                             | development-frozen selection; no false95%CI                                                                                  |
| G8     | PASS_LIMITED | Both city facilities attempted with unified schema; Liège3D holdout=3.375533345662538px fails2px. No certified quantitative cross-facility expansion                                                                                                                                                            | calibration/liege/camera.json;metadata/product_catalog.csv                                               | two facilities with corresponding geometry/quality certification                                                             |
| G9     | PASS_LIMITED | Actual synthetic and real visual holdouts, frozen masks, predictions and development-only history verified; unknown topology and offline bidirectionality stated                                                                                                                                                | reconstruction/*.npz;benchmark/leakage_audit.json                                                        | zero detected leakage; physical truth claims restricted                                                                      |
| G10    | PASS_LIMITED | C1-C4 have actual new products but core city short-time quality and cross-facility physical certification incomplete; no first-short-window claim                                                                                                                                                               | metadata/product_catalog.csv;reports/scientific_novelty_evidence_v03.csv                                 | C1+C2 must hold within authorized production whitelist                                                                       |
| G11    | PASS         | Independent numeric recomputation and exact SHA/member manifest in isolated package                                                                                                                                                                                                                             | release_manifest.json;verify_release.py                                                                  | 100% integrity; no hidden production imports                                                                                 |

| contribution   | status            | evidence                                                                                                                | claim                                                                          | limitation                                                               |
|:---------------|:------------------|:------------------------------------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------------|:-------------------------------------------------------------------------|
| C1             | SUPPORTED_LIMITED | metadata/product_catalog.csv; velocity_fields/*                                                                         | new explicit-support time-resolved estimates, not first short-window method    | V1 only; G5 material-motion quality awaits human or equivalent reference |
| C2             | SUPPORTED_LIMITED | metadata/data_dictionary.yaml; metadata/product_catalog.csv; references/perks_sensor_observation_operator.json          | unified physical semantics and evidence/pairing interface                      | cross-facility quantitative geometry certification incomplete            |
| C3             | SUPPORTED_LIMITED | quality/velocity_rejection_waterfall.csv; quality/quality_risk_coverage.csv; quality/real_domain_quality_validation.csv | actual rejection and conditional error/coverage; high coverage failure exposed | real city per-vector probabilities and semantic water masks uncalibrated |
| C4             | SUPPORTED_LIMITED | reconstruction/sparse_final_metrics.csv; benchmark/leakage_audit.json; reconstruction/*.npz                             | frozen observed values,targets,predictions and independent recomputation       | single simulation; real visual completion only; offline not realtime     |

正式生产白名单是范围及条件清单，本轮production_authorized=false。W-A候选视觉产品和固定合成基准可限定复用，黑名单覆盖原始失败几何、未验证短窗、透视SI及完整V3主张。正式方案NOT_AUTHORIZED，未启动全量处理。

## 实际新增及复算

| item                                  |   count | unit                                                      | evidence                                            |
|:--------------------------------------|--------:|:----------------------------------------------------------|:----------------------------------------------------|
| new_city_temporal_products            |      42 | city product-window layers                                | metadata/product_catalog.csv                        |
| new_city_temporal_fields              |    1585 | actual aggregated city fields                             | velocity_fields                                     |
| new_finite_city_window_vectors        |  464328 | finite vectors, not independent samples                   | metadata/product_catalog.csv                        |
| harmonized_reference_product_layers   |      19 | reference/synthetic layers, not new independent city data | references/;metadata/product_catalog.csv            |
| independent_city_facilities_attempted |       2 | facilities; not both certified                            | validation/cross_facility_compatibility_report.json |
| human_reviewed_trajectories           |       0 | trajectories                                              | validation/manual_tracer_status.json                |
| independent_river_acquisitions        |       3 | source acquisitions; scoped mean comparisons              | validation/independent_real_reference_report.json   |
| sparse_trials                         |     960 | frozen trials                                             | reconstruction/sparse_final_metrics.csv             |

独立程序不导入生产指标函数。局部检查数24101；最终解压ZIP的清单、全部SHA及关键数值回执见validation/release_reverification.json。候选包保留成功/失败证据；若没有V2/V3合格城市产品，不生成误导的qualified-subset包。新增数据未正式公开DOI。Git提交及远端结果写入包外Git回执，防止哈希自引用。

复现：`.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --config configs/pilot_v03.yaml --stage all --download-budget-gb 5 --resume`；独立包验收：同入口`--verify-only`；缓存齐备后可追加`--offline --resume`。科学BLOCKED不会被工程退出0改为PASS。

最小补充证据及自主实验方案见unresolved_evidence_requirements.md；本轮到此停止无证据调参，不通过条件不进入正式物理生产。
