# Scientific Data 数据产品成熟度

## 8. C1–C4数据增量

- C1：SUPPORTED_LIMITED。6 real flood video/project pairs and conditional short source-image products; 21 human lab trajectories。限制：field metric accuracy not established; source already supplies per-pair vectors。证据：`field/field_native_velocity.zarr; fixed/reviewed_tracks.parquet`。
- C2：SUPPORTED_LIMITED。8 genuine 3D kinematic camera cases and explicit still-water/future-pose/scale controls。限制：known initial metric static map; no actual moving city camera。证据：`motion/M*/reference.npz; metrics_klt.csv`。
- C3：SUPPORTED_LIMITED。3 transient hydraulic cases plus one equilibrium test and one background; S02 paired with 3 paths。限制：surface relation imposed; mesh sensitivity .0885m/s, experiment geometry different。证据：`transient/hydro_reference.zarr; coupled_rk2/*/reference.npz`。
- C4：SUPPORTED_LIMITED。168 actual path/random/depth-obscuration reconstruction trials, separate A/B and causal/offline。限制：one reference hydraulic scenario; B observations do not improve model background in current results。证据：`reconstruction/reconstruction_predictions.zarr; *_inputs.npz; *_reference.npz`。

## 9. Scientific Data审稿级评价

最强的实际增量是可审计三维物质/相机运动参考、非稳态生成配对、路径异步输入/目标及失败基线。现场资料证明真实城市事件存在，但高误差条件场不能当作高质量密集监督。训练适用性限于已知生成域；真实现场与有限人工轨迹适于诊断/评价，不代表移动城市相机泛化。

技术验证与证据语义已有实物支撑，但真实移动城市观测、代表性独立水动力范围、现场条件标定及长期开放存档仍不足。**目前不建议直接以高精度真实城市瞬时流场数据集投稿**。期刊强调技术质量、充分描述和可获取复用，不以本项目内部像素/覆盖率门槛作为官方录用条件。官方依据见`literature/primary_evidence_registry.csv`。
