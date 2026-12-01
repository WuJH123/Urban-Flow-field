# HydroFlow-Bench v0.1 实际执行报告

决策：**GO_CONDITIONAL**。不允许启动全量科学数据生产。

Bodart 固定2×2 m局部区域、OpenPIV、未用于调参的留出时段：幅值相对偏差中位数 -0.830%，EPE 0.0780 m/s，小于1 px的端点误差比例 88.08%，有效覆盖 79.89%。
这是在明确参考配对约定下的试验结果；与原文的空间范围、Fudaa-LSPIV算法、搜索窗口及筛选规则不同，不能声称精确复现原论文。

0.5秒候选流场：幅值偏差中位数 -1.149%，EPE 0.0627 m/s。

稀疏重建已运行 96 组设置，包含参考场稀疏化及视觉端到端两类试验。测试只使用未输入插值的有效参考位置；空间插值在完全缺测时间层不能预测，覆盖率与误差共同报告。

Leitao：实际生成像素运动诊断与原作者SSIV/雷达对比；新流程的m/s及独立仪器误差未建立，状态BLOCKED。没有用雷达反推尺度，没有拟合参考时间使RMSE最小。

时间审计：PyAV在同一次解码中保存图像哈希、PTS、time_base和packet位置。不同城市文件PTS间隔呈不同规律，不能将帧索引/fps作为物理时间。此为媒体时间审计，不是采集时钟校准。

发现并隔离了前期工程问题：E1_Cam2原始时间列名为time_s而非t_s，旧预处理会漏记该时间列。旧成果未覆盖，本轮新增读取器和回归测试保留了原始时间。

WASHTREET：仅经HTTP Range取必要压缩包成员，逐成员CRC和本地SHA256核验；未声称验证整个远程ZIP的MD5。处理有/无示踪物两次独立实验的连续51帧短样本，形成2秒候选时序场。原始80mm/h标定短片仅用于几何链审计，不与30mm/h动态试验混为同次实验。

尚未证实的环节：透视水面高程、v3精确参考时间边界、真实雷达观测算子、WASHTREET全球坐标原点/原始动态视频配准、水面与反射遮挡人工复核。相应产物只作为candidate，未发布统计置信区间。

创新证据：短窗与逐对速度、实际时间支持、显式质量/缺测、同源参考去重、无泄漏稀疏重建及失败诊断均来自真实计算；独立城市水动力验证和全原始图像链仍无充分证据。

## 科学闸门

| 闸门 | 状态 | 原因 |
| --- | --- | --- |
| G0 | PASS | Pinned original inputs, source hashes, configuration and sample registry exist |
| G1 | BLOCKED | Same-decode PTS and orthographic calibration pass; perspective water plane, city geometry/capture clock and radar footprint remain unidentified |
| G2 | PASS | Case1 particle numerical pilot thresholds passed under declared forward interval convention; exact original paper reproduction and v3 boundary convention not independently certified |
| G3 | BLOCKED | Leitao new estimates lack independently defined scale, sensor observation support and clock mapping. Published SSIV/radar comparison is descriptive only. |
| G4 | PASS | At least one candidate short window meets internal numerical criteria; WASHTREET temporal novelty remains candidate, not independently validated |
| G5 | PASS | Reference-only and visual end-to-end masked benchmarks run; prediction coverage and heldout counts reported. Single water component and one simulation only. |
| G6 | PASS | Parquet/Zarr candidate products and independent reader are available; publication-ready status not implied |
| G7 | PASS | Six computed-result figures including explicit blocked physical claims |
| G8 | PASS | Evidence-based production decision explicitly excludes full-scale production |

WASHTREET原始短片几何诊断：20个候选网格对应点，留出重投影RMSE为29.57px；对应点编号仍需独立复核，未通过标定精度目标，不作为已验证尺度。

## 三个合成场景的留出结果

| 场景 | 方法 | 幅值相对偏差中位数 (%) | EPE (m/s) | 有效覆盖率 |
| --- | --- | ---: | ---: | ---: |
| 01_particles | openpiv | -0.830 | 0.0780 | 79.89% |
| 01_particles | farneback | -6.463 | 0.1469 | 88.92% |
| 01_mesh | openpiv | -6.024 | 0.2135 | 32.64% |
| 01_mesh | farneback | -99.488 | 1.5188 | 90.84% |
| 02_cloudy | openpiv | 11.013 | 0.4769 | 40.12% |
| 02_cloudy | farneback | 14.804 | 0.4636 | 80.26% |

透视02_cloudy结果依赖未确认的水面高程，只是敏感性情景；不可列为通过物理精度验收。网格外观与Farneback失败结果均保留。

## 复现

```powershell
.venv-pilot/Scripts/python run_pilot.py --config configs/pilot_v01.yaml --stage all --resume
.venv-pilot/Scripts/python run_pilot.py --config configs/pilot_v01.yaml --verify-only
.venv-pilot/Scripts/python -m pytest tests -q
```

来源：Bodart https://doi.org/10.5281/zenodo.6956608 与 https://doi.org/10.1029/2022WR032251；Leitao https://doi.org/10.5281/zenodo.1256007；WASHTREET https://doi.org/10.5281/zenodo.3239401 。原始数据保持CC BY 4.0；本报告不赋予视觉估计与仪器参考相同证据等级。
