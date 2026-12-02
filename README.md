# HydroFlow-Bench: first data acquisition pilot

最新阶段为v0.3科学前验验收及用户修订协议。原协议结果与修订结果分开保存；使用方法见[运行说明](docs/pilot_v03_usage_zh.md)。最新产品资格和限定生产范围以`pilot_v03/revised/reports/preproduction_acceptance_revised.json`和`production_whitelist.csv`为准。V0/V1/R/Q不应被解释为V2/V3物理真值；新增派生包尚未获得正式数据仓库DOI。

本仓库对应当前研究的第一步：下载、核验和整理 Leitão 城市径流与 Bodart 合成视频，建立后续二维水面速度生产所需的可追溯输入。研究框架见 [docs/research_framework_zh.md](docs/research_framework_zh.md)。

## 数据来源

| 数据 | 固定版本 | 原始体积 | 参考性质 |
| --- | --- | --- | --- |
| Leitão & Moy de Vitry | https://doi.org/10.5281/zenodo.1256007 | 1,246,152,780 bytes，18 文件、9 视频 | 雷达整体速度、水深、作者 SSIV 估计 |
| Bodart et al. | https://doi.org/10.5281/zenodo.6956608 | 192,824,106 bytes，4 文件 | 模拟二维速度、相机资料、案例及扩展视频 |

引用原作者数据与论文：https://doi.org/10.1016/j.jhydrol.2018.09.001 和 https://doi.org/10.1029/2022WR032251 。完整许可及作者元数据保存在 `data/metadata/*.json`，原数据保持原许可；下载代码不会将第三方开发库作为本项目代码上传。

## Windows 使用

在项目根目录 PowerShell 中运行：

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python scripts/download.py
.venv/Scripts/python scripts/process.py --sample-every 300
.venv/Scripts/python scripts/verify.py
```

还需将 FFmpeg 与 FFprobe 加入 PATH（本机已安装）。城市 AVI 含无法解码为图像的数据包，使用 FFmpeg 继续解码，采用 passthrough 输出，禁止补帧；FFprobe 逐帧时间另存于 `decoder_time_s`，异常保留在 `decoder.log`。容器计数与图像帧数的差额不应直接解释为真实丢帧。不能用解码后索引推断真实采集时间。

也可在安装依赖后运行 `.venv/Scripts/python run_pipeline.py`，依次完成下载、处理和验收；任何一步失败都会停止。

所有路径相对于脚本所在项目根目录解析，与调用终端的当前目录无关。需要足够空间保存原文件、解压资料和 PNG 样帧，建议至少 8 GB 可用。下载中断后重新运行相同命令；已通过源站 MD5 的文件会跳过，`.part` 支持 HTTP Range 续传。下载失败或完整性不符时退出报错，不发布不完整文件。可用 `--dataset leitao` 或 `--dataset bodart` 单独下载。

## 输出

- `data/raw/`：全部原始文件，不修改、不转码。
- `data/metadata/`：固定版本原站 JSON、MD5 与本地 SHA256 清单。
- `data/extracted/bodart/`：经路径安全与 ZIP CRC 核验的解压文件。
- `outputs/references/E*_Cam*.csv`：原始参考逐行转换，水深 mm 转 m，保留源行号；空值保持缺失。
- `outputs/references/bodart_world_vectors.npz`：作者各时间索引的 X/Y 与 vx/vy，单位 m、m/s，原始点序、有效性掩膜。未增加空间插值。
- `outputs/sequences/*/frames.csv`：全部实际解码帧、名义时间、解码器时间、亮度、模糊/纹理、过暗、饱和、相邻图像差异及质量位。
- `outputs/sequences/*/*.png`：每 300 帧一张原尺寸样帧，只用于检查；全部帧仍在原视频中。
- `outputs/catalog.json`：视频目录、帧数、分辨率与解码完整性。
- `outputs/verification.json`：源文件完整性与产物核验结果。

质量位为启发式筛查：1 低纹理/模糊、2 大面积过暗、4 大面积饱和、8 疑似重复；可以组合。它们不表示概率置信度，也不构成水面有效区域掩膜。

## 当前科研边界与下一步验收

这是原始数据处理版本，尚未完成 Pilot A/B 的物理精度验收，不是最终科学数据集。

Leitão 的 TXT 与同名 AVI 建立来源关联，但其 `t_s` 与视频起点、测量空间支持和水面/整体速度关系仍需核实。不能把整体速度广播为密集二维真值，也不能随意使用水面速度转换系数。

Bodart 的参考保存作者 `ref_velNNNN` 索引；索引到视频时间、视频首帧以及相机投影的配对关系尚需验算。相机文件保持原文，不能将透视案例当作统一米/像素尺度。扩展视频共用水动力模拟，不应跨训练/测试集合随机拆分成独立实验。

视频名义时间为 `frame_index / fps`，不承诺硬件绝对时间或传感器同步。原始容器声明的帧数可能包含损坏包，帧计数不符会记录在 `frame_count_anomalies`，完整性检查通过不代表视频无损或物理验证通过。相机运动、真实尺度、水面 ROI、遮挡标注和统计校准不确定性尚未生成，因此目录中的 `dense_metric_ground_truth_ready` 明确为 false。

下一步依次核实几何标定、参考时间偏移、测量空间支持，再运行测速与分层误差分析；之后才能冻结稀疏观测协议。所有视觉变体应按同一物理实验分组，禁止相邻时间窗或共用模拟泄漏。

GitHub 仅保存代码、研究框架与说明。原始数据和处理产物保存在本地，并由脚本重建，避免把 GB 级视频推入 Git。

## HydroFlow-Bench v0.1 物理可行性 Pilot

已新增并实际运行小范围科学数据试生产入口 `run_pilot.py`。本轮结论为 **GO_CONDITIONAL**，未通过全部独立物理验证，不启动全量科学数据生产。

实际结果、阻塞原因及证据见 [执行报告](pilot_v01/validation/pilot_execution_report_zh.md)、[科学闸门](pilot_v01/validation/scientific_gate_report.json) 与 [运行说明](docs/pilot_v01_usage_zh.md)。Bodart 粒子局部试验通过内部数值门槛；Leitao 新测速的仪器验证仍受独立标定/同步/观测支持限制；WASHTREET 已生成两组短时候选流场，原始几何链和独立精度尚未通过。

新增依赖单独记录在 `requirements-pilot.txt`。所有大型 Pilot 数据产物保存在本地 `pilot_v01/`，GitHub 仅发布代码、配置、测试、读取示例及脱敏报告。上文原始数据获取与预处理验收保留为历史阶段记录。

## HydroFlow-Bench v0.2 完整时序 Pilot

新增实际运行入口 `run_pilot_v02.py`，保留v0.1全部历史成果。WASHTREET两组1500帧序列各处理三块固定区域，生成相邻帧向量和0.5/1/2/5/10/60秒产品；增加Bodart Case1源参数750点基线、高程先验条件敏感性、Liège单一街段55秒结果、USGS替代参考审查及3360组可复算稀疏试验。

本轮仍为 **GO_CONDITIONAL**：同工况WASHTREET原始几何未过内部门槛，独立视觉—仪器配对仍阻塞；作者视觉均值、模拟参考和新视觉估计分开标记。参考原点冲突、低覆盖及拒测均保留实际证据，不把工程复算通过当成物理验证通过。

见[运行与读取示例](docs/pilot_v02_usage_zh.md)及本地 `pilot_v02/reports/`。派生数据和独立复算候选ZIP保存在本地 `pilot_v02/`；GitHub只提交代码、配置、测试、说明及小型验收记录。新代码许可见 `LICENSE-v0.2.txt`，派生数据许可及原作者引用保存在候选包中。

## HydroFlow-Bench v1.0 Local Scientific Validation

新增入口 `run_local_validation_v1.py`，连接真实Rive-de-Gier城市洪涝、人工审核的Liège轨迹、三维移动相机生成参考、ANUGA非稳态场与异步路径重建。实际科学范围与限制见[运行说明](docs/local_validation_v1_usage_zh.md)及本地 `local_validation_v1/reports/`。

当前范围为限定型视觉/生成基准：原作者校正向量继承与新DLT/NCC诊断分开；三维相机参考是合成数据；深均—水面关系仅用于生成假设。没有真实行车记录仪或真实移动城市相机独立真值，当前图像更新没有改善独立水动力背景模型。负结果、拒测和未知不确定性均保留。

代码、配置、测试及脱敏小报告进入Git；原始影像、大型数组和候选ZIP仅保存在本地，未宣称已取得新数据DOI或启动全量生产。
`v1.0` 脱敏科学验收记录见 [完整执行报告](docs/local_validation_v1_results/local_validation_execution_report_zh.md) 和 [产品认证范围](docs/local_validation_v1_results/production_whitelist.csv)。

## HydroFlow-Bench v1.1 Rive-de-Gier 单城市生产

新增 `run_city_production_v11.py`，处理六段完整城市影像、逐向量作者参考、IGN城市地形与建筑、独立非稳态ANUGA情景、三维生成移动相机及实际影像输入的异步重建。运行、单值溯源和独立复算见[使用说明](docs/city_production_v11_usage_zh.md)，实际结果见[科学执行报告](docs/city_production_v11_results/city_production_execution_report_zh.md)。

像素运动V0、作者标定继承V1、新DLT诊断Q、数值/渲染参考和重建R分别认证。三维生成参考采用明确的表面—深均速度假设，真实现场短时物理精度和真实车辆移动观测没有获得独立认证。支持与失败同时保留，不将高覆盖率、工程检查数量或局部正收益当作全域物理精度证明。

本地数据、质量数组和两个实际发布包位于 `city_production_v11/rive_de_gier/`；Git仅保存代码、配置、测试、许可和小型验收记录。新代码许可见 `LICENSE-city-production-v11.txt`，源数据许可分别保留，未虚构公开存档DOI。
