# HydroFlow-Bench v0.3 PSAT

新增目录为`pilot_v03/`。v0.1/v0.2数据和历史提交只读，首次P00对历史19305个文件（含v0.1的2483个）冻结SHA256，发布前重新核查。

```powershell
Set-Location "E:\城市流量场重建"
.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --config configs/pilot_v03.yaml --stage all --download-budget-gb 5 --workers 2 --resume
.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --config configs/pilot_v03.yaml --verify-only
.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --config configs/pilot_v03.yaml --stage all --offline --resume
```

支持P00至P13单阶段；首次应先运行all。离线模式禁止全部requests网络调用。缓存依据原始输入、参考、代码、冻结配置和科学协议及输出SHA；失败缓存不能当作成功。冻结算法变更需要显式协议修订，不会静默使用旧产物。图像解码缓存只保存固定六ROI加halo的块数组，原视频/帧不重复导出；完整向量和窗口产品在velocity_fields。原生位移、拒测、条件SI和未知语义分开。

首次运行需要已有v0.2实际源数据。Perks采用4TU v2固定32.9GBZIP的HTTP Range目录与目标成员读取，不回退下载整个归档；目标案例约0.57GB跟踪网络载荷，许可CC0。预算不足或不支持Range会记录阻塞。原作者MATLAB许可检查实际失败，因此使用源方法启发的开源两级变形，不能宣称完全PIVlab/Fudaa复现。

包内独立复算不依赖旧本地数据：解压候选ZIP后`python -I verify_release.py .`。退出0仅表示工程/数值复算一致，不能消除科学FAIL/BLOCKED。正式生产、仓库DOI和完整V3验证均没有自动授权。

数据的主要科学限制和人工待标注材料见reports/unresolved_evidence_requirements.md及references/manual_annotation_tasks。不得把自动轨迹当作人工物质粒子真值；不得把矩形分析域作为已验证水面。

## 用户修订的科学协议

新协议固定在`configs/acceptance_protocol_v03_revised.yaml`。原协议、原验收、原候选包全部保留；新增结果写入`pilot_v03/revised/`。默认`--stage all`完成原记录后继续执行修订复验；`--original-only`只复现原协议，`--revised-only`仅更新修订结果。

```powershell
.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --revised-only --offline --resume
.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --verify-only
.\.venv-pilot\Scripts\python.exe run_pilot_v03.py --verify-only --original-only
```

最新`--verify-only`优先核验修订包。原候选ZIP保留旧协议结论；新候选ZIP命名`HydroFlow-Bench-v0.3-revised-candidate.zip`。qualified子集表示通过其限定V0/V1/R/Q用途要求，不能当作V2/V3水面速度真值。源支持不足的Tiber仅保留按帧索引的位移挑战，不认证平均6.95Hz对应真实逐帧时间。修订主统计均值仅代表实际接受区间，保留有效时长、最大缺口、近似有效样本量与条件随机标准误差；不制造总测量不确定度或95%CI。

后续实际执行计划使用`pilot_v03/formal_production_plan_authorized.yaml`。它由`python scripts/export_v03_production_plan.py`根据已隔离核验的修订回执和白名单导出，清理继承计划中仅适用于旧协议的全局G5前置文字；原报告、数据包及其SHA均不修改。新增采集仍逐项核验来源、时间、尺度、运动与参考支持，不因现有白名单而自动获认证。
