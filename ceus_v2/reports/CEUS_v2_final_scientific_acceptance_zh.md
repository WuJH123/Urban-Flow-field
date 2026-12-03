# HydroFlow-CEUS v2.0 科研执行与验收报告

日期：2026-12-03。历史冻结提交 df26e186bf7e43d5eda494932d98697cfa4da176；工作分支 ceus-v2。

## 研究结论

**尚不具备按原定“移动视觉改善城市洪涝重建”主张直接投稿的证据。G6 保持 BLOCKED。**
当前图像测速观测相对未更新背景的增益为 CEUS_H06: -0.0612%, CEUS_H07: -0.0299%。这些负结果原样保留。数值算子理想观测对照的收益为 CEUS_H06: 3.38%, CEUS_H07: 3.07%，它只能说明在已知误差、已知支持的控制实验中存在信息增益，不能替代移动图像算法的实际收益。

## 本轮实际数据及计算

* River Tweed：浏览器取得16份CSV（其中Survey IV两份1TO1完全相同，去重后15份）及支持文档、48,432,368字节俯视原视频。302条作者视觉—仪器配对、50个调查—宽度参考位置、5次调查。仪器位于水面下5cm内，视频在10分钟内采集，作者明确指出测点宽度配对不确定。逐软件—条件—调查误差及整调查留出结果保存在 tables/tweed_*。
* Tweed原视频：解码151帧、PTS跨度5秒；实际运动帧对覆盖至4.9333秒，尾部未用区间不算观测。4662个NCC查询、3758个有限位移。仅V0像素运动，矩形分析域含静态背景，未把它认作已验证水面；没有用流速仪反推尺度。
* VGC2020：1,101,359,386字节原始归档，8段原视频及源参数；USGS是相同8段视频的另一处理版本，不重复计独立样本。实际运行Video2和Video4的NCC及Farnebäck；以外部STIV作视觉一致性诊断，首段与全视频时间支持差异显式保留。部分USGS文件返回HTML并被大小核验拒收，见data_registry/usgs_files.csv。
* 时间支持修复：VGC抽样帧对的速度均值现在按实际有效区间时长加权，逐点发布valid_duration_s/time_support_fraction；不再把首150帧的解码跨度当作全部有效观测时间。源USGS GDH5表中Delta_Q_pct与Q数值的符号冲突亦保留源值和独立复算值，不静默修正。
* Liège：解析8布局HDF5及原始仪器时间链。流量单位根据原论文表1确认为m³/h；复建街网、建筑布局、实测入口流量及出口水位。粗糙度只按CO布局入口水深选取，其他7布局留出。入口水深MAE平均0.003800m，出口流量MAE平均0.00063742m³/s。没有把视觉水面均值当深度平均速度真值。
* BFHGO3：复用15条源水文过程线及表格，从作者HAL原稿图3取得坡度、几何和测点。实际求解Phi0-HLSS、Phi50-HSLS、Phi100-HLLL；水深测点MAE的案例平均范围0.003886–0.004455m。前后入流未知段不补零，条件初始薄层、门洞中心的图示读取和首10秒排除均公开记录。不能将这些误差称为完全通过物理验证。
* Fagour：65条垂向剖面，条件性alpha中位数1.1079、P05–P95为0.7775–2.0216。该范围不是概率置信区间，受床面和顶部外推影响，不能跨设施直接套用。
* Bodart：不重跑历史视频，直接读取实际数组复算相同测试区间和共同支持。粒子帧对共同EPE：ncc=0.044456m/s, openpiv=0.052480m/s, farneback=0.228326m/s。历史回归不是新盲测；field_i时间关系仍未消除。
* 新数值与移动影像：2个预先冻结的新边界过程及各自偏差背景，180秒、1033单元；32个新渲染片段及实际压缩视频NCC/KLT/PnP。测试参考没有用于Operational代理的融合湿区掩膜；初始分割和地图条件仍是合成代理，不能宣称真实城市移动相机验证。
* 真实城市继承数据：直接读取并纳入111324条Rive-de-Gier实际记录，31405条作者继承V1与79919条新几何Q保持原等级，Q类不进入合格测速或融合输入；21条原作者轨迹保留为B类上下文，不冒充本轮新人工审核。作者本地坐标系与数值模型地理坐标不被强行拼为同一实测事件。
* 融合：实现真实帧间区间的分段线性积分H、静态建筑阻隔图、时空残差先验、异方差误差项、片段共享偏差潜变量；与背景、最近邻、IDW、时空IDW、RBF、固定核GP、残差更新比较，保留逐次预测。条件性散度项只约束背景水深下的速度增量，不是完整连续方程同化。
* 分级模式与留出：另存MAP_ASSISTED、首帧图像颜色分割的OPERATIONAL_PROXY_RENDER_ONLY与ORACLE_OPERATOR_CAPACITY；代理仍依赖提供的初始公制地图对应，不能认证为实地运行。增加空间块/时间块目标排除，训练H与测试支持零交叠；这些属于主试验后、已有参考已曝光的诊断，不能重新包装为新盲测。另计算真实区间积分、时间点近似、强行同步化三种算子的对照。
* 敏感性：Liège与BFH分别实际重跑网格、输出时间步和内部CFL；见tables/physical_numerical_sensitivity.csv。数值敏感性不作95%置信区间。

## 核心实际结果

```csv
case,background_EPE_m_s,EPE_m_s,gain_fraction
CEUS_H06,0.16935629,0.1694599440025811,-0.0006120674879053212
CEUS_H07,0.13076322,0.1308023738354514,-0.0002994422230657712
```

## 科学闸门

|闸门|状态|实际依据及限制|
|---|---|---|
|G0|PASS_LIMITED|Repository metadata/licenses and file hashes recorded; partial USGS file access; sources keep original license|
|G1|PASS_LIMITED|Metric image intervals are decoded; Tweed author tables lack frame-level timing and remain source statistics|
|G2|PASS_LIMITED|Tweed 302 paired estimates / 5 surveys; spatial and acquisition mismatch retained; VGC external STIV is B visual|
|G3|PASS_LIMITED|Actual Liège/BFH geometries and h/Q comparisons; numerical sensitivity and initial/boundary/gate assumptions remain|
|G4|PASS_LIMITED|Fagour conditional vertical integration; no universal real surface/depth-average conversion|
|G5|PASS_LIMITED|Survey/layout/history heldouts; H05 exposed regression; same geographic city for numerical tests|
|G6|BLOCKED|Image-observation topology fusion must beat unchanged background; no forced positive conclusion|
|G7|PASS_LIMITED|Actual image failures and oracle capacity are separate; real mobile sensing benefit not established|
|G8|PASS_LIMITED|Independent survey bootstrap; two numerical histories descriptive; no calibrated pixel confidence|
|G9|PASS_LIMITED|Space/time/topology/quality and conditional divergence ablations plus footprint/noise/background sensitivity; limited independent cases|
|G10|PASS_LIMITED|Numeric readback 267/267; package isolation verified separately|

## 论文新增价值及其边界

已形成可复算的跨来源观测支持、物理量区分、分组外部参考、共享误差融合和失败机制证据。城市水力拓扑与异步支持已在代码和实际试验中落实，但当前图像输入下的独立增益很小，且未超过未更新背景。不能把工程闭环、图件数量或理想算子收益包装成CEUS核心方法优势。英文初稿按此真实结论撰写，属于供作者评估的研究初稿，不是已达期刊录用标准的成稿。

## 仍需补充的最小证据

1. 当前主要问题是图像观测质量和几何支持误差相对于背景误差过大；并非只缺更多随机试验。需要一个在冻结参数下实际图像输入能改善背景、且有合理外部参考的独立采集记录，或明确把论文重定位为观测失效与信息价值边界研究。
2. 真实移动相机—城市非稳态流动尚无同步充分支持的参考链。现有固定城市影像、河流仪器统计与合成移动视频分别提供部分证据，不能拼成已经实现的真实城市瞬时真值。
3. Tweed原视频需源校正文件/尺度物体像素身份及相机稳定性证据，才能把当前V0运动升级为本流程的物理速度；不能借仪器速度标定后再验证。
4. BFH门洞精确位置、初始场及Liège网格影响仍有限制；已有实际敏感性可量化，不能假定仪器级精度。

## 本地交付与复现

所有新增结果在E:\城市流量场重建\ceus_v2，历史输入只读。图件Figure1–7各含PNG/SVG/PDF，数值源表在tables与manuscript。核心数组及预测在experiments，统一观测在data_processed，来源与校验在data_registry。代码版本、配置、输入SHA和执行日志随发布包记录。

```powershell
Set-Location "E:\城市流量场重建"
.\.venv-city-v11\Scripts\python.exe run_ceus_v2.py --stage all --offline --resume
.\.venv-city-v11\Scripts\python.exe run_ceus_v2.py --verify-only
.\.venv-city-v11\Scripts\python.exe -m unittest discover -s ceus_v2/tests -v
```

仅允许公开与对应证据等级相符的结果、诊断及代码；没有启动正式全量生产，没有投稿，没有虚构新DOI。发布包隔离复算及真实Git提交/推送结果另见validation/package_verification.json与reports/git_sync.json。
