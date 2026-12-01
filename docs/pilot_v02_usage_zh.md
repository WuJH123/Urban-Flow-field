# HydroFlow-Bench v0.2 科研试生产

工作目录为 `E:\城市流量场重建`。v0.1 历史文件保持不变；所有新数据、审查记录及发布包位于 `pilot_v02`。

本轮结论为 **GO_CONDITIONAL**。独立复算成功不代表真实物理验证通过。阅读 `pilot_v02/reports/task_checklist.csv` 和 `scientific_gate_report.json`，不要把 FAIL/BLOCKED 算作通过。

## 运行

在项目现有 Python 3.14 虚拟环境内执行；精确依赖见 `pilot_v02/metadata/environment-lock.txt`。

```powershell
.\.venv-pilot\Scripts\python.exe run_pilot_v02.py --config configs/pilot_v02.yaml --stage all --download-budget-gb 20 --resume
.\.venv-pilot\Scripts\python.exe run_pilot_v02.py --config configs/pilot_v02.yaml --verify-only
.\.venv-pilot\Scripts\python.exe run_pilot_v02.py --config configs/pilot_v02.yaml --stage all --offline --resume
```

可用 `--stage P00` 至 `--stage P12` 选择阶段。离线模式在 HTTP 会话层禁止网络；缓存同时核验输入内容、配置、代码及输出哈希。科学生产器绑定与 CLI 缓存分开：后续科学生产代码改变会失效相应生产器缓存；本轮像素元数据修复的等价迁移另有速度数组修复前后哈希记录。

## 直接读取真实产品

```python
from pathlib import Path
import xarray as xr
import numpy as np
import pandas as pd

root = Path(r"E:\城市流量场重建\pilot_v02")
ds = xr.open_zarr(root / "velocity_fields/washtreet_test4_upstream/openpiv/pairs.zarr")
print(ds.velocity.shape, ds.t_start.values[:3], ds.t_end.values[-1])
# velocity 为 m/s；原作者校正尺度和绝对轴向仍带报告中的限制。
speed = np.hypot(ds.velocity.sel(component="u"), ds.velocity.sel(component="v"))

window = xr.open_zarr(root / "velocity_fields/washtreet_test4_upstream/openpiv/window_1s.zarr")
print(window.velocity, window.support_fraction, window.valid_duration_s)

masks = xr.open_zarr(root / "masks/observability_masks.zarr",
                     group="washtreet_test4_upstream/openpiv")
vectors = pd.read_parquet(root / "native_vectors/washtreet_test4_upstream_openpiv.parquet")
```

1500帧、25Hz提供1499个相邻区间，即59.96s；末尾0.04s没有虚构。无效估计保持NaN。`valid`只表示视觉工程质控通过；`calibrated_acceptance`为-1时表示没有经过验证的风险迁移，0为校准规则拒测，1为校准规则接受。它不是统计置信区间。窗口产品保留原视觉掩膜，应结合独立风险标记和支持率使用。

主要产品包括：Bodart扩大正射区域、Case1源参数750点NCC基线及原始/过滤/时间平均评价、两种透视影像空间任务及原文高程先验条件敏感性；WASHTREET两组完整序列各三块区域；Liège BU/P1/A1单一街段55秒原始视频衍生结果；USGS约5秒像素/候选尺度诊断；3360组稀疏时空试验及其实际掩膜、观测、目标、预测。

Liège的实际BU/P1像素原点与说明PDF存在冲突；可见黄色标记支持左上原点的证据已保存，未使用速度误差选择方向。不同视点没有拼成同步全街区流场。

## 发布和验收

`HydroFlow-Bench-v0.2-candidate.zip` 包含派生数据、质量掩膜、参考与复算输入、图件、代码和精确清单。大型L0视频不重复封装，使用固定源DOI、版本、成员CRC/SHA获取。

```powershell
# 将ZIP解压至任意独立目录后，使用同一依赖环境运行：
python verify_release.py E:\独立解压目录
```

验收器不导入生产误差函数，独立重算关键误差、时间支持、源像素坐标和几何留出残差。最终ZIP校验回执放在包外 `pilot_v02/validation/release_reverification.json`，避免ZIP哈希自引用。

同工况WASHTREET原始几何仍未通过2px内部门槛，Leitão及USGS新视觉—仪器配对仍阻塞；Liège几何留出也有明确限制。Bodart原作者精确空间网格和v3参考时间约定尚未完全对应。不发布validated子集、独立真实瞬时精度或95%置信区间的无依据主张。

新v0.2代码采用 `LICENSE-v0.2.txt` 中的MIT许可，候选派生数据采用CC-BY-4.0并保留原作者归属；USGS政府作品与免责声明单独保留。大型数据和ZIP不推送GitHub。
