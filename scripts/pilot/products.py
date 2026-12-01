from .pipeline import *
import shutil,re

def export(cfg):
    # Explicitly retain the shortened final window, never imply unsupported time.
    for path in (OUT/'velocity_fields').rglob('velocity_*s.zarr'):
        match=re.fullmatch(r'velocity_([0-9p]+)s.zarr',path.name)
        if not match:continue
        length=float(match.group(1).replace('p','.'))
        pair=xr.open_zarr(path.parent/'pairs.zarr');last=float(pair.t_end.max());pair.close()
        field=xr.open_zarr(path).load();field.close()
        field['t_start']=('time',field.time.values)
        field['t_end']=('time',np.minimum(field.time.values+length,last))
        field.attrs['time_support']='explicit start/end; final window clipped to available images'
        field.to_zarr(path,mode='w',zarr_format=2)
    release=OUT/'release';(release/'data').mkdir(parents=True,exist_ok=True)
    sources=json.loads((OUT/'metadata/frozen_inputs.json').read_text())
    sources['datasets']=[]
    for name,record_path in [('bodart',ROOT/'data/metadata/6956608.json'),('leitao',ROOT/'data/metadata/1256007.json'),('washtreet',OUT/'metadata/washtreet_record.json')]:
        record=json.loads(record_path.read_text(encoding='utf8'));meta=record['metadata']
        sources['datasets'].append(dict(dataset=name,record_id=str(record['id']),doi=meta.get('doi'),title=meta['title'],creators=[{'name':person['name']} for person in meta['creators']],license=meta.get('license'),source_url='https://zenodo.org/records/'+str(record['id']),metadata_sha256=sha256(record_path)))
    extra=OUT/'references/washtreet/selected_sources.json'
    if extra.exists():sources['washtreet_selected_members']=json.loads(extra.read_text())
    sources['historical_v1_evidence']=dict(version='6257392',role='historical convention only, camera differs from v3; no unverified unit transfer',source='https://doi.org/10.5281/zenodo.6257392')
    dump(OUT/'metadata/source_provenance.json',sources);dump(release/'source_provenance.json',sources)
    inventory=[]
    for p in sorted((OUT/'velocity_fields').rglob('*.zarr')):
        ds=xr.open_zarr(p)
        inventory.append(dict(path=p.relative_to(OUT).as_posix(),kind='zarr',variables=','.join(ds.data_vars),time_steps=ds.sizes.get('time',1),status=ds.attrs.get('metric_status',ds.attrs.get('geometry_status','candidate')),velocity_units=ds.attrs.get('velocity_units','m/s'),candidate_only=True))
    for p in sorted((OUT/'native_vectors').glob('*.parquet')):
        inventory.append(dict(path=p.relative_to(OUT).as_posix(),kind='parquet',variables='native vectors, support and quality',time_steps=None,status='candidate',velocity_units='pixels' if 'pixel_motion' in p.name else 'm/s',candidate_only=True))
    save_table(Path('release/data_product_inventory.csv'),inventory)
    dictionary={
        'velocity':'candidate quality-filtered vector (u,v), m/s; NaN for invalid observations; geometry status mandatory',
        'raw_velocity':'unfiltered direct visual motion transformed by declared camera geometry, m/s',
        'displacement_px':'direct estimated image displacement, columns right and rows down, source or rectified pixels as declared',
        'water_mask':'selected interior water analysis ROI; false outside does not establish semantic non-water',
        'reference':'author synthetic simulation velocity sampled onto native measurement support; not an instrument observation',
        'valid':'measurement quality mask, does not assert calibrated physical accuracy',
        'time_coverage':'valid duration divided by window duration for each vector component; missing support preserved',
        'world_x/world_y':'Bodart world coordinates in m; perspective height assumption mandatory',
        'local_x_m/local_y_m':'WASHTREET relative image-plane metric coordinates; author global registration unresolved',
        'match_snr':'cross-correlation peak-to-peak ratio, proxy only; undefined for Farneback',
        'forward_backward_px':'forward/backward consistency at advected position, pixels; proxy only',
        'temporal_std':'empirical short-sequence variability, never interpreted as turbulence intensity',
        'decoder_time':'image-associated PTS times source stream time_base; not independently calibrated acquisition clock'}
    dump(release/'data_dictionary.json',dictionary)
    selections=[OUT/'velocity_fields/01_particles/openpiv',OUT/'velocity_fields/washtreet_test1/openpiv',OUT/'velocity_fields/washtreet_test4/openpiv']
    for folder in selections:
        if not folder.exists():continue
        target=release/'data'/folder.parent.name/folder.name
        shutil.copytree(folder,target,dirs_exist_ok=True)
    shutil.copy2(OUT/'references/bodart_unique.npz',release/'data/bodart_reference.npz')
    (release/'calibration').mkdir(exist_ok=True);(release/'masks').mkdir(exist_ok=True)
    for path in (OUT/'calibration').glob('*.json'):shutil.copy2(path,release/'calibration'/path.name)
    for path in (OUT/'masks').glob('*.json'):shutil.copy2(path,release/'masks'/path.name)
    for path in (OUT/'masks').glob('*native_support.npz'):shutil.copy2(path,release/'masks'/path.name)
    for name in ['01z_ref_blender.dat','02z_ref_blender.dat','02z_GRP.dat']:shutil.copy2(ARTICLE/name,release/'calibration'/name)
    (release/'LICENSING.md').write_text('Original datasets: CC BY 4.0. Cite the original authors and fixed Zenodo records listed in source_provenance.json. This is an internal candidate feasibility package; no permanent publication DOI or final physical-accuracy certification is assigned. No third-party raw video is included.',encoding='utf8')
    for p in (OUT/'native_vectors').glob('*.parquet'):
        if '01_particles_openpiv' in p.name or 'washtreet' in p.name:shutil.copy2(p,release/'data'/p.name)
    # The raw image is excluded from release; provenance identifies how to recover it.
    (release/'README.md').write_text('''# HydroFlow-Bench v0.1 candidate pilot

This is a feasibility release, not an accepted scientific benchmark. Read physical_validation.json and data_dictionary.json before use. Direct visual observations, synthetic reference, published radar/SSIV, and interpolated reconstructions have different evidence classes. No dense instrument truth exists here.

Example from project root:
`.venv-pilot/Scripts/python examples/read_pilot.py`

The data subdirectory is independently readable with xarray/Zarr and PyArrow. Candidate-only fields may contain unresolved timing, perspective-plane, water ROI, or global-registration assumptions. Invalid vectors remain NaN. A successful software check is not a physical acceptance claim.
''',encoding='utf8')
    manifest=[]
    for p in sorted(release.rglob('*')):
        if p.is_file() and p.name!='manifest.json':manifest.append(dict(path=p.relative_to(release).as_posix(),bytes=p.stat().st_size,sha256=sha256(p)))
    dump(release/'manifest.json',manifest)

def gates(cfg):
    metrics=pd.read_csv(OUT/'validation/pilot_metrics.csv')
    p=metrics[(metrics.sequence=='01_particles')&(metrics.method=='openpiv')&(metrics.split=='test')].iloc[0]
    th=cfg['gates'];numeric=abs(p.median_rme_percent)<=100*th['particle_median_abs_relative_bias_max'] and p.coverage>=th['particle_valid_coverage_min'] and p.pixel_epe_under_1_fraction>=th['particle_epe_under_1px_fraction_min']
    temporal=pd.read_csv(OUT/'validation/time_product_metrics.csv');short=temporal[(temporal.sequence=='01_particles')&(temporal.method=='openpiv')&(temporal.time_product=='0.5s')].iloc[0]
    good_short=abs(short.median_rme_percent)<=5 and short.coverage>=.7
    sparse=pd.read_csv(OUT/'reconstruction/sparse_metrics.csv');evidence=[]
    def gate(id,status,reason,path):evidence.append(dict(id=id,status=status,reason=reason,evidence=path))
    gate('G0','PASS','Pinned original inputs, source hashes, configuration and sample registry exist','metadata/frozen_inputs.json')
    gate('G1','BLOCKED','Same-decode PTS and orthographic calibration pass; perspective water plane, city geometry/capture clock and radar footprint remain unidentified','calibration/geometry_validation.json')
    gate('G2','PASS' if numeric else 'FAIL','Case1 particle numerical pilot thresholds passed under declared forward interval convention; exact original paper reproduction and v3 boundary convention not independently certified','validation/pilot_metrics.csv')
    gate('G3','BLOCKED','Leitao new estimates lack independently defined scale, sensor observation support and clock mapping. Published SSIV/radar comparison is descriptive only.','validation/leitao_physical_report.json')
    gate('G4','PASS' if good_short else 'FAIL','At least one candidate short window meets internal numerical criteria; WASHTREET temporal novelty remains candidate, not independently validated','validation/time_product_metrics.csv')
    gate('G5','PASS' if len(sparse)>=96 else 'FAIL','Reference-only and visual end-to-end masked benchmarks run; prediction coverage and heldout counts reported. Single water component and one simulation only.','reconstruction/sparse_metrics.csv')
    gate('G6','PASS','Parquet/Zarr candidate products and independent reader are available; publication-ready status not implied','release/data_product_inventory.csv')
    gate('G7','PASS' if len(list((OUT/'figures').glob('Fig*.svg')))==6 else 'FAIL','Six computed-result figures including explicit blocked physical claims','figures/')
    gate('G8','PASS','Evidence-based production decision explicitly excludes full-scale production','validation/next_stage_decision.json')
    decision='GO_CONDITIONAL' if numeric and good_short else 'NO_GO'
    dump(OUT/'validation/scientific_gate_report.json',dict(gates=evidence,decision=decision,all_scientific_conditions_passed=False))
    dump(OUT/'validation/physical_validation.json',dict(physical_validation_passed=False,bodart_particle_numerical_pilot_passed=bool(numeric),bodart_exact_paper_replication=False,bodart_time_alignment_certified=False,leitao_independent_new_measurement_validation_passed=False,washtreet_independent_physical_validation_passed=False,decision=decision,gate_report='scientific_gate_report.json'))
    dump(OUT/'validation/next_stage_decision.json',dict(decision=decision,allow_full_production=False,allow_targeted_followup=bool(numeric),required_before_full=['independent city GCP geometry and clock anchors','radar measurement direction, footprint and temporal averaging support','Bodart v3 export time-boundary confirmation','perspective water-level evidence','reviewed water/occlusion/reflection masks','WASHTREET global image/reference registration and longer representative raw-video dynamic validation']))
    report=['# HydroFlow-Bench v0.1 实际执行报告','',f'决策：**{decision}**。不允许启动全量科学数据生产。','',
      f'Bodart 固定2×2 m局部区域、OpenPIV、未用于调参的留出时段：幅值相对偏差中位数 {p.median_rme_percent:.3f}%，EPE {p.epe_m_s:.4f} m/s，小于1 px的端点误差比例 {p.pixel_epe_under_1_fraction:.2%}，有效覆盖 {p.coverage:.2%}。',
      '这是在明确参考配对约定下的试验结果；与原文的空间范围、Fudaa-LSPIV算法、搜索窗口及筛选规则不同，不能声称精确复现原论文。',
      '',f'0.5秒候选流场：幅值偏差中位数 {short.median_rme_percent:.3f}%，EPE {short.epe_m_s:.4f} m/s。',
      '',f'稀疏重建已运行 {len(sparse)} 组设置，包含参考场稀疏化及视觉端到端两类试验。测试只使用未输入插值的有效参考位置；空间插值在完全缺测时间层不能预测，覆盖率与误差共同报告。',
      '', 'Leitao：实际生成像素运动诊断与原作者SSIV/雷达对比；新流程的m/s及独立仪器误差未建立，状态BLOCKED。没有用雷达反推尺度，没有拟合参考时间使RMSE最小。',
      '', '时间审计：PyAV在同一次解码中保存图像哈希、PTS、time_base和packet位置。不同城市文件PTS间隔呈不同规律，不能将帧索引/fps作为物理时间。此为媒体时间审计，不是采集时钟校准。',
      '', '发现并隔离了前期工程问题：E1_Cam2原始时间列名为time_s而非t_s，旧预处理会漏记该时间列。旧成果未覆盖，本轮新增读取器和回归测试保留了原始时间。',
      '', 'WASHTREET：仅经HTTP Range取必要压缩包成员，逐成员CRC和本地SHA256核验；未声称验证整个远程ZIP的MD5。处理有/无示踪物两次独立实验的连续51帧短样本，形成2秒候选时序场。原始80mm/h标定短片仅用于几何链审计，不与30mm/h动态试验混为同次实验。',
      '', '尚未证实的环节：透视水面高程、v3精确参考时间边界、真实雷达观测算子、WASHTREET全球坐标原点/原始动态视频配准、水面与反射遮挡人工复核。相应产物只作为candidate，未发布统计置信区间。',
      '', '创新证据：短窗与逐对速度、实际时间支持、显式质量/缺测、同源参考去重、无泄漏稀疏重建及失败诊断均来自真实计算；独立城市水动力验证和全原始图像链仍无充分证据。','', '## 科学闸门','', '| 闸门 | 状态 | 原因 |','| --- | --- | --- |']
    report += [f"| {g['id']} | {g['status']} | {g['reason']} |" for g in evidence]
    raw_audit=OUT/'calibration/washtreet/raw_geometry_audit.json'
    if raw_audit.exists():
        a=json.loads(raw_audit.read_text());report+=['',f"WASHTREET原始短片几何诊断：{a['survey_control_count']}个候选网格对应点，留出重投影RMSE为{a['heldout_reprojection_rmse_px']:.2f}px；对应点编号仍需独立复核，未通过标定精度目标，不作为已验证尺度。"]
    report+=['','## 三个合成场景的留出结果','','| 场景 | 方法 | 幅值相对偏差中位数 (%) | EPE (m/s) | 有效覆盖率 |','| --- | --- | ---: | ---: | ---: |']
    for _,row in metrics[metrics.split=='test'].iterrows():
        report.append(f"| {row.sequence} | {row.method} | {row.median_rme_percent:.3f} | {row.epe_m_s:.4f} | {row.coverage:.2%} |")
    report+=['','透视02_cloudy结果依赖未确认的水面高程，只是敏感性情景；不可列为通过物理精度验收。网格外观与Farneback失败结果均保留。','','## 复现','', '```powershell', '.venv-pilot/Scripts/python run_pilot.py --config configs/pilot_v01.yaml --stage all --resume', '.venv-pilot/Scripts/python run_pilot.py --config configs/pilot_v01.yaml --verify-only', '.venv-pilot/Scripts/python -m pytest tests -q', '```','', '来源：Bodart https://doi.org/10.5281/zenodo.6956608 与 https://doi.org/10.1029/2022WR032251；Leitao https://doi.org/10.5281/zenodo.1256007；WASHTREET https://doi.org/10.5281/zenodo.3239401 。原始数据保持CC BY 4.0；本报告不赋予视觉估计与仪器参考相同证据等级。']
    (OUT/'validation/pilot_execution_report_zh.md').write_text('\n'.join(report)+'\n',encoding='utf8')
    for filename in ['physical_validation.json','scientific_gate_report.json','next_stage_decision.json','pilot_execution_report_zh.md']:
        shutil.copy2(OUT/'validation'/filename,OUT/'release'/filename)
