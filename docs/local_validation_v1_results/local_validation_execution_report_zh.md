# HydroFlow-Bench v1.0 本地科学验证执行报告

## 1. 总科研决策

**GO_LIMITED**。实际跑通了真实城市现场资料资格核验、人工短时参考、三维移动相机生成参考、非稳态水动力—视觉配对和路径约束异步重建。链条各模块的证据性质不同，尚未构成真实移动城市相机的独立物理精度闭环。

允许范围限于已声明的合成/数值参考、R重建评价与Q失败质量产品；真实现场物理速度保留为条件估计和诊断，不能宣传为高可信真值。没有启动本地或远端全量生产，也没有虚构公开数据DOI。

## 2. 实际数据获取

核心固定版本下载36个文件，1,861,548,246字节：Rive-de-Gier 15个，BFHGO3 21个；原始字节、仓库校验和及本地SHA256可追溯。实际获取6个原始现场视频及6个对应项目。MARV另获取元数据与ADCP小文件，影像像素未获取，不能写成已完成MARV测速。Dataverse原表格与入库.tab体积不同，按format=original及原始校验核验。归档大文件的实际HTTP206续传及最终MD5留有日志。

证据：`metadata/source_file_inventory.parquet`、`metadata/MARV_file_inventory.csv`、`logs/republique_range_recovery.json`。

## 3. 真实城市洪涝观测

事件为2024-10-17 Rive-de-Gier，两条街道。文件名时钟可以支持相对回访描述，时区及精确绝对UTC未知；源项目图像与原视频精确裁剪时刻未完成锚定。以项目实际图像数量和源帧间隔报告支持，绝不以原视频总长度替代测速支持。

|项目|帧对|实际支持(s)|接受覆盖率|留出标定RMSE(px)|与源视觉统计EPE(m/s)|
|---|---:|---:|---:|---:|---:|
|cldrivon_131423|55|1.833|28.77%|7.973|2.6598|
|cldrivon_132139|24|0.800|76.06%|3.660|0.3421|
|cldrivon_132407|27|0.900|22.93%|14.513|1.8050|
|cldrivon_134526|40|1.333|68.33%|6.269|0.5314|
|republique_131000|132|4.400|7.26%|572.345|15.9751|
|republique_133000|27|0.900|25.55%|350.127|20.0785|

这些误差不是独立物理仪器误差。源统计采用相同源选择帧对，但新方法没有完全复现源搜索方向及所有过滤器；部分控制点几何约束有限。没有用源速度反调尺度或选择最有利控制点。所有六个候选均不认证为高准确现场物理产品；保留V1条件数值和Q诊断，避免将高覆盖误当高精度。

`field/field_revisit_analysis.csv`保留同街回访及源坐标邻近关系，不拼接成同步瞬时二维场。源仓库已包含逐帧对速度，新增逐时输出本身不能被当作首次数据创新。

### 作者校正继承型现场产品（与新DLT/NCC分开）

直接读取原作者过滤后的物理向量，逐向量核验它与原始像素位移、源GSD和源dt的对应关系。没有用速度参考拟合比例或时钟。通过者可作为V1继承型条件视觉观测；这是格式/单位和来源一致性，不是独立物理精度。

|项目|帧对|支持(s)|非零接受覆盖率|单位换算最大差(m/s)|
|---|---:|---:|---:|---:|
|cldrivon_131423|55|1.833|5.06%|0|
|cldrivon_132407|27|0.900|24.30%|0|
|cldrivon_134526|40|1.333|89.90%|0|

另外三个项目的原始/过滤向量不满足此对应检查，原因及首个差异位置保留在`validation/source_inheritance_failures.json`，不能无依据混用版本。源双方分量为零的记录按含义不明的拒测/缺失处理，不当作静水真值。继承型产品保留原作者尺度/过滤及水面假设限制，不宣称新生成了原仓库没有的逐帧对速度。新增价值集中于统一参考关系、时间支持和可复算接口。

## 4. 真实短时视觉参考

实际24次保存、去重21条人工审核物质轨迹，1位审核者、1次采集、2片段。105个区间仅10个不同物理帧间区间，时间并集0.40s，非105独立采集。参考速度中位数0.2324m/s。

既有网格匹配10/105，EPE=0.08737m/s；人工起点局部NCC接受45/105，EPE=0.10100m/s。共同10区间内两者EPE分别0.08737和0.08745m/s。人工终点不参与NCC匹配，局部窗口定位是人为给定条件。共享原相机/0.1m水面模型，标注重复误差UNKNOWN，属于B视觉参考，非V3仪器真值。

## 5. 三维移动相机验证

实际8个三维生成场景，真实透视、遮挡和物质轨迹。原ORB/PnP失败结果完整保留；KLT/PnP因果滤波使用已知初始度量静态地图，而非未知尺度自由单目系统。M07/M08为新增冻结相机路径留出，仍共享同一运动场，不是独立水动力实验。

|KLT场景|不补偿EPE(m/s)|已知位姿EPE(m/s)|自动补偿EPE(m/s)|
|---|---:|---:|---:|
|M02 静水移动|0.09905|0.04614|0.49885|
|M07 路径留出|0.20166|0.06035|0.07687|
|M08 转向留出|0.25261|0.05794|0.06948|

因此自动补偿有条件改善，同时静水移动失败。无尺度单目物理速度不可辨识，通过联合缩放场景与相机平移产生相同投影的实际检查说明。2D变换回归使用明确添加的静态标记边框，不冒充真实三维移动相机。未运行RAFT或大型网络训练。

## 6. 非稳态水动力和视觉配对

实际ANUGA4.2.0/DE1：LAKE平衡、S01/S02/S03、独立扰动S02_BACKGROUND及网格/输出间隔敏感性。粗网格1156单元、细网格4620；S01–S03各20s、0.2s输出。原始双精度质量收支残差约1e-15m³；从发布float32数组独立复算使用量化误差上界，不能宣传存储数组达到双精度残差。

原封断言的上游干床溃坝测试实际通过178.255s，打印的速度误差全部保留，不能由水位/动量断言通过推断所有速度精度通过。S02网格细化速度差异约0.08849m/s、水深RMSE0.01222m；输出间隔差异约0.000376m/s，这不是CFL收敛证明。

BFHGO3实际表格支持实验水位/流量/源视觉速度，但没有原始视频，且MURI实验布局与本地12×4m原型不同，不计算不匹配的实验RMSE。

同一个S02参考实际渲染FIXED/FORWARD/TURN三条相机路径，共51帧、0.4s支持。非自治RK2时刻错误已修复并逐步独立复算；旧结果在本地标为不合格诊断。粒子采用u_surface=u_bar仅作为生成假设，不是实测水面/深均转换关系。

## 7. 异步移动观测与重建

初始6种基线预先列入配置；background_update为回顾性标准残差基线。S02是已暴露的回归样本，不以这些结果宣称盲测算法增益。图像NCC窗口提供局部影像运动，而评价目标是数值单元位置的区间平均深均速度；粒子路径、窗口和单元支持差异也是误差来源，不将其当作支持完全一致的仪器精度。实际168组：A理想几何观测、B图像估计；随机、单路径、交替异步路径和三种深度可见性假设；7基线、因果/离线模式。输入与目标文件分离，观察可用时刻为帧对结束，数值主湿域作为明确给定输入。遮挡、视锥及路径来自实际生成相机；不宣称真实车辆可通行规律。固壁线段约束及平行边界漏洞已测试修复。

以下为B图像因果结果，共同有效支持比较：

|机制|共同留出数|独立背景EPE|图像空间IDW EPE|图像+模型更新EPE|
|---|---:|---:|---:|---:|
|R01_RANDOM|7386|0.0877|0.1910|0.1209|
|R02_SINGLE_PATH|5224|0.0932|0.2152|0.1369|
|R03_ASYNC_PATHS|5445|0.0921|0.2335|0.1616|
|R04_DEPTH_0.08|5552|0.0921|0.2317|0.1572|
|R04_DEPTH_0.15|5445|0.0921|0.2335|0.1616|
|R04_DEPTH_0.25|5445|0.0921|0.2335|0.1616|

单位m/s。**当前图像观测在0/6个因果机制上改善背景**。虽然优于简单空间IDW，但相对于独立扰动水动力模型出现退化。理想A观测与实际B观测分开报告，不能用理想A增益证明实际视觉状态估计有效。

### 水动力—图像—异步输入的独立接口复算

独立程序直接从原水动力输出的三个采样点重建区间目标，并只使用图像NCC、估计位姿、初始度量地图和名义水面重建实际B类输入；核验路径交替、单位、节点及可用时间，未读取未来真实相机位姿来重建观测。所有接口数值一致，不存在以真实速度冒充图像输入的现象。

|场景|观测向量区间|观测EPE(m/s)|同观测位置背景EPE(m/s)|优于背景的观测比例|估计终点落入固体|
|---|---:|---:|---:|---:|---:|
|B_IMAGE_ESTIMATED_R02_SINGLE_PATH|2912|0.12838|0.07615|31.90%|53|
|B_IMAGE_ESTIMATED_R03_ASYNC_PATHS|2688|0.16031|0.07706|26.15%|48|

因此当前观测本身已比背景更嘈杂，不能把无增益归结为没有连接计算链。终点落入已知固体是额外几何拒测标记，保存在`quality/mobile_observation_geometry_qc.parquet`；其生成不使用目标速度。原冻结噪声输入及168组结果保持原样以供回归，不能把这些噪声观测称为V2合格物理测量，也不事后删除不利样本制造增益。接口审计与误差归因见`validation/end_to_end_interface_audit.json`和`observation_background_error_decomposition.csv`。

## 8. C1–C4数据增量

- C1：SUPPORTED_LIMITED。6 real flood video/project pairs and conditional short source-image products; 21 human lab trajectories。限制：field metric accuracy not established; source already supplies per-pair vectors。证据：`field/field_native_velocity.zarr; fixed/reviewed_tracks.parquet`。
- C2：SUPPORTED_LIMITED。8 genuine 3D kinematic camera cases and explicit still-water/future-pose/scale controls。限制：known initial metric static map; no actual moving city camera。证据：`motion/M*/reference.npz; metrics_klt.csv`。
- C3：SUPPORTED_LIMITED。3 transient hydraulic cases plus one equilibrium test and one background; S02 paired with 3 paths。限制：surface relation imposed; mesh sensitivity .0885m/s, experiment geometry different。证据：`transient/hydro_reference.zarr; coupled_rk2/*/reference.npz`。
- C4：SUPPORTED_LIMITED。168 actual path/random/depth-obscuration reconstruction trials, separate A/B and causal/offline。限制：one reference hydraulic scenario; B observations do not improve model background in current results。证据：`reconstruction/reconstruction_predictions.zarr; *_inputs.npz; *_reference.npz`。

## 9. Scientific Data审稿级评价

最强的实际增量是可审计三维物质/相机运动参考、非稳态生成配对、路径异步输入/目标及失败基线。现场资料证明真实城市事件存在，但高误差条件场不能当作高质量密集监督。训练适用性限于已知生成域；真实现场与有限人工轨迹适于诊断/评价，不代表移动城市相机泛化。

技术验证与证据语义已有实物支撑，但真实移动城市观测、代表性独立水动力范围、现场条件标定及长期开放存档仍不足。**目前不建议直接以高精度真实城市瞬时流场数据集投稿**。期刊强调技术质量、充分描述和可获取复用，不以本项目内部像素/覆盖率门槛作为官方录用条件。官方依据见`literature/primary_evidence_registry.csv`。

## 10. 存储和远端生产

实际分类占用见`storage_by_category.csv`，逐场景视频和参考实测容量见`storage_forecast.json`。全历史会话空间峰值未测量，不虚构；统一入口运行期间的采样峰值见`logs/latest_cli_run.json`。没有将GPU存在写成已运行深度学习算法。

远端方案为AUTHORIZED_LIMITED，限定合成/数值/R/Q范围；按独立水动力情景分批，而不是靠相机外观变体虚增情景数。实际未启动正式生产。

## 11. 独立科学闸门、交付与复现

数组重算一致性检查521项，失败0项。工程核验不替代物理精度。

|闸门|状态|判断|实际证据|
|---|---|---|---|
|G0|PASS|Core source license, version and SHA256 present; raw bytes rechecked where available, derived package hashes checked separately|metadata/source_file_inventory.parquet; release_manifest.json|
|G1|PASS_LIMITED|Real city event established, source-scaled estimates conditional; substantial mismatch and geometry/time limits prevent accuracy certification|field/*/field_reference_arrays.npz; field_video_project_crosswalk.csv|
|G2|PASS_LIMITED|Actual human review, one reviewer and two short clips; not independent instrument truth, uncertainty unknown|fixed/human_review_snapshot.json; validation/manual_reference_independent_verification.json|
|G3|PASS_LIMITED|Exact 3D generative reference verified, both still/moving water tested. Automatic estimates fail some cases; no real mobile city camera|motion/M*/reference.npz; evaluation_arrays*.npz|
|G4|PASS_LIMITED|Actual solver and upstream analytical test; meaningful mesh sensitivity and no geometry-matched experimental validation|transient/*boundaryfix.npz; hydro_convergence_metrics.csv; logs/anuga_official_validation_final.log|
|G5|PASS_LIMITED|Corrected RK2 pairing actually recomputed; surface=depth-average is generative assumption, not measured physics|transient/coupled_rk2/*/reference.npz|
|G6|PASS_LIMITED|Actual path frustum/visibility and heldout targets. Image observations do not improve independent background in current tests|reconstruction/*_inputs.npz; *_reference.npz; reconstruction_predictions.zarr|
|G7|PASS_LIMITED|Errors/rejects/unknown uncertainty retained; field topology and real-domain probability calibration not established|quality/*; metadata/product_level_certification.csv|
|G8|PASS_LIMITED|Targets separate from model inputs; current development exposed historical cases; added camera holdouts not independent hydrodynamics|reconstruction/reconstruction_splits.json; validation/leakage_audit.json|
|G9|PASS_LIMITED|C1–C4 have actual products with limited scope; source field already contains per-pair visual vectors|reports/scientific_novelty_evidence.csv|
|G10|PASS|Actual isolated candidate array/manifest recomputation and qualified scoped checks|release/release_manifest.json; validation/release_isolated_verification.json|
|G11|PASS_LIMITED|Portable derived-package verification and synthetic scoped production; legacy raw-regeneration prerequisites separately documented|configs/local_validation_v1.yaml; run_local_validation_v1.py; requirements-local-validation.txt|

14项任务均有PASS、PASS_LIMITED或BLOCKED解释；MARV外部影像/仪器比较明确BLOCKED。8张实际SVG/PDF/PNG及源表在`figures/`。候选包与合格限定子集在`release/`；新目录解压核验见`validation/release_isolated_verification.json`。Git真实提交和推送见`reports/git_sync_receipt.json`。

复现：

```text
python run_local_validation_v1.py --config configs/local_validation_v1.yaml --stage all --offline --resume
python run_local_validation_v1.py --verify-only
python -m scripts.local_validation_v1.verify_science --root <extracted-package>
```

首条完整历史复现需要原始固定DOI文件和已有v0.2/v0.3回归数据；独立包验收无需隐藏旧目录。ANUGA使用独立环境，支持环境变量HYDROFLOW_ANUGA_PYTHON。细节见`docs/local_validation_v1_usage_zh.md`。

## 12. 最终科学边界与最小剩余证据

没有真实行车记录仪；没有真实移动城市相机独立验证。现场与实验图像所得为视觉估计，三维相机参考为生成数据，ANUGA为深均数值模型，补全为预测R。真实现场准确性和视觉增益不足不是通过增加相同软件运行次数可以解决的问题。

保留公开数据研究定位时，最小补充是：核验现场源图像时间裁剪、局部物理尺度/水面及物质运动证据；获取具备时间/尺度/参考支持的公开真实移动影像，或明确将移动部分限定为生成基准；增加独立水动力情景后再评价泛化。没有实际开展或虚构新的真实水力实验。
