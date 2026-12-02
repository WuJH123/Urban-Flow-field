# HydroFlow-Bench v1.1 单城市生产实际报告

最终决策：**CITY_PRODUCTION_LIMITED**。物理资格按产品分级；独立数值复算 PASS，1237 项。真实城市短时物理参考仍 BLOCKED，不能宣称全部真实速度经过独立验证。

1. 总科研决策

允许范围：V0 full video apparent pixel motion；V1 per-vector verified author-calibrated velocities at anchored intervals；NUMERICAL_REFERENCE geography-constrained scenarios, with convergence limits；RENDERED_MOTION_REFERENCE generated 3D city camera/material products；R frozen ideal/image asynchronous reconstruction tasks；Q failures and quality/sensitivity records。禁止范围：new B DLT physical speed as quantitative accepted flow；V2/V3 city instantaneous dense truth；measured 2024event hydrodynamic reconstruction；real vehicle/phone moving-camera accuracy；exact georeferenced field vectors；unbiased full-window means from informative missingness。

2. 真实视频完整处理

| video_id          |   decoded_frames |   actual_time_support_s |   motion_processed_pairs | source_alignment                           |
|:------------------|-----------------:|------------------------:|-------------------------:|:-------------------------------------------|
| cldrivon_131423   |              328 |                10.8981  |                      327 | CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT |
| cldrivon_132139   |              326 |                10.8305  |                      325 | CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT |
| cldrivon_132407   |              153 |                 5.06224 |                      152 | CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT |
| cldrivon_134526   |              253 |                 8.39821 |                      252 | CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT |
| republique_131000 |             1677 |                55.855   |                     1676 | CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT |
| republique_133000 |              402 |                13.3633  |                      401 | CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT |
实际总支持 104.407356s，原源项目约10.17s之外增加约94.240689s的像素运动支持；不能称为等量新增可信物理速度。

3. 源项目语义修复

| project_id        |   GRID_MISMATCH |   ZERO_AMBIGUOUS |   VERIFIED_UNCHANGED |   UNRESOLVED |   DOCUMENTED_MODIFIED |   REFERENCE_ONLY |   TIME_MISMATCH |
|:------------------|----------------:|-----------------:|---------------------:|-------------:|----------------------:|-----------------:|----------------:|
| cldrivon_131423   |               0 |            15927 |                  848 |            0 |                     0 |                0 |               0 |
| cldrivon_132139   |               0 |             3185 |                  412 |            3 |                     0 |                0 |               0 |
| cldrivon_132407   |               0 |             4149 |                 1332 |            0 |                     0 |                0 |               0 |
| cldrivon_134526   |               0 |             1022 |                 9098 |            0 |                     0 |                0 |               0 |
| republique_131000 |               0 |            55692 |                18484 |          140 |                     0 |                0 |               0 |
| republique_133000 |               0 |             5579 |                 1231 |           75 |                     0 |                0 |               0 |
31405条保留为逐向量身份核验的来源参考，218条未解释差异保留Q；零值歧义保持NaN，不以整项目少数差异否决其余向量。手工组合平均设置不证明全部逐帧差异来自人工编辑。

4. 城市空间与事件时序

实际 IGN LiDAR HD 高程服务采样为2m规则网格；并非原生0.5m瓦片。BD TOPO道路/建筑来自实际WFS响应。模型局部坐标精确仿射到EPSG2154。现场局部测量坐标与EPSG转换未建立，只提供街道级关联；文件名时钟为离散回访线索，不伪造UTC或时钟误差。共同空间支持见spatial/local_support_overlap.csv，明确为局部网格单元非真实水面。

5. 非稳态水动力

| hydraulic_scenario_id   |   duration_s |   cells |   runtime_s | split                                   |
|:------------------------|-------------:|--------:|------------:|:----------------------------------------|
| C_H01                   |           20 |    1033 |     1.17664 | failed_static_initialization_diagnostic |
| C_H02                   |          180 |    1033 |     3.23431 | development                             |
| C_H03                   |          180 |    1033 |     4.91616 | physical_control                        |
| C_H04                   |          180 |    1033 |     4.71107 | development                             |
| C_H05                   |          180 |    1033 |     4.28169 | independent_hydraulic_test              |
| C_H04_BG                |          180 |    1033 |     3.95988 | development                             |
| C_H05_BG                |          180 |    1033 |     3.72434 | independent_hydraulic_test              |
| C_H01_CENTROID          |           20 |    1033 |     1.33335 | corrected_static_control                |
5个独立参考情景中包含2个不同非稳态边界历史，另有2个独立偏差背景和3个数值敏感性运行。原始静水初始化产生了非静水流动，原结果保留；修正为质心初始化的控制湿域速度最大约1.38e-12m/s，详见validation/lake_initialization_root_cause.json。真实城市地形/建筑约束不代表2024事件重演。粗网格与细网格差异、质量守恒残差及近干区敏感性完整保留，见validation/hydro_convergence_metrics.csv。

6. 移动视觉

48段实际三维生成视频、624帧；不同阶段按真实模拟时间保留间隔。相机位姿、粒子RK2、深度、可见性和两个非加性投影反事实均保存。自动基线只读压缩视频与初始静态度量地图，使用明确名义水面假设，不读取未来参考位姿。u_surface=u_bar仅为合成输运假设。实际误差见validation/moving_camera_metrics.csv；静水结果不被强制归零。真实街道路缘高程无资料，未伪造。

7. 异步重建

20种输入任务，40组因果/离线预测集合，320条方法评价；A理想与B影像估计分别保存。已知湿域属于任务提供几何，不是推断洪水范围。独立H05外部水动力记录的重访共同支持：
| input_type        | method                  |   cross_input_common_n |   cross_input_common_EPE_m_s |
|:------------------|:------------------------|-----------------------:|-----------------------------:|
| A_IDEAL_GEOMETRIC | background              |                   2198 |                     0.291749 |
| A_IDEAL_GEOMETRIC | nearest                 |                   2198 |                     0.385425 |
| A_IDEAL_GEOMETRIC | idw                     |                   2198 |                     0.38716  |
| A_IDEAL_GEOMETRIC | rbf                     |                   2198 |                     0.351369 |
| A_IDEAL_GEOMETRIC | spacetime_idw           |                   2198 |                     0.375087 |
| A_IDEAL_GEOMETRIC | temporal_linear         |                   2198 |                     0.447715 |
| A_IDEAL_GEOMETRIC | background_update       |                   2198 |                     0.215652 |
| A_IDEAL_GEOMETRIC | quality_weighted_update |                   2198 |                     0.290004 |
| B_IMAGE_ESTIMATED | background              |                   2198 |                     0.291749 |
| B_IMAGE_ESTIMATED | nearest                 |                   2198 |                     0.607029 |
| B_IMAGE_ESTIMATED | idw                     |                   2198 |                     0.425688 |
| B_IMAGE_ESTIMATED | rbf                     |                   2198 |                     0.463382 |
| B_IMAGE_ESTIMATED | spacetime_idw           |                   2198 |                     0.498788 |
| B_IMAGE_ESTIMATED | temporal_linear         |                   2198 |                     0.661105 |
| B_IMAGE_ESTIMATED | background_update       |                   2198 |                     0.271613 |
| B_IMAGE_ESTIMATED | quality_weighted_update |                   2198 |                     0.29084  |
全部预测、目标、输入、缺失和失败状态实际可读取。空间方法的时间选择、线性时间插值及离线未来使用范围均在代码/输入中显式。不能用正向收益期待替代真实结果。

8. 技术验证和数据增量

| contribution   | status            | increment                                                                                                   | limit                                                                                         |
|:---------------|:------------------|:------------------------------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------------------|
| C1             | SUPPORTED_LIMITED | all 3133 native raw intervals pixel motion; source vector actual-PTS linkage, conditional statistics        | new DLT short-time physical accuracy not established                                          |
| C2             | SUPPORTED_LIMITED | real/source/numerical/rendered reference classes, local CRS/time semantics and source member hashes unified | field vectors remain author local, not exact city coordinates                                 |
| C3             | SUPPORTED_LIMITED | per-vector semantic failures, temporal support, geometric sensitivity and actual risk-coverage              | no probabilistic confidence calibration in real domain                                        |
| C4             | SUPPORTED_LIMITED | actual rendered image-to-observation-to-async heldout tasks; development-only residual model                | numerical/render target with surface=depth-average assumption; no actual city mobile dense GT |
新增价值来自数据和可复算任务，不是宣称首次短窗测速或首次公开水动力影像。

9. Scientific Data准备度

目前可以支持来源清晰、质量/失败保留的二次视觉产品和城市地理约束合成移动基准。尚不能支持真实城市瞬时密集水面速度真值、真实车辆运动反演精度或2024事件水动力重构。核心实景新D​​LT速度存在明显参考不一致，必须限制为诊断Q。投稿前需按实际论文主张补充同采集的物质轨迹、几何及参考支持；不以主观9分或检查数替代科学证据。

10. 生产规模与资源

{
  "current_working_bytes_excluding_packages": 579544330,
  "actual_hydraulic_npz_bytes": 41510777,
  "actual_motion_bytes": 260995270,
  "actual_reference_solver_runtime_s": 27.33744610004942,
  "hydro_run_count_for_scaling": 8,
  "per_clip_mean_storage_bytes": 5437401.458333333,
  "independent_simulation_scaling": "count new hydraulic boundary histories separately from camera derivatives",
  "new_100_hydraulic_records_estimated_solver_seconds": 341.71807625061774,
  "new_100_clips_estimated_bytes": 543740145,
  "solver_runtime_scope": "8 primary/background/failed-control rows; excludes 3 sensitivity runs and rendering/benchmark time",
  "storage_method": "actual files, no raw-video PNG explosion; package staging may temporarily add twice selected release size"
}
远端仅提供固定输入、独立环境、批次/失败隔离及校验方案，本轮未启动远端全量生产。

11. 交付与复现

候选包及限定子集在release目录；使用run_city_production_v11.py --verify-only进行本地数值验收；对ZIP使用python -m scripts.city_production_v11.verify_science --zip <实际文件>。独立隔离结果见validation/release_isolation_verification.json。metadata/data_dictionary.yaml与value_provenance_registry.json说明每项数据物理语义、时空支持、来源关系和未知误差；--explain-record可查询单条记录。

12. 最小剩余证据及Git

新现场短时物理速度需要可核验控制点/水面几何、静态相机或可靠运动分离，以及同帧物质轨迹或对应仪器支持；无需无限增加相同软件参数试验。只有提出精确跨视频地理/时钟联合主张时才必须补齐其测量链。Git真实提交和推送结果记录于git_sync_receipt.json，未公开存档不虚构DOI。
