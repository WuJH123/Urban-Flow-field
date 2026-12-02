# HydroFlow-Bench v1.0 本地科学验证

本入口执行有限科学验证，不启动全量生产。历史v0.1/v0.2/v0.3保持原样，新结果写入`local_validation_v1/`。本轮决策根据实际产品而非统一像素/覆盖率硬门槛。

## 环境

主环境使用Python及`requirements-local-validation.txt`。本地实际主解释器为Python3.14，ANUGA4.2.0使用独立Python环境：

```powershell
Set-Location "E:\城市流量场重建"
uv venv --python 3.11 .venv-hydro-v1
uv pip install --python .venv-hydro-v1\Scripts\python.exe anuga==4.2.0
```

Linux默认使用`.venv-hydro-v1/bin/python`，也可通过`HYDROFLOW_ANUGA_PYTHON`指定。生成与验收程序均使用相对于仓库根目录的路径，支持Windows中文路径。

## 实际执行入口

```powershell
.\.venv-pilot\Scripts\python.exe run_local_validation_v1.py --config configs/local_validation_v1.yaml --stage all --storage-budget-gb 10 --workers 3 --resume
.\.venv-pilot\Scripts\python.exe run_local_validation_v1.py --config configs/local_validation_v1.yaml --stage all --offline --resume
.\.venv-pilot\Scripts\python.exe run_local_validation_v1.py --verify-only
.\.venv-pilot\Scripts\python.exe run_local_validation_v1.py --inventory-only --offline
.\.venv-pilot\Scripts\python.exe run_local_validation_v1.py --stage P03 --offline
```

P00冻结/旧数组复算；P01下载和实际校验；P02现场项目处理；P03真实审核接入；P04三维运动和2D回归；P05水动力；P06修正RK2配对；P07路径重建；P08外部资格；P09统一接口；P10质量；P11文献/认证；P12图件；P13独立验收和发布包。

`--storage-budget-gb`控制新增核心下载预算，`--download-budget-gb`为其下载专用别名。它不是科学闸门，也不静默删历史诊断文件。最终占用及采样峰值分别记录。`--workers`约束下载并发，求解器使用单OMP线程；不并发启动重复的同一生产任务。

阶段缓存基于配置、代码和产物签名。人工审核文件的变化自动使P03缓存失效。源文件在P01逐字节校验。新的科学标准/算法修改会使阶段缓存失效，不使用旧PASS字段代替实际数组复算。P13每次执行独立复验。已有错误诊断保留；不按最终误差挑选最有利的结果。

从全新仓库进行全部历史回归还需要固定DOI的已有v0.2/v0.3输入，来源在既有下载配置及本轮`metadata/source_file_inventory.parquet`。其中P03原始图像重提取、P04的真实Liège/Bodart二维回归使用这些明确的历史数据；它们不属于无需下载数据就可运行的合成模块。限定远端合成生产可以只执行P04的三维模块（`python -m scripts.local_validation_v1.motion`及`pose_klt`）、P05、P06、P07。

## 独立发布包核验

候选包包含实际衍生数组、图像输入/参考、参考配对、源单位/尺度材料和独立脚本；无需访问本机旧目录即可读取、检查SHA256并复算关键误差。

```text
python -m scripts.local_validation_v1.verify_science --root <newly-extracted-package-root>
```

qualified子集仅认证生成/数值/R/Q范围，故不包含现场与人工实验数据；不要求其中出现已排除的数据。验证程序不读取生产程序的PASS字段。

## 证据解释

人工审核属于视觉B参考，共享标定且无重复标注时不制造标注误差区间。现场源项目存在统计/过滤器差异，故不标为高精度物理真值。三维生成数据包含真实透视和遮挡，但不等于真实移动城市相机。ANUGA深度平均速度用于粒子水面运动是明确的生成假设。重建输入给定数值湿域，评价速度而非联合湿域恢复。当前实际图像更新未改善独立模型背景，负结果保留。

最终查看`reports/local_validation_execution_report_zh.md`、`reports/local_preproduction_decision.json`、`reports/production_whitelist.csv`和`validation/release_isolated_verification.json`。Git只同步代码、配置、测试和小报告，数据包在本地准备，不虚构DOI或已公开存档状态。
