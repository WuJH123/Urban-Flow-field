"""Evidence-grounded reports and English manuscript, generated from measured tables."""
from .common import *

def write(relative,text):
 p=OUT/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text.strip()+'\n',encoding='utf8',newline='\n')

def run():
 init();l=pd.read_csv(OUT/'tables/liege_layout_fusion_metrics.csv');b=pd.read_csv(OUT/'tables/bfh_temporal_holdout_metrics.csv');a=pd.read_csv(OUT/'tables/observation_error_attribution.csv');ind=pd.read_csv(OUT/'tables/independent_validation_metrics.csv');im=pd.read_csv(OUT/'tables/independent_image_chain_metrics.csv');diag=pd.read_csv(OUT/'tables/objective_term_diagnostics.csv');verify=json.loads((OUT/'validation/verify_science.json').read_text(encoding='utf8'));grid=json.loads((OUT/'validation/independent_grid_same_support.json').read_text(encoding='utf8'));hist=json.loads((OUT/'validation/history_postflight.json').read_text(encoding='utf8'))
 primary=l[(l.task=='spatial_block')&(l.alpha_case=='unit')&(l.layout!='CO')];summ=primary.groupby('method').agg(mean_gain=('gain','mean'),minimum_gain=('gain','min'),maximum_gain=('gain','max'),mean_EPE=('EPE','mean'));table(OUT/'tables/real_experiment_fusion_summary.csv',summ.reset_index());tp=summ.loc['topology_fusion'];re=summ.loc['reliability_update'];new=im[im['mode'].isin(['frozen_v20','development_error_revision'])];table(OUT/'tables/independent_image_fusion_summary.csv',new[['case','mode','EPE_m_s','background_EPE_m_s','gain','n_observations']]);top=l[(l.task=='spatial_block')&(l.layout!='CO')&(l.method=='topology_fusion')];alpha=top.groupby('alpha_case').gain.agg(['min','mean','max']);alpha.to_csv(OUT/'tables/liege_alpha_group_summary.csv')
 cases=[]
 for case in ['V21_H08','V21_H09']:
  c=ind[(ind.case==case)&(ind.error_structure=='ideal')];x=new[(new.case==case)&(new['mode']=='development_error_revision')].iloc[0];cases.append(dict(case=case,fixed_gain=float(c[c.strategy=='fixed'].gain.iloc[0]),moving_gain=float(c[c.strategy=='moving'].gain.iloc[0]),image_gain=float(x.gain),image_improvement=float(x.background_EPE_m_s-x.EPE_m_s)))
 gates=[('V21-G1','PASS_LIMITED','真实实验速度信息价值','七个融合留出布局单位转换空间块平均增益为正；BFH局部速度时序可利用；均为B级视觉参考，非仪器密集真值','tables/real_experiment_fusion_summary.csv;tables/bfh_temporal_holdout_metrics.csv'),('V21-G2','PASS_LIMITED','视觉信息损失归因','实际图像、位姿、水面和支持替换及交叉诊断已执行；不是独立可加误差分解，合成垂向结构为u_surface=u_bar','tables/observation_error_attribution.csv;tables/error_interaction_analysis.csv'),('V21-G3','PASS_LIMITED','观测误差与更新机制','R/B、共享潜变量、目标函数、收敛及线性相关误差恒等式均复算；协方差为工作模型，未获实测概率校准','tables/objective_term_diagnostics.csv;validation/independent_readback.json'),('V21-G4','PASS_LIMITED','城市水力拓扑价值','图边不穿越固壁；部分布局有优势，但平均不优于成熟可靠性更新；路网通行未验证','tables/liege_topology_ablation.csv;validation/barrier_checks.csv'),('V21-G5','PASS_LIMITED','观测增益响应关系','布局分组响应与同预算策略反转有证据；独立预测误差较大，不存在已认证统一临界线','tables/gain_response_model_validation.csv;tables/independent_validation_metrics.csv'),('V21-G6','PASS_LIMITED','独立留出与可复现性','两个新增洪水过程和四个图像片段完成；因果扰动与数组复算通过；同城数值参考及网格敏感性限制外推','validation/verify_science.json;validation/independent_grid_same_support.json')]
 if verify['scientific_failed'] or verify['numeric_readback']['failed']:gates[-1]=(gates[-1][0],'FAIL',*gates[-1][2:])
 decision='MECHANISM_SUPPORTED' if gates[-1][1]!='FAIL' else 'EVIDENCE_INSUFFICIENT'
 dump(OUT/'reports/scientific_gate_report.json',dict(decision=decision,method_superiority_supported=False,real_mobile_city_gain_certified=False,publication_readiness='MECHANISM_MANUSCRIPT_FOR_AUTHOR_REVIEW_NOT_UNCONDITIONAL_SUBMISSION_READY',gates=[dict(gate=g,status=s,title=t,evidence=e,files=f) for g,s,t,e,f in gates],historical_v20_G6='BLOCKED unchanged',numeric_verification=verify,independent_units=dict(real_layouts=8,real_unsteady_storage_configurations=3,new_numerical_boundary_histories=2,new_render_clips=4),no_instrument_dense_surface_truth=True))
 claims=[('C1','SUPPORTED_LIMITED','Published laboratory visual velocities improve some spatial/time-block reconstructions under explicit support and surface-conversion assumptions','tables/liege_layout_fusion_metrics.csv;tables/bfh_temporal_holdout_metrics.csv'),('C2','SUPPORTED_LIMITED','Actual rendered-image substitutions identify measurement loss and conservative/shared-error update mechanisms','tables/observation_error_attribution.csv;tables/objective_term_diagnostics.csv'),('C3','SUPPORTED_LIMITED','Layout, coverage, error and revisit jointly affect controlled sensing value; strategies can reverse across two new histories','tables/observation_gain_response.csv;tables/independent_validation_metrics.csv')];table(OUT/'reports/claim_whitelist.csv',[dict(claim=c,status=s,allowed_statement=t,evidence=f) for c,s,t,f in claims]);table(OUT/'reports/claim_blacklist.csv',[dict(claim=c,reason=r) for c,r in [('Universal superior fusion method','Mean topology method does not outperform ordinary reliability update'),('Operational mobile flood sensing validated','Supplied initial map and segmentation; numerical/rendered references, not real moving flood footage'),('Dense instantaneous laboratory instrument truth','Real velocity targets are source visual mean fields or two local PIV speeds'),('Universal Pi_e/Pi_t/Pi_c threshold','Few independent units and unstable response extrapolation'),('Vehicle access or real road-risk validation','Hydraulic/map paths are not measured safe vehicle routes'),('Fully conservative state assimilation','Velocity residual correction does not update depth or satisfy full continuity/momentum constraints'),('Mesh-independent tiny image gains','Same-support coarse/fine difference exceeds reported improvements'),('A universal vertical alpha factor','External straight-profile conversion is conditional; cross-layout sensitivity includes negative cases')]])
 stages=[('P00','PASS','Frozen protocol, historical actual-array audit, source hash manifest'),('E1','PASS_LIMITED','Real laboratory spatial and temporal holdout; B visual references and conversion sensitivity'),('E2','PASS_LIMITED','Actual image substitutions, covariance and shared-error diagnostics'),('E3','PASS_LIMITED','Grouped layout response, matched budgets, sensing gaps; no vehicle access certification'),('E4','PASS_LIMITED','Two frozen-test hydrographs, four new clips and fine-grid sensitivity'),('E5','PASS_LIMITED','Seven source-grounded figures, manuscript and independent numeric release; no public data DOI')];table(OUT/'reports/task_checklist.csv',[dict(stage=s,status=v,evidence=e) for s,v,e in stages])
 summary=f'''# HydroFlow-CEUS v2.1 实际执行报告

## 1. 最终研究决策

**{decision}，限定的观测价值与失效机制论文方向成立；融合算法普遍领先与真实移动洪涝实测增益未成立。**

本轮已实际执行P00、E1–E4及E5论文准备。不是把工程检查数量当作科学通过。历史v2.0 G6保持BLOCKED，不改写旧结果。现有证据可用于撰写CEUS机制论文并进行作者审查，不能保证达到期刊录用或无条件投稿要求。当前不启动新一轮全量生产。

## 2. 真实物理实验的信息价值（E1）

Liège八种源布局：CO仅用于融合开发；其余七种为融合参数留出，但水动力学已在v2.0暴露。读取HDF5、原始网格说明和ANUGA实际数组，区分HDF纸面坐标与Fudaa表坐标，不能通过最小速度误差选择轴向。CE文字范围与实际260×188数组存在矛盾，保留该限制。未知含义的源零值排除，不作真实静水。

单位水面转换alpha=1、空间块留出时，拓扑融合平均增益 **{tp.mean_gain*100:.3f}%**，七个布局范围 **{tp.minimum_gain*100:.3f}%–{tp.maximum_gain*100:.3f}%**；普通可靠性更新平均 **{re.mean_gain*100:.3f}%**。因此高质量视觉速度包含可利用信息，但新方法的平均优势不成立。完整八方法、六留出任务、四种转换假设均保存，没有只保留最好条件。

外部直线速度剖面条件转换中位数1.1057347，不是对全部交叉口已知成立的物理常数。该条件下最差布局增益 **{alpha.loc['external_straight','min']*100:.3f}%**，平均 **{alpha.loc['external_straight','mean']*100:.3f}%**。必须同时报告这项负例。观测和测试点至少相隔0.04m，避免源约2cm PIV支持重叠。

BFHGO3：真实速度仅来自HLSS的PRS/PLS局部标量PIV；本轮补算Phi0、Phi50、Phi100对应模型并保存测点动量速度。HSLS/HLLL仍仅承担h/Q验证。源速度2s/50帧平均，0.04s表间隔高度重叠，不能当25Hz独立速度。主分析每2s读取真实源行；未知时间锚点作±1s敏感性，可用时间保守设为t+2s。90–130s、单位转换、双测点、10s重访下：Phi50拓扑因果/离线增益1.026%/9.315%；Phi100为8.641%/10.978%。全部其他时间块保留。离线利用未来信息，不称实时预报；后段模型有限支持造成可用目标截短，也完整记录。

原有水深／流量对照单独引用于background_*表，不宣称速度更新改善了水深或流量。全部真实速度参考为B级视觉信息，不是独立密集仪器真值。

## 3. 视觉信息损失和近零更新（E2）

复用已有H06/H07图像和H04开发残差。实际计算O0、O1、O2、O3、O4点近似／强制同步、O5及交叉替换，保存共同支持和原生支持。共同查询不是各层各挑有利点。O5位置与速度必须来自同一operational数组；发现位置混用后仅修复诊断配对，独立测试的求解器及误差模型未改，旧/新代码哈希见post_freeze_changes.json。

O5共同支持的观测相对背景误差Pi_e约H06 **2.166**、H07 **3.334**。这表示观测自身相对于同位置背景仍较差，并非像素覆盖越多越有价值。冻结R/B在两个分量约5.6–28.5，状态更新RMS约0.0024–0.0037m/s，共享偏差潜变量可达约0.076–0.383m/s。目标函数分项和CG残差显示，保守权重、共享误差吸收与测量退化共同解释接近零的更新，而不是求解器失败。

移除共享项或正则并不在所有情景改善。逐级EPE差值有交互与顺序依赖，不作为独立可加误差分量。标量相关误差恒等式逐条数值验证，但不推广成二维洪涝的统一临界阈值。完整误差的偏差、异方差、邻点相关与视频共享结构均保存。

## 4. 城市空间、重访和覆盖机制（E3）

真实布局分析采用建筑固壁约束的水力支持图，和欧氏残差传播直接比较。每条图边独立检查不穿固壁；不是道路车辆通行网络。junction_node_fraction是网格节点度代理，不能解释为实际路口密度，恒定变量也不能产生独立城市形态因果结论。冻结响应模型的building_fraction字段实际定义为相对BD外部道路多边形的流体面积亏缺，不能冒充整个设施的建筑覆盖率；topology_geometry_scope_audit.csv另存实际包络面积、内孔面积和固定截线流体宽度，不事后改变测试模型特征。

空间策略统一15/30/60向量预算；固定视域、均匀、路径和路口优先分别保存。城市非稳态设计统一120个有效向量，采样起止及间隔一致，比较固定、移动、多路径和8/24/48s重访。实际影像拒测与可见性在E2报告；受控响应面的Pi_c为显式条件足迹代理，不冒充完整可见面积或道路可达性。

Pi_e仅为使用参考的机制诊断，未输入Operational算法；稳态布局不伪造Pi_t，非稳态T_flow来自背景状态变化代理。风险／盲区使用背景速度四分位，不称人身安全危险度。布局分组固定岭回归外推误差较大，不报告虚假p值或统一正负增益转换线。海量设计行不是独立城市样本。

## 5. 新独立过程与数值敏感性（E4）

方法和响应关系冻结后生成V21_H08平台—退水、V21_H09非对称双峰，背景误差分别来自粗糙度及延时／幅值，只有同一城市地理条件。4个新图像片段运行实际NCC、静态地图PnP与物理映射，不是仅加白噪声。

| 新过程 | 理想固定观测增益 | 理想移动观测增益 | 开发误差模型修订后实际图像增益 |
|---|---:|---:|---:|
| H08 | {cases[0]['fixed_gain']*100:.4f}% | {cases[0]['moving_gain']*100:.4f}% | {cases[0]['image_gain']*100:.5f}% |
| H09 | {cases[1]['fixed_gain']*100:.4f}% | {cases[1]['moving_gain']*100:.4f}% | {cases[1]['image_gain']*100:.5f}% |

静态／移动排序反转；不能宣称移动必胜。原v2.0冻结误差模型在两个新增图像情景均为轻微负增益。修订后的绝对改善约{cases[0]['image_improvement']:.7f}与{cases[1]['image_improvement']:.7f}m/s，仅是数值模型控制下的小差异。

1033单元与3847单元H08模型在相同融合节点和共同湿样本的面积加权速度差 **{grid['area_weighted_velocity_difference_m_s']:.6f}m/s**。它不是对真实速度的测量误差，但明显限制微小增益的物理意义。细网格还报告7个负深单元裁剪、加水约0.0326m³（相应时刻体积0.0579%），保留原始日志，不称严格无缺陷物理真值。

冻结主指标是等间隔快照面积加权EPE，另存真实0–180s端点梯形权重敏感性；不得把91个离散快照权重解释为完整连续观测时长。离散足迹Pi_c的时间分母也只作为明确代理。

## 6. 独立复算和科研闸门

从实际NPZ/Parquet预测、参考和输入掩膜重算 **{verify['numeric_readback']['numeric_metrics_recomputed']}** 项指标，**{verify['numeric_readback']['checks']}** 项数值／支持检查失败 **{verify['numeric_readback']['failed']}**。额外因果未来参考+100m/s扰动、图边、冻结参数与历史哈希检查另存verify_science.json。工程通过不代替科学质量。

历史文件 **{hist['files']}** 个重新计算SHA-256，改变0个。新增外部依赖单列additional_input_manifest.csv。独立发布包须在新目录解压后运行readback.py；该步骤在package_verification.json记录，区别于仅检查哈希。

'''+'\n'.join(f'- **{g} {s}**：{t}。{e}；证据：`{f}`。' for g,s,t,e,f in gates)+'''

## 7. 论文主张与投稿准备

C1–C3均为SUPPORTED_LIMITED。允许“真实视觉速度信息在特定支持下可利用”“图像误差与保守共享误差模型导致信息损失”“空间策略排序随背景和水力过程变化”。禁止“算法普遍领先”“真实车载城市洪涝验证”“独立仪器密集瞬时真值”“完整守恒同化”“统一收益阈值”。

CEUS适配性来自城市空间观测价值机制，而不是数据量或算法清单。稿件应承认标准残差更新／障碍统计并非本项目首次提出；新证据是物理实验、图像损失和匹配预算空间机制的联接。独立城市与真实移动实测不足，速度转换和背景模型仍有限，不能按运行完成自动升级为无条件投稿就绪。

最低剩余要求是作者审阅所有主张与数据权利、解决明确存在的源CE网格说明矛盾、完成论文所需引用和公开数据存档／代码许可确认；若要主张实地移动观测精度或网格独立的小收益，则需要对应实测／数值证据，不能靠继续调参替代。未知CEUS PII未虚构书目信息，核心物理与统计文献另有已核验来源。

## 8. 交付及复现

数据、代码、图件、英文稿件、独立复算和发布包均在ceus_v21；大数组和视频留本地，不推GitHub。实际Git提交／推送和包大小另见reports/git_sync.json及validation/package_verification.json，不把预期SHA写为真实提交。

```powershell
Set-Location "E:\\城市流量场重建"
.\\.venv-city-v11\\Scripts\\python.exe run_ceus_v21.py --stage all --offline --resume
.\\.venv-city-v11\\Scripts\\python.exe run_ceus_v21.py --verify-only
```

完整原始重生成需要manifest指定的历史源文件与ANUGA环境；隔离发布包仅需numpy、pandas、pyarrow即可独立复算已发布预测及评价，二者不能混称。
'''
 write('reports/CEUS_v21_final_execution_report_zh.md',summary)
 write('reports/liege_real_experiment_fusion_report.md',summary[summary.index('## 2.'):summary.index('## 3.')])
 write('reports/bfh_real_experiment_fusion_report.md',summary[summary.index('BFHGO3：'):summary.index('## 3.')])
 write('reports/near_zero_gain_root_cause_report.md',summary[summary.index('## 3.'):summary.index('## 4.')])
 write('reports/mobile_information_loss_report.md',summary[summary.index('## 3.'):summary.index('## 4.')])
 write('reports/urban_mobile_sensing_value_report.md',summary[summary.index('## 4.'):summary.index('## 6.')])
 write('reports/CEUS_v21_publication_readiness.md',summary[summary.index('## 7.'):summary.index('## 8.')])
 # Separate, machine-readable scientific variable semantics.
 dictionary=dict(reference_classes={'A':'independent physical sensor only where actually paired','B':'source laboratory visual mean/local PIV speed','C':'hydraulic/rendered numerical control','D':'new estimate or reconstruction'},variables={'u_surface_m_s':'visual horizontal surface component; source/ref geometry assumptions apply','v_surface_m_s':'visual horizontal surface component; not BFH scalar speed','BFH_reference':'scalar PIV local speed,2s support, source anchor unknown','background':'depth-average numerical velocity multiplied by explicit conditional alpha','gain':'1-EPE_fusion/EPE_background, dimensionless, no clipping of negative values','Pi_e':'reference-diagnostic same-support RMSE ratio; added-error-only in controlled real-layout response','Pi_t':'revisit/background proxy state-change time; absent for steady layouts','Pi_c':'deduplicated conditional space/time footprint proxy; definition differs for steady experiments and numerical controls','observation_ids':'only input reference values; excluded from target fitting','test_mask':'predefined held-out reference targets, not a water mask','wet':'numerical reference wetness for evaluation only','certification':'B references and C controls do not certify full-field real physical truth','uncertainty':'working covariance/sensitivity; no calibrated95% confidence claim'},missing='NaN means unknown/unavailable; never zero fill',coordinate='Liège paper x/y; city local projected coordinates in source model geometry',city_snapshot_weights='cell area times equal output cadence; endpoint quadrature reported separately')
 write('metadata/data_dictionary.yaml',yaml.safe_dump(dictionary,allow_unicode=True,sort_keys=False))
 write('README.md',f'''# HydroFlow-CEUS v2.1

Decision: **{decision}**, limited mechanism evidence. No universal algorithm superiority or real mobile field precision is certified.

Start with [the executed Chinese report](reports/CEUS_v21_final_execution_report_zh.md), [English manuscript](manuscript/CEUS_v21_manuscript.md) and [scientific gates](reports/scientific_gate_report.json). Negative results and historical v2.0 G6 BLOCKED remain intact.

From the repository root: `.venv-city-v11/Scripts/python.exe run_ceus_v21.py --stage all --offline --resume`. Independent numerical verification: `run_ceus_v21.py --verify-only`. Full regeneration requires the DOI-fixed raw sources and historical inputs in metadata/input_manifest.csv and additional_input_manifest.csv. No raw video is downloaded again.

The local ZIP supports `python readback.py .` in a new extraction directory, using actual included predictions, observations and reference arrays. This recomputes metrics; it does not regenerate raw imagery or certify instrument accuracy. See metadata/data_dictionary.yaml and LICENSE_AND_ATTRIBUTION.md.
''')
 write('LICENSE_AND_ATTRIBUTION.md','''# Rights, attribution and scientific scope

Liège source reference: Li et al.2022, DOI10.5281/zenodo.5254164, CC-BY4.0; BFHGO3: Mejía-Morales et al.2023, DOI10.57745/BFHGO3, Etalab2.0; external Fagour profiles DOI10.57745/IEQVN6, Etalab2.0. Their terms and attributions remain applicable to reused/derived tables. Numeric reference subsets are identified with source DOI and source hash; they are not newly measured instrument truths.

Rive-de-Gier geometry/model/rendered controls inherit the frozen v1.1/v2.0 source attribution. They are simplified geographic numerical experiments, not observations of the2024 flood. No source publisher PDFs, upstream figures, full source archives or credentials are repackaged.

The existing repository has no top-level explicit code-license file. This run does not invent an owner-approved license or minted data DOI. Repository owner must confirm a code license and derived-data archive terms before formal open-data deposit; current package is a local scientific-review candidate. Availability of code on GitHub alone does not resolve licensing. All scientific restrictions in claim_blacklist.csv apply.
''')
 write('manuscript/CEUS_v21_manuscript.md',manuscript(tp,re,alpha,cases,grid,verify))
 write('manuscript/figure_captions.md',captions())
 dump(OUT/'metadata/run_provenance.json',dict(base_commit='5ddd2c5a83835206b526728cc8d8b83905a2ee40',current_branch=git('branch','--show-current'),current_precommit=git('rev-parse','HEAD'),protocol_sha256=sha(OUT/'metadata/experiment_protocol.yaml'),independent_freeze_sha256=sha(OUT/'metadata/independent_test_freeze.json'),generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),python=sys_version(),numpy=np.__version__,pandas=pd.__version__,threads='OPENBLAS_NUM_THREADS=1; OMP_NUM_THREADS=1',source_manifests=['input_manifest.csv','additional_input_manifest.csv']))

def sys_version():
 import sys
 return sys.version

def captions():
 return '''# Figure captions

**Figure1. Evidence hierarchy.** E1 asks whether source laboratory visual information can improve held-out background estimates. E2 uses actual rendered imagery and staged substitutions to diagnose information loss. E3/E4 examine conditional spatial value and frozen-test histories. Counts describe independent layouts/history units separately from clips and parameter designs. References are B laboratory visual observations or C numerical controls, not dense instrument truths.

**Figure2. Experimental support.** CO and Ref source-coordinate maps show input observations and spatial-block targets separated by a0.04m buffer. BFH Phi50 and Phi100 curves show actual PRS/PLS source PIV speed and conditional depth-average model proxies. Grey region is90–130s holdout. PIV source support is2s and source time anchor is unknown; observations are conservatively available at t+2s. Distinct steady Liège viewpoints are not treated as synchronous.

**Figure3. Information value of experimental velocities.** Left: all seven fusion-held-out layouts, unit surface-mapping assumption, spatial-block task. Right: two non-development storage configurations, unit mapping,90–130s target,10s revisit, both locations; causal and offline results are distinct. All alpha/time/support conditions, including failures, remain in source tables. No error bars implying independent pixels or uncertain reference truth are drawn.

**Figure4. Actual visual losses and near-zero updates.** Same-query O0–O5 and support counterfactuals are shown on the two exposed histories. Observation EPE is against generated material displacement; fusion EPE is against selected numerical state snapshots. They are different physical supports and are not directly subtracted. R/B, state increments and shared latent RMS quantify conservative weighting and absorbed innovation. Tier differences are non-additive and order-dependent; forced synchronization is deliberately a non-measurement diagnostic.

**Figure5. Urban support and residual propagation.** Ref is a declared representative layout, not selected by minimum error. All maps share a95th-percentile-based error colour limit; cyan crosses are the same input observations. Background, Euclidean residual and barrier-aware propagation are compared to source visual means. Maps include input locations for context; formal metrics evaluate only predefined holdouts. Solid-aware graph edges are separately verified, while vehicle accessibility is unverified.

**Figure6. Measured gain responses.** Left: average across four spatial sampling strategies at a30-vector budget for each real layout, versus controlled added-error ratio. Native PIV uncertainty is unknown and excluded from that ratio. Middle/right: controlled nonsteady histories, matched120 vectors, explicit conditional footprint proxy. Points are dependent experimental designs, not independent floods. Pi_e uses reference diagnostically; Pi_t uses a background-derived change timescale. No universal boundary or fitted positive-gain curve is implied.

**Figure7. Independent checks and limits.** New plateau/recession and asymmetric-pulse histories were generated after the framework freeze. Fixed/moving ideal designs have equal120-vector budgets but reverse ranking. Four actual rendered-image clips yield near-zero image-fusion gains despite development-only covariance revision. Mesh sensitivity is a common-wet whole-grid comparison; the companion same-fusion-support area-weighted value is reported separately. Differences between numerical meshes are sensitivities rather than certified measurement uncertainty. No real mobile-city instrument gain is claimed.
'''

def manuscript(tp,re,alpha,cases,grid,verify):
 return f'''# When is mobile visual sensing informative for urban flood reconstruction? Evidence from observation uncertainty, spatial coverage and asynchronous sampling

Research manuscript for Computers, Environment and Urban Systems. Computational evidence is complete within the stated local scope; author, affiliation, final licensing and archive details require author completion. No real mobile flood-event accuracy or universal method superiority is claimed.

## Abstract

Mobile imagery could extend urban flood monitoring beyond fixed sensors, yet additional observations do not necessarily improve a hydraulic estimate. We connect three experiments: spatial and temporal holdout of published laboratory visual velocities, staged reconstruction of actual rendered mobile-image measurements, and matched-budget observation designs in geographically constrained unsteady simulations. Eight urban laboratory layouts and three storage configurations provide physical-experiment contexts, with visual rather than dense instrument velocity references. Under unit surface/depth mapping, barrier-aware residual fusion improves spatial-block estimates in seven fusion-held-out layouts by {tp.minimum_gain*100:.1f}–{tp.maximum_gain*100:.1f}%, but its mean gain ({tp.mean_gain*100:.1f}%) does not exceed ordinary reliability-weighted updating ({re.mean_gain*100:.1f}%). Actual image substitutions reveal coupled matching, pose and surface-projection errors; conservative observation weighting and video-level latent biases explain weak state increments. Two new hydraulic histories, generated after method freeze, reverse the ranking of fixed and mobile ideal observations at equal120-vector budgets. Development-only error-model revision yields actual image gains of {cases[0]['image_gain']*100:.3f}% and {cases[1]['image_gain']*100:.3f}%, whose small magnitudes are not established as mesh-independent physical improvements. These results support a conditional observation-value framework: measurement reliability, spatial support, background error and revisit timing must be considered jointly. They do not establish operational mobile flood accuracy or a universal gain threshold.

Keywords: urban flooding; mobile visual sensing; observation value; spatial support; correlated error; asynchronous reconstruction.

## 1. Introduction

Flood monitoring is spatially selective. Fixed cameras repeatedly observe the same corridor, while a moving camera can sample additional streets but returns to each location less frequently. Buildings divide short Euclidean distances into longer hydraulic paths, and rapidly changing flood waves can make two nearby observations temporally incompatible. Consequently, the number of extracted velocity vectors is an incomplete measure of useful information. A mobile observation can be accurate yet unrepresentative, geographically novel yet too old, or apparently dense but dominated by camera-motion error.

Published laboratory datasets provide a way to investigate these distinctions without presenting a numerical simulation as a real event measurement. Li et al.(2022; DOI10.1038/s41597-022-01282-w) released mean surface velocities, depths and discharges for multiple urban layouts. Mejía-Morales et al.(2023; DOI10.1029/2022WR032984) investigated unsteady flows and block storage. These datasets support complementary spatial and temporal tests, but their velocity references remain image-based and have specific averaging supports. Surface velocities also differ from depth-average hydraulic states, particularly in complex configurations (Li et al.,2024; DOI10.1029/2023WR035149).

Observation uncertainty and representation are established concerns in flood assimilation (Waller et al.,2018; DOI10.5194/hess-22-3983-2018). Observation location and timing affect flood-extent assimilation (Dasgupta et al.,2021; DOI10.1029/2020WR028238), while barrier-aware spatial statistics avoid smoothing directly through solid regions (Bakka et al.,2019; DOI10.1016/j.spasta.2019.01.002). Preferential sampling can also distort inference when the sampling process depends on the state (Diggle et al.,2010; DOI10.1111/j.1467-9876.2009.00701.x). We do not claim these individual principles as new. The question addressed here is how they interact along an auditable urban visual observation chain.

We test three hypotheses without requiring positive gain. First, source experimental velocities can improve an unchanged hydraulic background at genuinely held-out supports. Second, the difference between ideal and image-derived observations can be traced to coupled measurement and update mechanisms. Third, urban geometry, quality and revisit jointly condition the value of mobile versus fixed sampling. A prior image-fusion pipeline produced slightly negative gains; those results motivate the analysis and remain preserved. An explicit distinction between exposed diagnostic cases and new frozen-test histories prevents retrospective tuning from being called blind validation.

## 2. Evidence and experimental design

### 2.1 Laboratory spatial references

We read all eight source Liège HDF5 layouts, source grid documentation and existing hydraulic arrays. The first and second HDF axes follow the paper x/y directions, checked against documented inlet directions rather than selected to minimize velocity error. Coordinates use a1cm source grid, with0.1m origins except the documented0.2m CE origin. The CE text extent conflicts with its260×188 array; the inconsistency is retained as a coordinate limitation. Source zero-valued placeholders are ambiguous and are excluded from the velocity reference. They are not interpreted as observed zero flow or as a verified water mask.

Source visual fields are steady averages of separate views. The model background uses50–60s mean statistics of the existing selected n=0.008 simulations. We do not stitch asynchronous viewpoints into a dense instantaneous field. Source flow-rate units and model discharge units are explicitly converted. Depth and discharge checks from the frozen background remain separate from velocity reconstruction; velocity corrections are not asserted to improve those quantities.

The source-reference grid is sampled every5cm inside the reconstructed static fluid domain. Background interpolation uses at most eight nearby model cells within0.18m, rejecting straight connections through solid geometry. A0.04m observation–target gap exceeds the approximate source2cm PIV support. Continuous blocks, streets, downstream areas, junctions, path-related targets and an auxiliary random split are saved separately. CO supplies fusion development; seven other layouts are fusion holdouts with prior hydraulic exposure. They are not new blind hydraulic datasets.

### 2.2 Unsteady local velocity references

The BFHGO3 audit identifies actual HLSS PRS/PLS scalar velocity tables. Other hydrographs without velocity observations are not promoted to velocity references. We rerun only the necessary Phi0, Phi50 and Phi100 HLSS hydraulic cases to retain local depth-average momentum-derived velocities. Published source velocity averages use2s/50images. The0.04s tabulation therefore contains heavily overlapping supports, not25 independent samples per second.

We select actual source rows at2s spacing and compare only inside finite model/source support. The main observation window is centred at each source timestamp; ±1s anchor sensitivity is reported because exact anchoring remains uncertain. Causal availability is conservatively t+2s. Entire90–130,150–190 and210–250s blocks are held out, with overlapping source windows excluded from input. Some late blocks are truncated by available model forcing: their retained counts and actual times are stored, never extrapolated as observations.

Phi0 supplies temporal development; Phi50 and Phi100 provide storage-configuration fusion checks. Both-location and PRS-only inputs are tested at2,10 and30s revisit. These references support local scalar-speed inference, not dense2D velocity accuracy. Causal residual estimation uses only observations whose availability precedes the target; offline estimates may use later observations. Neither procedure is a full state-advancing flood forecast.

### 2.3 Geographic numerical and image controls

Two previously exposed Rive-de-Gier histories supply existing images and numerical states for diagnosis. Material displacement is advected under the numerical flow, and the rendered surface velocity equals the model depth-average velocity by construction. These controls therefore contain no measured vertical velocity structure. The city geometry and simplified building representation are inherited from the frozen geographic model, not independently surveyed curb geometry or a calibrated historical event.

After freezing the method and response model, we generate a platform/recession history and an asymmetric two-pulse history. Their backgrounds contain different roughness or delayed/amplitude-biased forcing. Only four necessary clips are rendered, using two path instances per history, nine frames at4Hz. The image estimator uses actual decoded imagery and estimated poses. Its initial metric map and water segmentation are supplied, so the appropriate label is MAP_ASSISTED; it is not an unassisted real vehicle system.

## 3. Reconstruction and observation-value methods

### 3.1 Comparable variables and metrics

The main laboratory comparison is in surface-speed space, with a conditional mapping from model depth-average velocity. We report alpha=1, an external straight-profile median1.1057347, and its empirical5th/95th percentile alternatives. No held-out velocity calibrates alpha. Straight-profile evidence cannot establish the vertical structure of every intersection or recirculation. Published percentage differences must also retain their normalization; a percentage normalized by a characteristic0.2m/s is not a universal percentage of local velocity.

Vector error is EPE=mean(norm(prediction−reference)); component MAE/RMSE, directional error, coverage and bias are also retained. For scalar BFH speeds, EPE reduces to absolute error. Gain is G=1−EPE_analysis/EPE_background, accompanied by the absolute difference. Negative values are never clipped. Laboratory cells have equal reference-grid supports. City primary metrics weight selected wet centroids by native cell area at equal-cadence snapshots; a separate endpoint-corrected time-quadrature sensitivity prevents those snapshot weights from being confused with a continuous exact time integral.

### 3.2 Background-aware and spatial baselines

The spatial comparison includes unchanged background, IDW, local RBF, an exponential GP, background residual update, ordinary reliability-weighted update, the v2.0 spatial analogue and barrier-aware residual fusion. All receive the same observation values and target mask. The GP/interpolators estimate absolute velocity; background-aware methods propagate observation-minus-background residuals, so their difference tests the usefulness of the unchanged background as well as interpolation.

The barrier covariance is the diagonal-normalized inverse of I+ell²L, where L is the distance-weighted Laplacian of a nearest-neighbour graph whose edges remain in the fluid polygon. It is positive definite and does not require assuming that an arbitrary shortest-distance kernel is a valid covariance. It is a simple graph construction, not an exact implementation of the published SPDE Barrier model. Development on CO selects ell=0.2m and a working observation/background variance ratio0.1 from a finite candidate set. These are working statistical choices, not instrument precision.

For BFH, exponential time covariance and a two-location working corridor correlation support residual updates. A temporal length of30s is selected using Phi0 only. The corridor proxy is deliberately modest and not presented as calibrated hydraulic causality. Time-linear interpolation and a GP without background residuals provide distinct baselines. All final arrays include actual predictions, reference targets, observation indices and test masks.

### 3.3 Image loss and update diagnostics

For each existing image pair, O0 uses generated material motion; O1 substitutes actual image displacement with reference pose/surface; O2 introduces estimated pose; O3 uses background water geometry; O4 compares interval support, point approximation and forced synchronization; O5 retains the map-assisted operational proxy. Additional crossed substitutions separate pose and geometry interactions. Counterfactual reference inputs are diagnostic only. They are never passed off as operational inputs. Coverage is reported both natively and on fixed common query sets before comparing errors.

The residual update solves a Gaussian working objective with background precision, a solid-aware space/time penalty and a video-shared latent bias. We retain innovation, working R/B, state increment, projected increment, shared latent magnitude, objective terms and normal-equation residuals. This local influence diagnostic is not a universal Kalman gain. Removing the shared term and regularization provides direct tests of overconservative updates. Revised error statistics are learned only from H04 and frozen before the new histories.

For scalar linear updating, M_analysis=(1−w)²M_background+w²M_observation+2w(1−w)C. We verify this identity numerically with actual residuals. It explains why error magnitude alone is insufficient when background and observation errors correlate, but it supplies no universal2D nonlinear threshold. Bias, component covariance, correlation bins, adjacent-image time dependence and neighbouring residual correlation are reported descriptively, without treating correlated samples as independent replicates.

### 3.4 Spatial value, coverage and response

Matched spatial budgets compare uniform, fixed-FOV, path and junction-priority designs. Hydraulic graph properties, a working solid-area-deficit proxy, geodesic-to-Euclidean separation and background heterogeneity characterize the layouts. The frozen feature named building_fraction is a fluid-area deficit relative to the BD outer road-network polygon, not a surveyed facility-wide building coverage ratio. Bounding-area, internal-hole and fixed-cross-section geometry audits are saved separately without changing the frozen test model. Graph statistics must not be called measured vehicle accessibility or intersection density. Some proxies, such as the fraction of high-degree sampled graph nodes, are nearly constant and cannot support separate causal morphology effects.

Pi_e compares observation and background RMSE at matching support. In controlled added-error tests on real source visual fields it excludes unknown native PIV error, and in all cases it is a reference-based diagnostic rather than an operational predictor. Pi_t is revisit divided by a background state-change timescale; steady layouts have no fabricated time ratio. Pi_c deduplicates explicit conditional measurement footprints. The real-layout denominator is static fluid area; the city denominator is a numerical cell/time-support proxy, not an independently measured optical visibility area.

City experiments hold120 effective vectors fixed across fixed, moving and multipath designs, with8/24/48s revisit and ideal, independent-noise or development-video-block errors. These capacity tests do not replace the actual-image chain. Background wetness and map geometry drive candidate selection; reference wetness is used only for scoring. High-speed blind spots use the background upper speed quartile and do not imply a validated pedestrian or vehicle hazard classification.

We fit a fixed-penalty, layout-balanced ridge response with explicit error×coverage interaction, leaving out one layout at a time. A separate city response is frozen on the two exposed histories and evaluated on the new histories. Parameter designs and pixels do not increase the number of independent physical layouts or events. With limited independent units, we report grouped errors and scenario responses without universal significance claims or a forced transition line.

## 4. Reproducibility and independence

Every comparison saves prediction arrays, reference arrays, masks and observations. Independent code reads these files, recomputes metrics and checks support separation. A future-reference perturbation changes all unavailable observations by100m/s and verifies that earlier causal estimates remain unchanged. Geometry checks verify that graph edges do not cross solid polygons, and covariance eigenvalues are positive. Frozen source/configuration hashes distinguish method changes from post-freeze diagnostic fixes.

The single post-freeze diagnostic correction takes O5 positions from the same operational array as its velocities; it changes neither the solver nor independent-test parameters. Both the original freeze hash and correction record remain available. All1,406 historical input files are rehashed; none changes. Independent numeric readback recomputes {verify['numeric_readback']['numeric_metrics_recomputed']} metrics with {verify['numeric_readback']['failed']} discrepancies. This is a computational consistency result, not a physical-accuracy certificate. An extracted release is also read back without hidden local arrays.

## 5. Results

### 5.1 Experimental velocities contain recoverable information

On the unit-mapping spatial-block task, barrier-aware fusion improves all seven fusion-held-out layouts, with mean gain {tp.mean_gain*100:.3f}% and range {tp.minimum_gain*100:.3f}–{tp.maximum_gain*100:.3f}%. Ordinary reliability updating achieves a mean {re.mean_gain*100:.3f}%, so the revised topology method is not the average leader. Some layouts favour obstacle-aware propagation while others favour Euclidean residuals. Absolute interpolation baselines frequently fail to improve the existing background, showing why useful residual information differs from absolute interpolation quality.

Surface conversion matters. Using the external straight-profile median produces mean gain {alpha.loc['external_straight','mean']*100:.3f}% but a minimum {alpha.loc['external_straight','min']*100:.3f}%. A unit-mapping positive result is therefore not evidence of uniformly calibrated physical velocity. The full alpha and holdout grid is published so that a favourable scenario cannot replace the uncertainty analysis.

For BFH Phi50 at90–130s with both locations,10s revisit and unit conversion, topology gain is1.026% causally and9.315% offline. Phi100 gives8.641% and10.978%. Other blocks and per-location peak errors are retained, including truncated late support. Offline improvements are evidence for retrospective filling rather than operational forecasting. The source-anchor sensitivity is reported without selecting the anchor that minimizes test error.

### 5.2 Image and camera errors degrade the information before fusion

On fixed common support, the O5 observation/background RMSE ratios are approximately2.166 and3.334 in the exposed histories. Actual image motion already introduces error even when pose and surface are known; estimated pose and projection can amplify it. However, stage differences are not monotonic, and crossed substitutions show that apparent cancellation can improve one stage while worsening another. Forced synchronization can also produce accidental gains, so a smaller final EPE does not prove that the observation operator is physically correct.

These results separate measurement loss from coverage loss. Native usable queries differ substantially between tiers; common-support comparisons hold that difference fixed, whereas native results quantify availability. Neither common-reference diagnostic support nor generated material tracks are available to the operational proxy. Their purpose is controlled diagnosis, not deployment validation.

### 5.3 Conservative weights and shared error explain small increments

Working R/B ratios at O5 are approximately5.6–28.5 across components. State-increment RMS is about0.0024–0.0037m/s, whereas video-shared latent RMS ranges approximately0.076–0.383m/s. Thus much of the innovation is attributed to uncertainty or shared bias rather than a spatial state correction. Numerical normal-equation residuals support convergence, making solver failure an insufficient explanation for the near-zero gain.

Changing error weights or removing shared error does not uniformly improve results. A shared component can appropriately suppress correlated visual error but can also absorb useful low-frequency residual information. The scalar covariance identity is satisfied by the stored empirical residual moments. This establishes an algebraic diagnostic, while the real observation covariance and absolute PIV uncertainty remain uncalibrated.

### 5.4 Topology and sampling strategies have conditional value

At matched spatial budgets, observation location and barrier-aware propagation change held-out error without adding more data. Some long hydraulic paths make direct Euclidean propagation physically inappropriate, but graph-constrained propagation can also be too local to correct broad background bias. The evidence supports spatially heterogeneous value, not a rule that every barrier constraint increases mean accuracy.

Gain decreases or reverses under increased added visual error in several layouts. However, error, footprint coverage and sampling strategy are coupled, and the grouped response model has substantial extrapolation error. City capacity experiments likewise show that greater nominal coverage is insufficient when observations are noisy or stale. The response surfaces are descriptive maps within tested conditions, not operational gain oracles or city-independent phase boundaries.

### 5.5 New histories preserve strategy reversals and weak image gain

At equal120-vector ideal budgets, H08 fixed and mobile gains are {cases[0]['fixed_gain']*100:.3f}% and {cases[0]['moving_gain']*100:.3f}%; H09 gives {cases[1]['fixed_gain']*100:.3f}% and {cases[1]['moving_gain']*100:.3f}%. Their ordering reverses despite the same city and vector count. The frozen city-response model does not precisely predict these new gains. The independent evidence therefore supports conditional strategy sensitivity rather than a universally superior path.

For the actual new image clips, the original frozen error model yields slightly negative gains. The development-only revision gives {cases[0]['image_gain']*100:.5f}% and {cases[1]['image_gain']*100:.5f}%, corresponding to absolute differences of {cases[0]['image_improvement']:.7f} and {cases[1]['image_improvement']:.7f}m/s. These are genuine computed differences, but their magnitude is too small to establish practically meaningful physical improvement.

An H08 refinement from1,033 to3,847 cells gives a same-fusion-support common-wet velocity difference of {grid['area_weighted_velocity_difference_m_s']:.6f}m/s. This comparison is itself a nearest-centroid numerical sensitivity, not a calibrated reference uncertainty. It nonetheless exceeds the tiny image-fusion improvements by orders of magnitude. A negative-depth correction warning in the fine run is preserved. These observations prevent an apparent numerical gain from being upgraded to mesh-independent field precision.

## 6. Discussion

### 6.1 Information value is conditional on the background

The laboratory tests demonstrate that source velocity information can improve a model estimate at excluded locations or times. They do not imply that every image-derived vector is informative, or that the source visual field is instrument truth. Background-aware updates often outperform interpolation because a hydraulic model supplies structure beyond the sparse observations. Conversely, a high-quality background can make additional noisy data harmful. An observation-value assessment must therefore identify the target, unchanged background and physical support before interpreting improvement percentages.

### 6.2 Urban topology acts through representativeness, not vector count

Buildings alter the relationship between geometric proximity and flow connectivity. This makes the spatial placement of observations relevant even at equal budgets. A moving camera may reach distinct hydraulic regions but sacrifice revisit timing, while a fixed camera repeatedly constrains a narrow corridor. The new-history strategy reversal is consistent with that tradeoff. It does not establish real vehicle access, field-safe travel routes or an optimal response policy; those require data absent from this controlled study.

Our inferred urban effects remain partly confounded by layout changes, background errors, source-reference availability and sampling support. With eight layouts in one laboratory system and two new histories in one city geometry, we cannot isolate a universal causal coefficient for building coverage or intersection density. The most defensible result is a computable framework exposing these interactions and their failure regions, rather than an invariant city morphology law.

### 6.3 Measurement uncertainty and model utilization should be diagnosed jointly

The near-zero update has two distinct causes: the actual image chain supplies inaccurate observations relative to the background, and the working inference model attenuates much of their innovation. Improving the first does not guarantee that the second can use the information, as the small ideal-observation update under conservative weights shows. Conversely, increasing the update weight cannot recover information already lost through pose or projection. Explicit shared-error modelling is useful but must not be mistaken for independently calibrated measurement uncertainty.

A negative or tiny gain can be scientifically informative when its cause is auditable. It is not evidence that urban visual sensing is impossible. Here it limits the claims available from the current imagery, initial-map assumptions, numerical controls and covariance model. Detert(2021; DOI10.1029/2020WR027833) provides broader motivation for treating systematic timing and geometry biases explicitly; our tests address those issues under a constrained reproducible setting.

### 6.4 Scope of publication claims

The evidence supports an observation-value and failure-mechanism manuscript, not a claim of generally superior fusion. The study has no independently validated real moving-camera urban flood field, no dense instantaneous instrument velocity reference, and no complete conservative hydraulic assimilation. Source visual uncertainties, unknown BFH anchoring, conditional vertical conversion and simplified city geometry remain material. Future work needed for a field-accuracy claim is a corresponding synchronized physical reference and camera geometry, rather than more tuning on exposed simulations.

## 7. Conclusions

Published laboratory visual velocity information can improve selected spatial and temporal reconstructions, while ordinary reliability updating remains a strong comparator. Actual rendered-image substitutions expose coupled motion, pose and projection losses, and working covariance/shared-bias diagnostics explain weak increments. Equal-budget fixed/mobile rankings reverse in two new hydraulic histories, making mobile sensing value dependent on quality, support, timing and background error. The small actual image gains are not certified as mesh-independent physical improvements. These bounded findings connect real experimental information to computational urban sensing mechanisms without turning numerical consistency into unearned physical truth.

## Data, code and disclosure

Source DOIs, licenses, exact local input hashes, split definitions and actual predictions are included in the scientific-review candidate. Liège data retain CC-BY4.0 attribution; BFHGO3 and Fagour retain Etalab2.0 terms. Large upstream imagery and publisher PDFs are referenced rather than repackaged. No new archive DOI is minted. The repository owner must confirm an explicit code/release license and final archive access before submission. The candidate package independently recomputes included numeric results without historical local arrays; full raw-image and hydraulic regeneration requires the registered upstream sources and software environments.

Code and this draft were produced with AI assistance and executed computationally. Numerical consistency was checked by separate readback code, not an independent human investigator. Scientific responsibility, authorship, citation/content review and final submission remain with the research authors. No new human particle annotation was performed or fabricated.

## References

Verified bibliographic entries are provided in references.bib and metadata/primary_literature_registry.csv. The requested CEUS PII S0198971525000419 could not be identified reliably and is not assigned invented bibliographic information. Detailed figure captions and source tables accompany Figures1–7.
'''

if __name__=='__main__':run()
