"""Source-data summaries, signed information increments and manuscript addendum."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent

def main():
    raw=pd.read_csv(P/'tables/matched_bridge_metrics.csv');cal=pd.read_csv(P/'tables/operator_calibrated_bridge_metrics.csv');strategy=pd.read_csv(P/'tables/actual_image_strategy_comparison.csv');controls=pd.read_csv(P/'tables/negative_control_metrics.csv')
    records=[]
    for group,a,keys in [('matched',cal,['history','background','N','evaluation_support']),('strategy',strategy,['history','background','N','mobile_fraction','evaluation_support'])]:
        a=a[a.observation=='image_O5'];c=controls[(controls.group==group)&(controls.observation=='bias_only_no_image')]
        for _,v in a.merge(c,on=keys,suffixes=('_image','_noimage')).iterrows():
            z=np.load(P/v.context_file_image);ref=z['reference'];b=z['background'];w=z['weight_'+v.evaluation_support]
            pi=np.load(P/v.prediction_file_image)['prediction'];pc=np.load(P/v.prediction_file_noimage)['prediction'];d=pi-pc;eb=ref-pc
            average=lambda x:float(np.sum(w*x)/np.sum(w)) if w.sum() else np.nan
            alignment=average(np.sum(eb*d,axis=-1));energy=average(np.sum(d*d,axis=-1))
            records.append(dict(group=group,**{k:v[k] for k in keys},actual_gain=v.gain_image,noimage_gain=v.gain_noimage,image_excess_gain_pp=100*(v.gain_image-v.gain_noimage),increment_MSE=v.MSE_noimage-v.MSE_image,increment_alignment=alignment,increment_energy=energy,increment_identity_residual=v.MSE_noimage-v.MSE_image-(2*alignment-energy),image_prediction=v.prediction_file_image,noimage_prediction=v.prediction_file_noimage,context_file=v.context_file_image))
    inc=pd.DataFrame(records);inc.to_csv(P/'tables/image_specific_increment.csv',index=False)
    main=inc[(inc.group=='matched')&(inc.evaluation_support=='full')]
    sums=main.groupby('background')[['actual_gain','noimage_gain','image_excess_gain_pp','increment_MSE']].mean().reset_index();sums.to_csv(P/'tables/image_specific_summary.csv',index=False)
    full=strategy[strategy.evaluation_support=='full'];rank=full.loc[full.groupby(['history','background','observation']).gain.idxmax(),['history','background','observation','mobile_fraction','gain']]
    rank.to_csv(P/'tables/strategy_ranking.csv',index=False)
    rp=rank.pivot(index=['history','background'],columns='observation',values='mobile_fraction');mismatch=int((rp.image_O5!=rp.H04_operator_replay).sum())
    mainfull=cal[(cal.evaluation_support=='full')&(cal.observation=='image_O5')]
    claim=[
      dict(claim='Empirical-error high gain is demonstrated visual engineering performance',status='UNSUPPORTED',evidence='matched matrix, no-image controls and strategy rank reversals'),
      dict(claim='Actual rendered-image measurements can improve numerical flow estimates',status='SUPPORTED_LIMITED',evidence=f'{int((mainfull.gain>0).sum())}/{len(mainfull)} retrospective matched conditions improve over background; only two hydraulic histories'),
      dict(claim='Image-specific information adds value beyond bias-only correction',status='SUPPORTED_LIMITED',evidence='mean positive for delay and roughness, negative for source and amplitude; table image_specific_summary'),
      dict(claim='Empirical replay predicts best fixed/mobile allocation',status='NOT_ESTABLISHED',evidence=f'{mismatch}/8 ranking mismatches in this accepted-vector budget and selected replay realization'),
      dict(claim='Bias calibration and observation covariance are field validated',status='UNSUPPORTED',evidence='H04 rendered-image numerical development only, no new field validation'),
      dict(claim='Source-grid representation error is negligible',status='CONTRADICTED',evidence='material vs H-consistent discrepancy 0.264-0.309 m/s in selected test supports; not localization error alone')]
    pd.DataFrame(claim).to_csv(P/'tables/claim_evidence_matrix.csv',index=False)
    outcome=dict(decision='CONDITIONAL_VISUAL_TRANSFER_ONLY',field_engineering_benefit_demonstrated=False,experiments=408,metric_rows=len(raw)+len(cal)+len(strategy)+len(controls),histories=2,independent_field_acquisitions_added=0,posthoc_matched_diagnostic=True,calibration='H04 only; no H06/H07 fitting; exposed test design',strategy_ranking_mismatches=mismatch,strategy_conditions=8,image_increment_positive_MSE=int((main.increment_MSE>0).sum()),image_increment_conditions=len(main),unresolved=['Two exposed hydraulic histories and one accepted-support selection/replay realization do not establish generalization','No field validation of H04 bias, covariance or resource-allocation ranking','Source background ensemble is a centered nine-member prior sensitivity, not its independently calibrated forecast ensemble','Four-node spatial operator representation error may alias local high gradients; need operator-compatible calibration','No reliable truth-free accept/reject decision for every case has been established'])
    (P/'reports/bridge_decision.json').write_text(json.dumps(outcome,indent=2),encoding='utf8')
    comparison=[]
    for k in ['source','amplitude','delay','roughness']:
        def mean(d,eng,obs):return 100*d[(d.background==k)&(d.engine==eng)&(d.observation==obs)&(d.evaluation_support=='full')].gain.mean()
        ss=sums[sums.background==k].iloc[0]
        comparison.append(dict(background=k,legacy_sparse_actual_pct=mean(raw,'source_sparse','image_O5'),ensemble_material_model_actual_pct=mean(raw,'ensemble_common_R','image_O5'),ensemble_operator_model_actual_pct=100*ss.actual_gain,noimage_pct=100*ss.noimage_gain,image_increment_pp=ss.image_excess_gain_pp))
    cmp=pd.DataFrame(comparison);cmp.to_csv(P/'tables/bridge_stage_comparison.csv',index=False)
    table=cmp.round(4).to_markdown(index=False)
    text=f'''# 实际视觉感知与条件工程收益之间的联系：有限同条件复验

结论：现有经验误差模拟的高收益不能整体作为实际视觉监测的工程收益。桥接只在部分误差条件下成立。甚至实际测速相对背景的正改善，也可能部分或全部来自开发集偏差校正和先验传播，需要与不使用图像速度的负对照比较。

本轮实际执行 408 次更新，输出 {outcome['metric_rows']} 条分支持评价记录。H06/H07 为两个已有数值水动力过程；60/120 个向量是同源嵌套选择，四类背景复用同一参考，均不能计作新的独立实验。复用真实运行过的合成影像测速值，未生成新的实测洪水视频。全部比较使用同一 115 节点、91 时刻、0–180 s 数值参考、源参考湿域面积权重和四邻域障碍物约束时空算子。

## 1. 首先消除不可比条件

历史工程分配试验使用近似 58 节点、背景湿域权重、规划采样和集合协方差；实际影像试验使用 115 节点、参考湿域权重、真实图像查询位置/时间和稀疏图精度先验。经验残差又相对真实粒子点速度定义，迁移后未保留误差与局部梯度、定位、背景误差的耦合。两个百分比不是同一个试验，不能用一个替另一个背书。

本轮固定实际 O5 影像测速、位置与时段，比较原稀疏更新、共同 H04 观测误差模型的稀疏更新及集合更新。新的稀疏代数与原 CG 实现最大绝对差异不超过 4.41e-9 m/s。集合核按完整 H 支持积分，区别于历史节点/中点近似，明确属于同支持诊断。

候选池继承历史 common 支持：可见性及跨理想/估计处理层的共同可用条件含数值参考辅助，O5 亦为地图/位姿辅助实验。当前抽样没有依据测试误差挑选向量，但不能因此把继承的候选池称为完全无真值辅助的业务采集。所称“图像专属增量”严格指给定这些位置、支持和相关性代理后，额外使用测速数值的增量；无测速值对照已经保留了部分图像几何及质量信息，不代表完全不获取图像。

各项为 H06/H07 × 60/120 的四个条件等权平均，单位为百分比；末列是百分点差，负值表示实际图像值不如不使用测速值的校正。

{table}

## 2. 修复误差定义，但不借此宣布感知价值已经成立

H04 的 17,841 个可配对 O5 观测用于开发标定。相对真实粒子点的 EPE 为 0.53529 m/s，相对 H 所代表的参考速度为 0.60117 m/s，两种参考之间平均差异 0.19918 m/s。算子一致的 u 分量中位偏差为 -0.20006 m/s，历史模型为 -0.06276 m/s。测试集没有用于重新拟合偏差、方差、相关长度或阈值。

在 H06/H07 选定支持，物质速度参考与 H 参考差异为 0.264–0.309 m/s，定位误差均值为 0.231–0.336 m。这包含位置、稀疏空间表示和时间/物理支持差异，不能全部归咎于摄影测量，更不能当成逐帧独立位移误差。

算子一致标定后，实际图像在原始背景平均增益 12.65%，但不使用图像测速值、仅施加同一工作偏差补偿的对照增益为 24.15%。因此不能宣称这 12.65% 都是图像带来的新信息。延迟背景实际增益 8.09%，相对无测速对照多约 7.51 个百分点；粗糙度背景实际增益 25.23%，多约 6.16 个百分点。这才是已有条件下支持图像增量的证据。

负对照 y=Hb 仍使用同一位置、时间和相关性代理及 K，更新为 -Kβ；它不是可直接部署的最佳算法，而是隔离图像速度创新的诊断。打乱观测值的对照不使用真值；打乱观测误差的对照使用测试参考，只用于事后机制分析。

## 3. 观测价值取决于更新方向与待修正误差的互补性

令无图像测速值对照为 a0=b-Kβ，实际影像增量 d=K(y-Hb)，采用固定评价权重 W：

MSE(a0)-MSE(a0+d) = 2〈u*-a0,d〉W - ||d||W²。

本轮逐场保存并独立复算两项。只有当图像更新与尚未修正的误差方向足够一致，超过更新自身的能量代价，才产生正的图像专属 MSE 增量。该等式是机制诊断，不是没有真值时可直接计算的部署评分；EPE 改善与 MSE 分解分开报告。

同一工作模型和同一误差边际分布，打乱其与观测支持的对应关系会改变收益；因此边际误差直方图、覆盖率和观测数不足以定义工程价值。洪水同化文献也区分仪器误差与具有状态依赖性的表示误差，见 Waller et al. (2018), https://doi.org/10.5194/hess-22-3983-2018；先验及观测偏差的来源区分参见 Dee (2005), https://doi.org/10.1256/qj.05.137。它们支持诊断原则，不为本项目具体收益数值背书。

## 4. 将资源分配真正接回图像链

直接从已处理影像中分别抽取固定和移动视点的实际 O5 测速，各策略均使用 60 个有效向量。比较全固定、各半、全移动；使用相同观测模型和背景。没有以测试误差选择观测、路线或参数。

在 8 组历史×背景条件中，实际图像值与 H04 算子误差重放的最优策略有 {mismatch} 组不同。H06 粗糙度背景：实际固定/各半/移动增益为 26.66%/23.15%/13.74%，重放却为 -19.18%/29.28%/60.41%。这直接否定用该重放结果断言实际系统应优先增加移动比例。H07 的幅值和粗糙度背景中移动仍有优势，不能反过来宣布固定普遍最优。

这是一次已暴露样本、一个预算与一组固定选择/重放映射的回顾诊断。不是八次独立洪水采集，不估计选择频率或伪置信区间。等有效向量数不等价于等拍摄时长、尝试次数、光学覆盖、独立样本量或货币成本。共同未观测节点的评价也实际保存，不能把被直接观测节点的改善泛化到全街网。

## 5. 工程与论文主张调整

1. 原高收益表保留，名称及文字限定为“给定误差模型、采样与背景先验下的条件设计潜力”；不能用于计算实际摄像机投入回报。
2. 实际图像证据采用三级对照：背景、无图像速度的同支持偏差校正、真实处理的图像速度。主增量相对第二项报告，而不只相对背景。
3. 优先改善观测定义、时空配准与表示误差标定，并核验背景协方差能否传播正确方向；目前证据不支持一律先增加摄像机数量、移动比例或影像分辨率。
4. 固定/移动配置在本例中必须用实际图像链验证排序。经验误差重放只能提出条件性候选。下一步决定性证据是冻结模型后的新增独立采集及无图像对照，而非继续在这些测试过程上搜参。
5. 本轮没有建立每个新场景都可靠的无真值收益预测器。可计算的创新/质量诊断不能直接替代真实误差方向。没有真实场外验证时，不报告部署收益、真实洪水场精度或普适最优监测策略。

## 6. 历史与复算

原始工程结果和 v2.3-FINAL 全部保留。协议按 v1.0 及三个明确事后追加的扩展版本保存；追加的误差定义修复与负对照不能宣传为独立盲验。所有预测、背景、参考、权重、H、图像输入及 H04 标定数组位于本目录 experiments/；关键表在 tables/；verify.py 无生产模块依赖地读回实际数组。

执行顺序：run.py → operator_extension.py → strategy_extension.py → negative_controls.py → report.py → test_bridge.py → verify.py。Python 环境沿用项目 .venv-city-v11。独立发布包中的 verify.py 只需 numpy/pandas/scipy 与 pyarrow，不需原始大影像或隐藏文件。
'''
    (P/'reports/visual_engineering_bridge_report_zh.md').write_text(text,encoding='utf8')
    english='''# Manuscript correction: conditional design value versus realized visual information

Large benefits from transplanted empirical velocity residuals quantify conditional design potential, rather than end-to-end visual monitoring performance. Matched-support experiments with previously generated image measurements exposed differences in observation operators, background covariance and the spatial coupling of errors. Defining development errors relative to the assimilation operator partly restored transfer, but positive improvement over the background did not necessarily imply image-specific information. A support-matched control using no measured velocity values could outperform the image update.

Relative to this control, image-specific EPE improvement was positive on average for delay and roughness backgrounds, but negative for the source and amplitude backgrounds. With 60 accepted vectors, the preferred fixed/mobile allocation differed between actual image measurements and operator-consistent empirical replay in five of eight exposed history–background conditions. These results concern two numerical hydraulic histories and rendered-image measurements; they do not establish field performance or an optimal deployment strategy.

The resulting engineering implication is to audit operator-compatible error calibration and update directions before increasing observation numbers or mobile fractions. Image information is valuable when its propagated innovation complements the remaining background error, beyond what can already be achieved by support-matched bias correction. This is an experimentally examined mechanism within the exposed numerical system, not an operational, truth-free value predictor. The alignment decomposition uses reference information solely for retrospective evaluation.

Earlier engineering gains and street-level benefits must be labelled conditional numerical resource experiments. Actual image evidence should be presented with background, no-image-velocity and measured-image baselines, including negative gains and allocation reversals. The additional protocols are retrospective extensions; H04 alone supplies parameter calibration, while H06/H07 are exposed evaluation histories, not newly blind validation.
'''
    (P/'reports/manuscript_claim_correction_en.md').write_text(english,encoding='utf8')
    print(json.dumps(outcome))

if __name__=='__main__':main()
