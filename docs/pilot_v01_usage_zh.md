# HydroFlow-Bench v0.1 Pilot

入口为 `run_pilot.py`；全部运行结果在 `pilot_v01/`，原有 `data/`、`outputs/` 和 `run_pipeline.py` 保留。

```powershell
Set-Location "E:\城市流量场重建"
python -m venv .venv-pilot
.venv-pilot/Scripts/python -m pip install -r requirements-pilot.txt
.venv-pilot/Scripts/python run_pilot.py --config configs/pilot_v01.yaml --stage all --resume
.venv-pilot/Scripts/python run_pilot.py --config configs/pilot_v01.yaml --verify-only
.venv-pilot/Scripts/python examples/read_pilot.py
.venv-pilot/Scripts/python -m pytest tests -q
```

需要先通过原始 `run_pipeline.py` 获取 Bodart/Leitao 文件。本机实际验证环境为 Python 3.14；不修改旧 `.venv`。完整环境锁定记录在 `pilot_v01/metadata/environment-lock.txt`。

支持 `--stage all`、`--stage resume`、`--resume`、`--verify-only`，以及逗号分隔阶段：freeze、align、geometry、timeline、velocity、perspective、masks、leitao、validate、sensitivity、reconstruct、washtreet、export、figures、gates、verify。核心速度缓存同时绑定输入、配置及实现代码哈希；阶段缓存绑定输入和整套 Pilot 代码。修改配置后不能沿用原结果作为同一冻结试验。

实现按职责分为：数值与匹配 `core.py`；单次解码/哈希 `io.py`；时间、参考、相机及合成测速 `pipeline.py`；真实像素诊断/稀疏重建 `experiments.py`；误差与参数敏感性 `validation.py`；按压缩包成员获取/处理 WASHTREET `remotezip.py` 和 `washtreet.py`；数据包/科学闸门 `products.py`；图件 `figures.py`；独立验收 `verify_physical.py`。

`software_products_verified=true` 与 `physical_validation_passed=false` 可以同时成立。后者必须在独立城市几何、时间配对、仪器支持、透视高程和人工水面审查等证据到位后重新评估。软件正常退出、图件可见或插值完成均不构成物理通过。

结果边界：固定局部 ROI 的短序列及单模拟内时间留出，不能宣称跨实验泛化；OpenPIV 与原文 Fudaa-LSPIV 的实现和搜索设置不同；Leitao 新产物仅有像素运动；WASHTREET 有/无示踪物是不同实验；原始标定短片是另外的80mm/h实验，不能与30mm/h短时速度拼成同一物理试验。

WASHTREET 只读取远程 ZIP 中必要成员：严格核验 HTTP Range、ZIP CRC、本地 SHA256。未下载完整 ZIP 时，不宣称整体归档 MD5 已通过。

不会提交原始视频、大型派生文件和本地环境。GitHub 仅收录代码、配置、测试、读取示例及脱敏报告。候选数据包应读取 `pilot_v01/release/README.md`、`data_dictionary.json`、`physical_validation.json` 及 `manifest.json`。
