# HydroFlow-Bench v1.1 单城市生产与复算

该入口完成有限的 Rive-de-Gier 城市资料生产，严格区分实际城市影像、作者来源视觉速度、地理约束数值情景、三维生成移动参考和重建预测。它不建立实景瞬时密集真值，也不将城市地形情景宣称为2024事件重构。

```powershell
Set-Location "E:\城市流量场重建"
uv venv .venv-city-v11 --python 3.14
uv pip sync --python .venv-city-v11/Scripts/python.exe requirements-city-v11.txt
# ANUGA4.2.0为独立环境；避免覆盖既有环境。
$env:HYDROFLOW_ANUGA_PYTHON = "E:\城市流量场重建\.venv-hydro-v1\Scripts\python.exe"
.\.venv-city-v11\Scripts\python.exe run_city_production_v11.py --stage all --resume --download-budget-gb 10 --workers 3
.\.venv-city-v11\Scripts\python.exe run_city_production_v11.py --verify-only
.\.venv-city-v11\Scripts\python.exe run_city_production_v11.py --inventory-only
.\.venv-city-v11\Scripts\python.exe -m unittest discover -s tests -p test_city_production_v11.py -v
```

生产目录默认 `city_production_v11/rive_de_gier`，可用 `HYDROFLOW_CITY_OUTPUT` 指向新目录。原始资料优先显式复用本地 `local_validation_v1/sources`；另可用 `HYDROFLOW_CITY_RAW` 指向包含 `sources/field` 和 `sources/experiment` 的根目录。全新环境则按固定文件URL、字节数和SHA256下载到新生产目录的 `source_cache`，不要求历史v1派生数组存在。配置中的历史几何回归记录已作为明确的固定输入保存，不能当成新增独立参考。

`--stage C00` 至 `--stage C10` 可独立执行。全部执行时单个失败写日志并继续可执行模块；依赖资料缺失的模块不能被视为通过。`--offline` 要求固定原始文件及官方GIS响应已缓存。缓存收据包含代码/配置、实际输入清单和输出内容哈希，科学认证与工程执行收据分开。

读取单条记录及来源：

```powershell
.\.venv-city-v11\Scripts\python.exe run_city_production_v11.py `
  --explain-record field/field_full_observation_points.parquet --index 0
.\.venv-city-v11\Scripts\python.exe run_city_production_v11.py `
  --explain-record field/field_full_metric_velocity.zarr `
  --group cldrivon_134526/A_AUTHOR_INHERITED --variable velocity --index 100,0,0
```

`metadata/data_dictionary.yaml` 描述变量和单位；`value_provenance_registry.json` 指向逐值支持链。Parquet记录具有视频/帧对/成员/代码/配置哈希。数组通过文件、组、维度索引、时间和场景/视频注册表定位。未知的物理误差使用null/UNKNOWN，不能由来源哈希推断其准确。

发布包解压到全新目录后，不依赖历史工作区：

```powershell
python -m scripts.city_production_v11.verify_science --root .
# 或直接校验ZIP，程序自行解压到全新临时目录：
python -m scripts.city_production_v11.verify_science --zip <实际ZIP路径>
```

若需要从包中重新生产，先安装锁定依赖，设置 `HYDROFLOW_CITY_OUTPUT` 为解压目录，并按固定清单获取未打包的原始视频及工程文件。包包含已捕获的官方GIS输入及必要派生产品；ANUGA须提供独立运行环境。本轮不会自动启动任何远端任务。

合格子集保留 V0像素运动、逐向量核验的作者继承V1、明确类别的数值/渲染参考和R任务。新的B几何物理速度为Q诊断，不进入限定物理速度子集。现场原始视频、人脸/车牌帧、用户审核者身份和大型原始归档不上传Git或打入公开包。
